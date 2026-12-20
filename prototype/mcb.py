"""Multi-layer codebook (MCB) background subtraction, re-implemented for the foreground bake-off.

Basis
- Kim et al. 2005 codebook model: codeword = mean colour + brightness range + frequency + MNRL;
  match = colour distortion + brightness bounds; MNRL filter after training.
- Guo et al. 2013 multi-layer idea, as described by the thesis (p.31-34) and the author:
  16x16 -> 8x8 -> 4x4 block layers (feature = block mean), then the pixel layer.
  A block that matches is background and is not refined further.
- Pixel layer classifies non-matching pixels as shadow / foreground with an RGB cone model.

Parameters from the thesis footnote (p.31): lambda_c = lambda_p = 5.0, alpha = 0.05, eta = 0.7,
theta_color = 3.0, beta = 1.25, gamma = 0.7, updatepixel = 3.
How each one is used here is partly [AI guess]; see PARAM_NOTES.

TimeFold change (author's request): training frames are sampled over the whole video in temporal
order, so an object present at the start is filtered out by MNRL instead of becoming background.
Optionally, pixels covered by instance-segmentation masks are excluded from training.
"""
import numpy as np
import cv2

PARAM_NOTES = {
    "alpha": "codeword learning rate during detection [thesis p.35]",
    "beta, gamma": "brightness bounds [gamma*Imax, min(beta*Imax, Imin/gamma)] (Kim's alpha/beta) [AI guess]",
    "theta_color": "pixel-layer cone half-angle in degrees [thesis p.34; unit is AI guess]",
    "lambda_c": "block-layer colour distortion threshold, 0-255 scale [AI guess]",
    "lambda_p": "pixel-layer colour distortion threshold used in training [AI guess]",
    "eta": "meaning unknown; not used. MNRL filter uses Kim's N/2",
    "updatepixel": "pixel layer is updated every N frames [AI guess]",
    "fake_fg": "pixels foreground with a stable colour for T_ADD frames are absorbed [AI guess]",
}

P = dict(lambda_c=5.0, lambda_p=5.0, alpha=0.05, eta=0.7, theta_color=3.0, beta=1.25, gamma=0.7,
         updatepixel=3)
K = 6               # codewords per point
SHADOW_LOW = 0.5    # shadow: in the cone, brightness in [SHADOW_LOW*Imax, gamma*Imax)  [AI guess]
T_ADD = 150         # fake-foreground absorption, frames (5 s at 30 fps)  [AI guess]
LEVELS = (16, 8, 4)


def _cd_and_I(x, v):
    """x (N,3), v (N,K,3) -> colour distortion (N,K), brightness |x| (N,)"""
    xx = (x * x).sum(1)
    vv = (v * v).sum(2) + 1e-6
    xv = (v * x[:, None, :]).sum(2)
    cd = np.sqrt(np.maximum(xx[:, None] - xv * xv / vv, 0))
    return cd, np.sqrt(xx)


class Layer:
    def __init__(self, n):
        self.v = np.zeros((n, K, 3), np.float32)
        self.imin = np.zeros((n, K), np.float32)
        self.imax = np.zeros((n, K), np.float32)
        self.f = np.zeros((n, K), np.int32)
        self.lam = np.zeros((n, K), np.int32)
        self.p = np.zeros((n, K), np.int32)
        self.q = np.zeros((n, K), np.int32)
        self.valid = np.zeros((n, K), bool)

    def bright_ok(self, I, rows=None):
        imin = self.imin if rows is None else self.imin[rows]
        imax = self.imax if rows is None else self.imax[rows]
        lo = P["gamma"] * imax
        hi = np.minimum(P["beta"] * imax, imin / P["gamma"])
        return (I[:, None] >= lo) & (I[:, None] <= hi)

    def match(self, x, eps, rows=None, cone=False):
        v = self.v if rows is None else self.v[rows]
        valid = self.valid if rows is None else self.valid[rows]
        cd, I = _cd_and_I(x, v)
        if cone:   # angle test: sin(angle) = cd / |x|
            col = cd <= np.sin(np.radians(P["theta_color"])) * np.maximum(I[:, None], 1.0)
        else:
            col = cd <= eps
        return valid & col & self.bright_ok(I, rows), cd, I

    def train_step(self, x, t, use, eps, cone=False):
        m, _, I = self.match(x, eps, cone=cone)
        m &= use[:, None]
        has = m.any(1)
        k = m.argmax(1)
        r = np.nonzero(has)[0]; kk = k[r]
        f = self.f[r, kk].astype(np.float32)[:, None]
        self.v[r, kk] = (self.v[r, kk] * f + x[r]) / (f + 1)
        self.imin[r, kk] = np.minimum(self.imin[r, kk], I[r])
        self.imax[r, kk] = np.maximum(self.imax[r, kk], I[r])
        self.f[r, kk] += 1
        self.lam[r, kk] = np.maximum(self.lam[r, kk], t - self.q[r, kk])
        self.q[r, kk] = t
        r = np.nonzero(~has & use)[0]
        free = ~self.valid[r]
        slot = np.where(free.any(1), free.argmax(1), self.f[r].argmin(1))
        self.v[r, slot] = x[r]
        self.imin[r, slot] = I[r]; self.imax[r, slot] = I[r]
        self.f[r, slot] = 1; self.lam[r, slot] = t - 1; self.p[r, slot] = t; self.q[r, slot] = t
        self.valid[r, slot] = True

    def finish_training(self, n):
        self.lam = np.maximum(self.lam, n - self.q + self.p - 1)
        self.valid &= self.lam <= n / 2          # Kim 2005 MNRL filter

    def update(self, x, rows, m):
        """alpha update of the first matching codeword"""
        has = m.any(1)
        r = rows[has]; kk = m[has].argmax(1); xs = x[has]
        a = P["alpha"]
        self.v[r, kk] = (1 - a) * self.v[r, kk] + a * xs
        I = np.sqrt((xs * xs).sum(1))
        self.imin[r, kk] = (1 - a) * self.imin[r, kk] + a * np.minimum(self.imin[r, kk], I)
        self.imax[r, kk] = (1 - a) * self.imax[r, kk] + a * np.maximum(self.imax[r, kk], I)
        self.f[r, kk] += 1

    def add(self, rows, x):
        I = np.sqrt((x * x).sum(1))
        free = ~self.valid[rows]
        slot = np.where(free.any(1), free.argmax(1), self.f[rows].argmin(1))
        self.v[rows, slot] = x; self.imin[rows, slot] = I; self.imax[rows, slot] = I
        self.f[rows, slot] = 1; self.valid[rows, slot] = True


