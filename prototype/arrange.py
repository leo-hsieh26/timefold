"""TimeFold prototype: Minimum Overlap arrangement (ADR 0001).

rho(Tube_j at s) = sum over t in [s, s+L-1] of OL(t) / M(t)
  Overlap(x,y,t): number of object bboxes covering pixel (incl. Tube_j itself)
  OL(t) = sum C(Overlap, 2);  M(t) = #pixels with Overlap > 0;  M(t)=0 -> term 0
Candidates s = 0..tau_now (inclusive); smallest rho, earliest on ties; early exit at rho == 0.

Prototype simplification: overlap grid is downsampled by DS (bbox granularity).
"""
import json
import os
import sys
import time

import numpy as np

DS = 4


def integral(a):
    out = np.zeros((a.shape[0], a.shape[1] + 1, a.shape[2] + 1), np.int64)
    out[:, 1:, 1:] = a.cumsum(1).cumsum(2)
    return out


class Timeline:
    def __init__(self, gh, gw):
        self.gh, self.gw = gh, gw
        self.C = np.zeros((0, gh, gw), np.int32)
        self._refresh()

    def _refresh(self):
        C = self.C
        self.base_ol = (C * (C - 1) // 2).sum(axis=(1, 2)).astype(np.float64)
        self.base_m = (C > 0).sum(axis=(1, 2)).astype(np.float64)
        self.ic = integral(C)
        self.iz = integral((C == 0).astype(np.int32))

    @property
    def T(self):
        return self.C.shape[0]

    def rho(self, s, rel, boxes, L):
        """rel: (K,) frame offsets of objects, boxes: (K,4) grid boxes [x0,y0,x1,y1) ."""
        t = s + rel
        inside = t < self.T
        area = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
        sumc = np.zeros(len(rel))
        zeros = area.astype(np.float64).copy()
        if inside.any():
            ti, b = t[inside], boxes[inside]

            def rect(I):
                return I[ti, b[:, 3], b[:, 2]] - I[ti, b[:, 1], b[:, 2]] - I[ti, b[:, 3], b[:, 0]] + I[ti, b[:, 1], b[:, 0]]

            sumc[inside] = rect(self.ic)
            zeros[inside] = rect(self.iz)
        frames = np.arange(L)
        tt = s + frames
        base_ol = np.where(tt < self.T, self.base_ol[np.minimum(tt, max(self.T - 1, 0))] if self.T else 0, 0)
        base_m = np.where(tt < self.T, self.base_m[np.minimum(tt, max(self.T - 1, 0))] if self.T else 0, 0)
        ol = base_ol + np.bincount(rel, weights=sumc, minlength=L)
        m = base_m + np.bincount(rel, weights=zeros, minlength=L)
        with np.errstate(divide="ignore", invalid="ignore"):
            terms = np.where(m > 0, ol / np.where(m > 0, m, 1), 0.0)
        return float(terms.sum())

    def place(self, s, rel, boxes, L):
        need = s + L
        if need > self.T:
            self.C = np.concatenate([self.C, np.zeros((need - self.T, self.gh, self.gw), np.int32)])
        for r, (x0, y0, x1, y1) in zip(rel, boxes):
            self.C[s + r, y0:y1, x0:x1] += 1
        self._refresh()


def main(asset):
    t0 = time.time()
    man = json.load(open(os.path.join(asset, "manifest.json")))
    if not man.get("analysis", {}).get("complete"):
        sys.exit("analysis not complete")
    W, H = man["source"]["width"], man["source"]["height"]
    gw, gh = -(-W // DS), -(-H // DS)
    idx_path = os.path.join(asset, "tubes", "index.json")
    index = json.load(open(idx_path))
    tubes = sorted(index["tubes"], key=lambda t: (t["start_frame"], t["id"]))  # C8

    tl = Timeline(gh, gw)
    tau_now = 0
    for t in tubes:
        frames = json.load(open(os.path.join(asset, "tubes", f"{t['id']:04d}.json")))["frames"]
        L = t["length"]
        rel = np.array([f["frame"] - t["start_frame"] for f in frames], np.int64)
        boxes = np.array([[f["bbox"][0] // DS, f["bbox"][1] // DS, f["bbox"][2] // DS + 1, f["bbox"][3] // DS + 1]
                          for f in frames], np.int64)
        best, best_s = None, 0
        for s in range(0, tau_now + 1):
            r = tl.rho(s, rel, boxes, L)
            if best is None or r < best:   # strict <: earliest on ties
                best, best_s = r, s
                if r == 0:
                    break
        tl.place(best_s, rel, boxes, L)
        t["s_mo"] = best_s
        t["rho_mo"] = round(best, 4)
        tau_now = max(tau_now, best_s + L)

    tau0 = max(t["length"] for t in tubes)
    tau_end = tau_now
    by_id = {t["id"]: t for t in tubes}
    for t in index["tubes"]:
        t["s_mo"], t["rho_mo"] = by_id[t["id"]]["s_mo"], by_id[t["id"]]["rho_mo"]
    with open(idx_path, "w") as fp:
        json.dump(index, fp, ensure_ascii=False)
    man["arrangement"] = {"rule": "ADR-0001", "tau0": tau0, "tau_end": tau_end, "grid_ds": DS,
                          "seconds": round(time.time() - t0, 2)}
    with open(os.path.join(asset, "manifest.json"), "w") as fp:
        json.dump(man, fp, ensure_ascii=False, indent=2)
    validate(index["tubes"], tau0, tau_end)
    n = man["source"]["frames"]
    print(f"tau0={tau0} tau_end={tau_end} (source {n} frames, FRR at k=1: {1 - tau_end / n:.2f}) "
          f"time={time.time() - t0:.2f}s")


def gts(s_mo, k):
    return np.floor(np.asarray(s_mo) * k + 0.5).astype(int)


def validate(tubes, tau0, tau_end):
    """ADR 0002 acceptance checks on the arrangement."""
    s_mo = np.array([t["s_mo"] for t in tubes])
    L = np.array([t["length"] for t in tubes])
    assert (gts(s_mo, 1.0) == s_mo).all(), "k=1 must equal MO"
    assert (gts(s_mo, 0.0) == 0).all(), "k=0 must start all tubes at 0"
    order = np.argsort(s_mo, kind="stable")
    for k in np.linspace(0, 1, 101):
        s = gts(s_mo, k)
        assert (np.diff(s[order]) >= 0).all(), f"order inverted at k={k}"
        assert (s + L).max() <= tau0 + (tau_end - tau0) * k + 1, f"length bound at k={k}"
    print("validate: ADR 0002 acceptance checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
