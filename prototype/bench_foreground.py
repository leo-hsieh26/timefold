"""Foreground bake-off: compare background-subtraction methods side by side on the sample videos.

usage: uv run python bench_foreground.py <video> [<video> ...] --out <dir>

Methods (columns):
  1 MOG2            primed on frames sampled over the whole video (current prototype)
  2 GSOC            OpenCV contrib; SuBSENSE-style (stand-in for SuBSENSE)
  3 MCB-head        MCB trained on the first N frames (the 2015 way)
  4 MCB-whole       MCB trained on N frames sampled over the whole video
  5 MCB-whole+Seg   4, training also skips RF-DETR instance pixels; moving blobs replaced by instance masks
Test frames per video: frame 5 (object-at-start test) + the busiest frame of each quarter (by MOG2 area).
Output images contain video frames: keep them out of git.
"""
import argparse
import json
import os
import time

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

from mcb import MCB, P as MCB_P, PARAM_NOTES

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, ".models", "rf_detr_seg_medium_v1.onnx")
N_TRAIN = 60
SEG_SCORE = 0.4
MIN_AREA = 150
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"
COCO = {1: "人", 2: "腳踏車", 3: "汽車", 4: "機車", 6: "公車", 8: "卡車"}


def read_all(path):
    cap = cv2.VideoCapture(path)
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    return frames, cap.get(cv2.CAP_PROP_FPS) or 30.0


def crop16(frames):
    h, w = frames[0].shape[:2]
    return [f[: h - h % 16, : w - w % 16] for f in frames]


# ---------------- segmentation ----------------
class Seg:
    def __init__(self):
        self.s = ort.InferenceSession(MODEL, providers=["CPUExecutionProvider"])
        self.ms = []

    def __call__(self, f):
        h, w = f.shape[:2]
        x = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), (432, 432)).astype(np.float32) / 255
        x = ((x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]).transpose(2, 0, 1)[None].astype(np.float32)
        t = time.time()
        _, logits, masks = self.s.run(None, {"input": x})
        self.ms.append((time.time() - t) * 1000)
        p = 1 / (1 + np.exp(-logits[0]))
        out = []
        for i in np.where(p.max(1) >= SEG_SCORE)[0]:
            m = cv2.resize(masks[0, i], (w, h)) > 0
            if m.sum() >= MIN_AREA:
                out.append((int(p[i].argmax()), float(p[i].max()), m))
        return out


def hybrid(fg, instances):
    """ADR 0004 hybrid: moving blobs that overlap an instance are replaced by the instance mask;
    blobs with no instance fall back to the background-subtraction mask."""
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats((fg > 0).astype(np.uint8), connectivity=8)
    out = np.zeros(fg.shape, bool)
    used = np.zeros(n, bool)
    for _, _, m in instances:
        inside = lab[m]
        moving = (inside > 0).sum() / m.sum()
        if moving >= 0.2:                        # instance overlaps motion -> moving object
            out |= m
            ids, cnt = np.unique(inside[inside > 0], return_counts=True)
            for i, c in zip(ids, cnt):
                if c / stats[i, cv2.CC_STAT_AREA] >= 0.3:
                    used[i] = True
    for i in range(1, n):
        if not used[i] and stats[i, cv2.CC_STAT_AREA] >= MIN_AREA:
            out |= lab == i
    return (out * 255).astype(np.uint8)


# ---------------- methods ----------------
def mog2_primed(frames, seed=0):
    m = cv2.createBackgroundSubtractorMOG2(history=400, varThreshold=24, detectShadows=True)
    rng = np.random.default_rng(seed)
    samples = [frames[i] for i in np.linspace(0, len(frames) - 1, 80).astype(int)]
    for _ in range(4):
        for i in rng.permutation(len(samples)):
            m.apply(samples[i], learningRate=0.05)
    return lambda f: ((m.apply(f, learningRate=0.002) == 255) * 255).astype(np.uint8)


def gsoc_primed(frames, seed=0):
    m = cv2.bgsegm.createBackgroundSubtractorGSOC()
    rng = np.random.default_rng(seed)
    samples = [frames[i] for i in np.linspace(0, len(frames) - 1, 80).astype(int)]
    for _ in range(2):
        for i in rng.permutation(len(samples)):
            m.apply(samples[i])
    return lambda f: ((m.apply(f) > 127) * 255).astype(np.uint8)


def run(name, make, frames, test_idx):
    t0 = time.time()
    apply = make()
    t_train = time.time() - t0
    masks, t1 = {}, time.time()
    for i, f in enumerate(frames):
        mk = apply(f)
        if i in test_idx:
            masks[i] = mk
    ms = (time.time() - t1) / len(frames) * 1000
    print(f"  {name:<14} train {t_train:5.1f}s  apply {ms:6.1f} ms/frame")
    return masks, {"train_s": round(t_train, 1), "ms_per_frame": round(ms, 1)}