def block_means(frame, b):
    h, w = frame.shape[:2]
    return cv2.resize(frame, (w // b, h // b), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)


class MCB:
    def __init__(self, h, w):
        assert h % 16 == 0 and w % 16 == 0
        self.h, self.w = h, w
        self.blocks = {b: Layer((h // b) * (w // b)) for b in LEVELS}
        self.pix = Layer(h * w)
        self.cache_v = np.zeros((h * w, 3), np.float32)
        self.cache_n = np.zeros(h * w, np.int32)
        self.t = 0

    def train(self, frames, exclude=None):
        """frames: list of BGR frames in temporal order. exclude: list of bool masks (True = skip)."""
        n = len(frames)
        for t, fr in enumerate(frames, 1):
            ex = exclude[t - 1] if exclude is not None else np.zeros((self.h, self.w), bool)
            for b, L in self.blocks.items():
                use = cv2.resize(ex.astype(np.float32), (self.w // b, self.h // b),
                                 interpolation=cv2.INTER_AREA).reshape(-1) == 0
                L.train_step(block_means(fr, b), t, use, P["lambda_c"])
            self.pix.train_step(fr.reshape(-1, 3).astype(np.float32), t, ~ex.reshape(-1), P["lambda_p"], cone=True)
        for L in (*self.blocks.values(), self.pix):
            L.finish_training(n)
        if exclude is not None:     # points never seen without an object: train them on everything
            for t, fr in enumerate(frames, 1):
                for b, L in self.blocks.items():
                    empty = ~L.valid.any(1)
                    if empty.any():
                        L.train_step(block_means(fr, b), t, empty, P["lambda_c"])
                empty = ~self.pix.valid.any(1)
                if empty.any():
                    self.pix.train_step(fr.reshape(-1, 3).astype(np.float32), t, empty, P["lambda_p"], cone=True)

    def apply(self, frame):
        """returns uint8 mask: 255 foreground, 0 background (shadow counts as background)"""
        self.t += 1
        h, w = self.h, self.w
        unresolved = np.ones((h // 16, w // 16), bool)
        for b in LEVELS:
            if b != 16:
                unresolved = unresolved.repeat(2, 0).repeat(2, 1)
            L = self.blocks[b]
            x = block_means(frame, b)
            rows = np.nonzero(unresolved.reshape(-1))[0]
            m, _, _ = L.match(x[rows], P["lambda_c"], rows)
            hit = m.any(1)
            L.update(x[rows], rows, m)
            flat = unresolved.reshape(-1); flat[rows[hit]] = False
        pix_unres = unresolved.repeat(4, 0).repeat(4, 1).reshape(-1)
        xp = frame.reshape(-1, 3).astype(np.float32)
        rows = np.nonzero(pix_unres)[0]
        m, cd, I = self.pix.match(xp[rows], P["lambda_p"], rows, cone=True)
        bg = m.any(1)
        # shadow: colour direction kept (cone), darker than the codeword  [AI guess]
        cone_ok = cd <= np.sin(np.radians(P["theta_color"] * 2)) * np.maximum(I[:, None], 1.0)
        ratio = I[:, None] / np.maximum(self.pix.imax[rows], 1.0)
        shadow = (self.pix.valid[rows] & cone_ok & (ratio >= SHADOW_LOW) & (ratio < P["gamma"])).any(1)
        fg_rows = rows[~bg & ~shadow]
        if self.t % P["updatepixel"] == 0:
            self.pix.update(xp[rows], rows, m)
        # fake-foreground removal  [AI guess]: stable foreground colour for T_ADD frames -> background
        fg = np.zeros(h * w, bool); fg[fg_rows] = True
        cv_ = self.cache_v[fg_rows]; xs = xp[fg_rows]
        same = np.sqrt(((cv_ - xs) ** 2).sum(1)) <= 3 * P["lambda_p"]
        self.cache_n[~fg] = 0
        self.cache_n[fg_rows] = np.where(same, self.cache_n[fg_rows] + 1, 1)
        self.cache_v[fg_rows] = np.where(same[:, None], 0.9 * cv_ + 0.1 * xs, xs)
        absorb = fg_rows[self.cache_n[fg_rows] >= T_ADD]
        if len(absorb):
            self.pix.add(absorb, self.cache_v[absorb])
            self.cache_n[absorb] = 0
        return (fg.reshape(h, w) * 255).astype(np.uint8)
