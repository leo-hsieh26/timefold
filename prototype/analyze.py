"""TimeFold prototype: video -> asset (ADR 0004, 0005, 0006, 0007).

Prototype simplifications (not final reference implementation):
- Foreground: MOG2 background subtraction only (no instance segmentation yet).
- Tracking: simple IoU tracker with velocity prediction.
- Category: "其他" for every tube (no segmentation model yet).
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time

import cv2
import numpy as np
from PIL import Image

CONTRACT_VERSION = "0.1-prototype"
IMPL_VERSION = "prototype-1"

# --- parameters (to be tuned in implementation, see ADRs) ---
MIN_AREA = 150            # px, smaller blobs are noise
IOU_MATCH = 0.15          # detection-track association
MAX_GAP = 15              # frames a lost track may be reconnected (rule 1: 斷開接回)
ENTANGLE_FRAMES = 4       # consecutive frames one blob covers >=2 tracks (rule 2: 交纏)
MIN_TUBE_LEN = 8          # frames; shorter = fragment (rule 3: 碎片)
FRAGMENT_NEAR_FRAMES = 5
FRAGMENT_NEAR_PX = 40
BG_SAMPLE_EVERY = 30      # frames between background snapshots
BG_CHANGE_RATIO = 0.25    # fraction of changed pixels to start a new background period
ATLAS_MAX = 4096

COLORS = ["黑", "白", "灰", "紅", "橘", "黃", "綠", "藍", "紫", "粉紅", "棕"]
DIRECTIONS = ["右", "右上", "上", "左上", "左", "左下", "下", "右下"]


def iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix = max(0, min(ax1, bx1) - max(ax0, bx0) + 1)
    iy = max(0, min(ay1, by1) - max(ay0, by0) + 1)
    inter = ix * iy
    if inter == 0:
        return 0.0
    area_a = (ax1 - ax0 + 1) * (ay1 - ay0 + 1)
    area_b = (bx1 - bx0 + 1) * (by1 - by0 + 1)
    return inter / (area_a + area_b - inter)


def center(b):
    return ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)


class UnionFind:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def open_video(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        sys.exit(f"cannot open {path}")
    return cap


def prime_subtractor(path, n_frames):
    """Prime MOG2 with frames sampled across the whole video so that objects
    present at frame 0 are not learned as background."""
    mog = cv2.createBackgroundSubtractorMOG2(history=400, varThreshold=24, detectShadows=True)
    cap = open_video(path)
    idx = np.linspace(0, n_frames - 1, min(80, n_frames)).astype(int)
    samples = []
    for i in idx:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if ok:
            samples.append(f)
    cap.release()
    rng = np.random.default_rng(0)
    for _ in range(4):
        for k in rng.permutation(len(samples)):
            mog.apply(samples[k], learningRate=0.05)
    return mog


def clean_mask(raw):
    fg = (raw == 255).astype(np.uint8) * 255          # drop shadows (127)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    # fill holes
    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(fg)
    cv2.drawContours(filled, contours, -1, 255, thickness=cv2.FILLED)
    return filled


def detect(frame, mask):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    dets = []
    for k in range(1, n):
        x, y, w, h, area = stats[k]
        if area < MIN_AREA:
            continue
        bbox = (int(x), int(y), int(x + w - 1), int(y + h - 1))
        comp = (labels[y:y + h, x:x + w] == k).astype(np.uint8) * 255
        crop = frame[y:y + h, x:x + w]
        rgba = np.dstack([cv2.cvtColor(crop, cv2.COLOR_BGR2RGB), comp])
        dets.append({"bbox": bbox, "area": int(area), "rgba": rgba})
    return dets


class Track:
    def __init__(self, tid, frame, det):
        self.id = tid
        self.objs = [(frame, det)]
        self.vel = (0.0, 0.0)
        self.last_frame = frame
        self.entangle = {}  # other track id -> consecutive frames

    @property
    def last_bbox(self):
        return self.objs[-1][1]["bbox"]

    def predict(self, frame):
        gap = frame - self.last_frame
        x0, y0, x1, y1 = self.last_bbox
        dx, dy = self.vel[0] * gap, self.vel[1] * gap
        return (x0 + dx, y0 + dy, x1 + dx, y1 + dy)

    def add(self, frame, det):
        (cx0, cy0), (cx1, cy1) = center(self.last_bbox), center(det["bbox"])
        gap = max(1, frame - self.last_frame)
        v = ((cx1 - cx0) / gap, (cy1 - cy0) / gap)
        self.vel = (0.6 * self.vel[0] + 0.4 * v[0], 0.6 * self.vel[1] + 0.4 * v[1])
        self.objs.append((frame, det))
        self.last_frame = frame


def track(frames_dets):
    tracks, active, uf = {}, [], UnionFind()
    next_id = 0
    for f, dets in frames_dets:
        active = [t for t in active if f - t.last_frame <= MAX_GAP]
        preds = {t.id: t.predict(f) for t in active}
        pairs = []
        for di, d in enumerate(dets):
            for t in active:
                s = iou(d["bbox"], preds[t.id])
                if s >= IOU_MATCH:
                    pairs.append((s, di, t.id))
        pairs.sort(reverse=True)
        used_d, used_t, assign = set(), set(), {}
        for s, di, tid in pairs:
            if di in used_d or tid in used_t:
                continue
            used_d.add(di)
            used_t.add(tid)
            assign[di] = tid
        # rule 2: one blob covering >=2 tracks for several frames -> entangled
        by_det = {}
        for s, di, tid in pairs:
            by_det.setdefault(di, []).append(tid)
        touched = set()
        for di, tids in by_det.items():
            if len(tids) >= 2:
                for a in tids:
                    for b in tids:
                        if a < b:
                            ta = tracks[a]
                            ta.entangle[b] = ta.entangle.get(b, 0) + 1
                            touched.add((a, b))
                            if ta.entangle[b] >= ENTANGLE_FRAMES:
                                uf.union(a, b)
        for t in active:
            for b in list(t.entangle):
                if (t.id, b) not in touched:
                    t.entangle[b] = 0
        tid_by_obj = {}
        for di, d in enumerate(dets):
            if di in assign:
                tracks[assign[di]].add(f, d)
            else:
                t = Track(next_id, f, d)
                tracks[next_id] = t
                active.append(t)
                next_id += 1
    return tracks, uf


def build_tubes(tracks, uf):
    groups = {}
    for tid, t in tracks.items():
        groups.setdefault(uf.find(tid), []).extend(t.objs)
    tubes = []
    for g in groups.values():
        g.sort(key=lambda o: o[0])
        tubes.append(g)
    # rule 3: fragments
    tubes.sort(key=lambda g: g[0][0])
    keep, dropped, merged = [], 0, 0
    long_tubes = [g for g in tubes if (g[-1][0] - g[0][0] + 1) >= MIN_TUBE_LEN]
    for g in tubes:
        length = g[-1][0] - g[0][0] + 1
        if length >= MIN_TUBE_LEN:
            keep.append(g)
            continue
        host = None
        gs, ge = g[0][0], g[-1][0]
        gc = center(g[0][1]["bbox"])
        for h in long_tubes:
            hs, he = h[0][0], h[-1][0]
            if gs > he + FRAGMENT_NEAR_FRAMES or ge < hs - FRAGMENT_NEAR_FRAMES:
                continue
            near = min(math.dist(gc, center(o[1]["bbox"])) for o in h if abs(o[0] - gs) <= FRAGMENT_NEAR_FRAMES) \
                if any(abs(o[0] - gs) <= FRAGMENT_NEAR_FRAMES for o in h) else 1e9
            if near <= FRAGMENT_NEAR_PX:
                host = h
                break
        if host is not None:
            host.extend(g)
            host.sort(key=lambda o: o[0])
            merged += 1
        else:
            dropped += 1
    keep.sort(key=lambda g: (g[0][0], g[0][1]["bbox"]))
    return keep, dropped, merged


# --- attributes (ADR 0007) ---
def classify_colors(rgb):
    """rgb: (N,3) uint8 -> class index per pixel (11 basic colour terms)."""
    hsv = cv2.cvtColor(rgb.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV_FULL).reshape(-1, 3).astype(np.float32)
    h = hsv[:, 0] * 360.0 / 256.0
    s = hsv[:, 1] / 255.0
    v = hsv[:, 2] / 255.0
    out = np.full(len(h), 2)  # 灰
    chroma = (s >= 0.22) & (v >= 0.22)
    out[(v < 0.22)] = 0                                  # 黑
    out[(~chroma) & (v >= 0.22) & (v > 0.78) & (s < 0.22)] = 1  # 白
    hue_bins = [(345, 360, 3), (0, 15, 3), (15, 40, 4), (40, 70, 5), (70, 170, 6),
                (170, 260, 7), (260, 300, 8), (300, 345, 9)]
    for lo, hi, c in hue_bins:
        sel = chroma & (h >= lo) & (h < hi)
        out[sel] = c
    out[chroma & (h >= 15) & (h < 50) & (v < 0.55)] = 10   # 棕 = dark orange/yellow
    out[chroma & ((h >= 345) | (h < 15)) & (s < 0.45) & (v > 0.65)] = 9  # 粉紅 = light red
    return out


def tube_attributes(objs):
    areas = [o[1]["area"] for o in objs]
    c0, c1 = center(objs[0][1]["bbox"]), center(objs[-1][1]["bbox"])
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    if math.hypot(dx, dy) < 5:
        direction = None
    else:
        ang = (math.degrees(math.atan2(-dy, dx)) + 360) % 360   # 0 = right, 90 = up (screen)
        direction = int(((ang + 22.5) % 360) // 45)
    rng = np.random.default_rng(0)
    pix = []
    for _, d in objs:
        rgba = d["rgba"]
        m = rgba[:, :, 3] > 127
        p = rgba[:, :, :3][m]
        if len(p) > 400:
            p = p[rng.choice(len(p), 400, replace=False)]
        pix.append(p)
    pix = np.concatenate(pix) if pix else np.zeros((0, 3), np.uint8)
    hist = np.bincount(classify_colors(pix), minlength=len(COLORS)) if len(pix) else np.zeros(len(COLORS))
    return float(np.mean(areas)), direction, int(np.argmax(hist)), hist.tolist()


# --- atlas (ADR 0006) ---
def pack_atlas(objs, tube_dir, tid):
    pages, page, placements = [], None, []
    x = y = row_h = 0
    page_w = page_h = 0

    def flush():
        nonlocal page
        if page is not None:
            pages.append(page)

    for f, d in objs:
        h, w = d["rgba"].shape[:2]
        if page is None:
            page = []
            x = y = row_h = 0
        if x + w > ATLAS_MAX:
            x, y, row_h = 0, y + row_h, 0
        if y + h > ATLAS_MAX:
            flush()
            page = []
            x = y = row_h = 0
        page.append((x, y, d["rgba"]))
        placements.append((len(pages), x, y, w, h))
        x += w
        row_h = max(row_h, h)
    flush()
    files = []
    for pi, items in enumerate(pages):
        W = max(px + r.shape[1] for px, py, r in items)
        H = max(py + r.shape[0] for px, py, r in items)
        canvas = np.zeros((H, W, 4), np.uint8)
        for px, py, r in items:
            canvas[py:py + r.shape[0], px:px + r.shape[1]] = r
        name = f"{tid:04d}_{pi}.webp"
        Image.fromarray(canvas, "RGBA").save(os.path.join(tube_dir, name), "WEBP", quality=90, method=4, exact=True)
        files.append({"file": name, "width": W, "height": H})
    return files, placements


def main(video):
    t_start = time.time()
    video = os.path.abspath(video)
    base = os.path.splitext(video)[0]
    asset = base + ".timefold"
    if os.path.exists(asset):
        shutil.rmtree(asset)
    os.makedirs(os.path.join(asset, "tubes"))
    os.makedirs(os.path.join(asset, "backgrounds"))
    os.makedirs(os.path.join(asset, "preview"))

    cap = open_video(video)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()

    mog = prime_subtractor(video, n_frames)
    cap = open_video(video)
    frames_dets, periods, period_imgs = [], [], []
    f = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        raw = mog.apply(frame, learningRate=0.002)
        mask = clean_mask(raw)
        frames_dets.append((f, detect(frame, mask)))
        if f % BG_SAMPLE_EVERY == 0:
            bg = mog.getBackgroundImage()
            if not period_imgs:
                periods.append({"id": 0, "start_frame": f})
                period_imgs.append(bg)
            else:
                diff = np.max(cv2.absdiff(bg, period_imgs[-1]), axis=2) > 25
                if diff.mean() > BG_CHANGE_RATIO:
                    periods.append({"id": len(periods), "start_frame": f})
                    period_imgs.append(bg)
        f += 1
    cap.release()
    n_frames = f
    for i, p in enumerate(periods):
        p["end_frame"] = periods[i + 1]["start_frame"] - 1 if i + 1 < len(periods) else n_frames - 1
        p["image"] = f"backgrounds/period_{p['id']:03d}.webp"
        Image.fromarray(cv2.cvtColor(period_imgs[i], cv2.COLOR_BGR2RGB)).save(
            os.path.join(asset, p["image"]), "WEBP", quality=92)
    t_fg = time.time()

    tracks, uf = track(frames_dets)
    tubes, dropped, merged = build_tubes(tracks, uf)
    t_tr = time.time()

    # attributes + atlas + per-tube json
    sizes, index = [], []
    for i, objs in enumerate(tubes):
        tid = i + 1
        size, direction, color, hist = tube_attributes(objs)
        sizes.append(size)
        files, placements = pack_atlas(objs, os.path.join(asset, "tubes"), tid)
        frames = []
        for (fr, d), (pg, ax, ay, w, h) in zip(objs, placements):
            frames.append({"frame": fr, "bbox": list(d["bbox"]), "page": pg, "atlas": [ax, ay, w, h],
                           "area": d["area"]})
        start, end = objs[0][0], objs[-1][0]
        mid = (start + end) / 2
        period = next(p["id"] for p in periods if p["start_frame"] <= mid <= p["end_frame"])
        with open(os.path.join(asset, "tubes", f"{tid:04d}.json"), "w") as fp:
            json.dump({"id": tid, "frames": frames}, fp)
        index.append({
            "id": tid, "start_frame": start, "end_frame": end, "length": end - start + 1,
            "n_objects": len(objs), "background_period": period,
            "atlas": files, "attributes": {
                "size_mean": round(size, 1), "direction": direction,
                "color": color, "color_hist": hist, "category": "其他"}})
    # size PR -> 4 levels
    order = np.argsort(np.argsort(sizes))
    for k, item in enumerate(index):
        pr = 100.0 * (order[k] + 1) / len(index)
        item["attributes"]["size_level"] = 0 if pr <= 25 else 1 if pr <= 50 else 2 if pr <= 75 else 3
    with open(os.path.join(asset, "tubes", "index.json"), "w") as fp:
        json.dump({"tubes": index, "colors": COLORS, "directions": DIRECTIONS}, fp, ensure_ascii=False)

    # browser-playable preview of the source (for click -> original clip)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "23", "-g", "15", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    os.path.join(asset, "preview", "source.mp4")], check=True)

    st = os.stat(video)
    manifest = {
        "contract_version": CONTRACT_VERSION, "impl_version": IMPL_VERSION,
        "source": {"path": video, "size": st.st_size, "mtime": int(st.st_mtime),
                   "width": W, "height": H, "fps": fps, "frames": n_frames},
        "background_periods": periods,
        "analysis": {"complete": True, "tubes": len(index), "fragments_dropped": dropped,
                     "fragments_merged": merged,
                     "seconds": round(time.time() - t_start, 1)},
        "arrangement": None,
    }
    with open(os.path.join(asset, "manifest.json"), "w") as fp:
        json.dump(manifest, fp, ensure_ascii=False, indent=2)
    print(f"asset: {asset}")
    print(f"frames={n_frames} tubes={len(index)} fragments dropped={dropped} merged={merged} "
          f"periods={len(periods)} fg={t_fg - t_start:.1f}s track={t_tr - t_fg:.1f}s total={time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main(sys.argv[1])