# ---------------- rendering ----------------
def tile(frame, mask, scale):
    fg = mask > 0
    out = (frame * 0.22).astype(np.uint8)
    out[fg] = frame[fg]
    edge = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    out[edge] = (255, 200, 0)
    return cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def render(path, frames, test_idx, cols, fps, title):
    scale = 0.5
    font = ImageFont.truetype(FONT, 18)
    small = ImageFont.truetype(FONT, 14)
    rows = []
    for i in test_idx:
        tiles = [cv2.resize(frames[i], None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)]
        tiles += [tile(frames[i], c[1][i], scale) for c in cols]
        rows.append(np.hstack(tiles))
    th, tw = rows[0].shape[0], rows[0].shape[1] // (len(cols) + 1)
    head, left = 64, 0
    img = Image.new("RGB", (rows[0].shape[1], head + th * len(rows)), (18, 20, 24))
    for r, row in enumerate(rows):
        img.paste(Image.fromarray(cv2.cvtColor(row, cv2.COLOR_BGR2RGB)), (left, head + r * th))
    d = ImageDraw.Draw(img)
    d.text((8, 4), title, font=font, fill=(240, 240, 240))
    for c, name in enumerate(["原始畫面"] + [c[0] for c in cols]):
        d.text((c * tw + 8, 34), name, font=font, fill=(242, 177, 52))
    for r, i in enumerate(test_idx):
        d.text((8, head + r * th + 6), f"第 {i} 幀  {i / fps:.1f} 秒", font=small, fill=(255, 255, 255))
    img.save(path, quality=88)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    seg = Seg()
    report = {"mcb_params": MCB_P, "mcb_param_notes": PARAM_NOTES, "videos": {}}
    for path in a.videos:
        name = os.path.splitext(os.path.basename(path))[0]
        frames, fps = read_all(path)
        frames = crop16(frames)
        h, w = frames[0].shape[:2]
        print(f"{name}: {len(frames)} frames {w}x{h}")
        # test frames: frame 5 + busiest frame per quarter (MOG2 area)
        mog = mog2_primed(frames)
        area = np.array([(mog(f) > 0).sum() for f in frames])
        q = np.array_split(np.arange(len(frames)), 4)
        test_idx = sorted({5, *[int(s[area[s].argmax()]) for s in q]})
        print("  test frames", test_idx)

        train_whole = [frames[i] for i in np.linspace(0, len(frames) - 1, N_TRAIN).astype(int)]
        train_head = frames[:N_TRAIN]

        def mcb(train, exclude=None):
            m = MCB(h, w)
            m.train(train, exclude)
            return m.apply

        t = time.time()
        excl = []
        for f in train_whole:
            ex = np.zeros((h, w), bool)
            for _, _, m in seg(f):
                ex |= m
            excl.append(cv2.dilate(ex.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
        t_excl = time.time() - t

        cols, timing = [], {}
        for label, make in [
            ("1 MOG2", lambda: mog2_primed(frames)),
            ("2 GSOC（SuBSENSE 類）", lambda: gsoc_primed(frames)),
            ("3 MCB 開頭訓練（2015）", lambda: mcb(train_head)),
            ("4 MCB 整段抽樣訓練", lambda: mcb(train_whole)),
            ("5 MCB 整段＋分割", lambda: mcb(train_whole, excl)),
        ]:
            masks, tm = run(label, make, frames, set(test_idx))
            cols.append([label, masks]); timing[label] = tm
        # hybrid detection on test frames for column 5
        inst_info = {}
        for i in test_idx:
            inst = seg(frames[i])
            cols[4][1][i] = hybrid(cols[4][1][i], inst)
            inst_info[i] = [(COCO.get(c, f"coco{c}"), round(s, 2)) for c, s, _ in inst]
        timing["5 MCB 整段＋分割"]["seg_train_s"] = round(t_excl, 1)
        timing["5 MCB 整段＋分割"]["seg_ms_per_frame"] = round(float(np.median(seg.ms)), 0)
        render(os.path.join(a.out, f"{name}.jpg"), frames, test_idx, cols, fps,
               f"{name} · {w}×{h} · {len(frames)} 幀 · 亮處 = 前景，藍邊 = 遮罩邊界")
        report["videos"][name] = {"test_frames": test_idx, "timing": timing, "instances": inst_info}
        with open(os.path.join(a.out, "report.json"), "w") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2)
    print("done:", a.out)


if __name__ == "__main__":
    main()
