"""Segmentation cost bake-off: RF-DETR Seg Nano / Small / Medium, full frame vs motion regions only.

usage: uv run python bench_seg.py <video> [<video> ...] --out <dir>

Base for every column: MCB trained on frames sampled over the whole video, skipping Small instance pixels.
Motion-region mode: crop square regions around MCB motion blobs, run the model on each crop,
skip frames with no motion, fall back to one full-frame run when motion covers > half the frame.
Every frame of every video is processed, so the timing is the real cost of the pipeline.
"""
import argparse
import json
import os
import time

import cv2
import numpy as np
import onnxruntime as ort

from bench_foreground import FONT, MIN_AREA, N_TRAIN, SEG_SCORE, crop16, hybrid, read_all, render
from mcb import MCB

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = {
    "Nano": "rfdetr-seg-nano.onnx",
    "Small": "rfdetr-seg-small.onnx",
    "Medium": "rf_detr_seg_medium_v1.onnx",
}
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])


class Seg:
    def __init__(self, name):
        self.s = ort.InferenceSession(os.path.join(HERE, ".models", MODELS[name]), providers=["CPUExecutionProvider"])
        self.res = self.s.get_inputs()[0].shape[2]
        self.calls, self.seconds = 0, 0.0

    def run(self, img):
        """img: BGR crop. returns list of (class, score, bool mask in crop coords)"""
        h, w = img.shape[:2]
        x = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (self.res, self.res)).astype(np.float32) / 255
        x = ((x - MEAN) / STD).transpose(2, 0, 1)[None].astype(np.float32)
        t = time.time()
        _, logits, masks = self.s.run(None, {"input": x})
        self.seconds += time.time() - t
        self.calls += 1
        p = 1 / (1 + np.exp(-logits[0]))
        out = []
        for i in np.where(p.max(1) >= SEG_SCORE)[0]:
            m = cv2.resize(masks[0, i], (w, h)) > 0
            if m.sum() >= MIN_AREA:
                out.append((int(p[i].argmax()), float(p[i].max()), m))
        return out

    def full(self, f):
        return self.run(f)

    def regions(self, f, fg):
        """motion regions only. returns instances in frame coords"""
        H, W = fg.shape
        boxes = motion_boxes(fg)
        if not boxes:
            return []
        if sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in boxes) > 0.5 * H * W:
            return self.run(f)
        out = []
        for x0, y0, x1, y1 in boxes:
            for c, s, m in self.run(f[y0:y1, x0:x1]):
                full = np.zeros((H, W), bool)
                full[y0:y1, x0:x1] = m
                out.append((c, s, full))
        return out


def motion_boxes(fg, min_side=96):
    H, W = fg.shape
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats((fg > 0).astype(np.uint8), connectivity=8)
    boxes = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < MIN_AREA:
            continue
        x, y, w, h = st[i, :4]
        m = max(16, int(0.25 * max(w, h)))
        boxes.append([x - m, y - m, x + w + m, y + h + m])
    merged = True
    while merged:                      # merge overlapping boxes
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    boxes[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del boxes[j]
                    merged = True
                    break
            if merged:
                break
    out = []
    for x0, y0, x1, y1 in boxes:       # square crop (the model input is square), clamped to the frame
        side = min(max(x1 - x0, y1 - y0, min_side), W, H)
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
        nx0 = int(np.clip(cx - side // 2, 0, W - side)); ny0 = int(np.clip(cy - side // 2, 0, H - side))
        out.append((nx0, ny0, nx0 + side, ny0 + side))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--test-frames", help="report.json from bench_foreground.py, to reuse its test frames")
    a = ap.parse_args()
    prev = json.load(open(a.test_frames))["videos"] if a.test_frames else {}
    segs = {k: Seg(k) for k in MODELS}
    report = {}
    for path in a.videos:
        name = os.path.splitext(os.path.basename(path))[0]
        frames, fps = read_all(path)
        frames = crop16(frames)
        h, w = frames[0].shape[:2]
        test_idx = prev.get(name, {}).get("test_frames", [5, 225, 450, 675, 895])
        print(f"{name}: {len(frames)} frames, test frames {test_idx}")
        train = [frames[i] for i in np.linspace(0, len(frames) - 1, N_TRAIN).astype(int)]
        excl = []
        for f in train:
            ex = np.zeros((h, w), bool)
            for _, _, m in segs["Small"].full(f):
                ex |= m
            excl.append(cv2.dilate(ex.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
        mcb = MCB(h, w)
        mcb.train(train, excl)
        fgs = [mcb.apply(f) for f in frames]
        motion_frames = sum(1 for fg in fgs if motion_boxes(fg))

        cols = [["MCB 整段抽樣", {i: fgs[i] for i in test_idx}]]
        rep = {"test_frames": test_idx, "frames": len(frames), "frames_with_motion": motion_frames, "models": {}}
        for k in ("Medium", "Small", "Nano"):          # full frame: test frames only (quality reference)
            s = segs[k]
            s.calls, s.seconds = 0, 0.0
            cols.append([f"{k} 全畫面", {i: hybrid(fgs[i], s.full(frames[i])) for i in test_idx}])
            rep["models"][k] = {"input": s.res, "full_frame_ms": round(s.seconds / s.calls * 1000)}
        for k in ("Small", "Nano"):                    # motion regions: every frame (real cost)
            s = segs[k]
            s.calls, s.seconds = 0, 0.0
            keep = {}
            t = time.time()
            for i, f in enumerate(frames):
                inst = s.regions(f, fgs[i])
                if i in test_idx:
                    keep[i] = hybrid(fgs[i], inst)
            wall = time.time() - t
            cols.append([f"{k} 只跑移動區域", keep])
            full_est = rep["models"][k]["full_frame_ms"] * len(frames) / 1000
            rep["models"][k].update(regions_calls=s.calls, regions_seconds=round(wall, 1),
                                    full_every_frame_seconds_est=round(full_est, 1))
            print(f"  {k:<6} input {s.res}: full frame {rep['models'][k]['full_frame_ms']} ms; "
                  f"regions {s.calls} calls, {wall:.1f}s for {len(frames)} frames "
                  f"(full frame every frame ≈ {full_est:.0f}s)")
        rep["models"]["Medium"]["full_every_frame_seconds_est"] = round(
            rep["models"]["Medium"]["full_frame_ms"] * len(frames) / 1000, 1)
        render(os.path.join(a.out, f"seg_{name}.jpg"), frames, test_idx, cols, fps,
               f"{name} · 分割模型與執行範圍比較（底層皆為 MCB 整段抽樣）")
        report[name] = rep
        with open(os.path.join(a.out, "seg_report.json"), "w") as fp:
            json.dump(report, fp, ensure_ascii=False, indent=2)
    print("done")


if __name__ == "__main__":
    main()
