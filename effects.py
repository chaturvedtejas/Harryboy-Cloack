"""
Magical visual effects — lightweight for real-time FPS.
Ripple/bloom are optional and throttled by FX_EVERY_N_FRAMES.
"""

from __future__ import annotations

import math
import time

import cv2
import numpy as np

import config

_EDGE_KERNEL = np.ones((3, 3), np.uint8)
_GLOW_KERNEL = np.ones((3, 3), np.uint8)


class ParticleSystem:
    def __init__(self, count: int = config.PARTICLE_COUNT) -> None:
        self.count = count
        self.xy = np.zeros((count, 2), dtype=np.float32)
        self.vel = np.zeros((count, 2), dtype=np.float32)
        self.life = np.zeros(count, dtype=np.float32)
        self.size = np.ones(count, dtype=np.float32)
        self._rng = np.random.default_rng()
        self._spawn_cooldown = 0

    def resize(self, count: int) -> None:
        if count == self.count:
            return
        self.__init__(count)

    def spawn_on_mask(self, mask: np.ndarray, n: int = 4) -> None:
        self._spawn_cooldown -= 1
        if self._spawn_cooldown > 0:
            return
        self._spawn_cooldown = 2
        # Contour sample is cheaper than np.where on full HD masks
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return
        pts = np.vstack(contours).reshape(-1, 2)
        if len(pts) == 0:
            return
        idx = self._rng.integers(0, len(pts), size=min(n, len(pts)))
        dead = np.where(self.life <= 0)[0]
        for i, p_i in enumerate(dead[:n]):
            self.xy[p_i] = pts[idx[i]].astype(np.float32)
            self.vel[p_i] = self._rng.normal(0, 1.0, size=2).astype(np.float32)
            self.vel[p_i, 1] -= 1.2
            self.life[p_i] = float(self._rng.uniform(0.35, 0.85))
            self.size[p_i] = float(self._rng.uniform(1.2, 3.0))

    def update_and_draw(self, frame: np.ndarray) -> None:
        alive = self.life > 0
        if not np.any(alive):
            return
        self.xy[alive] += self.vel[alive]
        self.life[alive] -= 0.04
        h, w = frame.shape[:2]
        for i in np.flatnonzero(alive):
            x, y = int(self.xy[i, 0]), int(self.xy[i, 1])
            if 0 <= x < w and 0 <= y < h and self.life[i] > 0:
                r = max(1, int(self.size[i] * self.life[i]))
                cv2.circle(frame, (x, y), r, (255, 255, 60), -1)


class DustSystem:
    def __init__(self, count: int = config.DUST_COUNT) -> None:
        self.count = count
        self._rng = np.random.default_rng()
        self.xy = self._rng.random((count, 2), dtype=np.float32)
        self.phase = self._rng.random(count, dtype=np.float32) * math.tau
        self.speed = self._rng.uniform(0.002, 0.005, size=count).astype(np.float32)

    def resize(self, count: int) -> None:
        if count != self.count:
            self.__init__(count)

    def update_and_draw(self, frame: np.ndarray) -> None:
        h, w = frame.shape[:2]
        t = time.perf_counter()
        # Vectorized positions
        self.xy[:, 1] -= self.speed
        wrap = self.xy[:, 1] < 0
        self.xy[wrap, 1] = 1.0
        self.xy[wrap, 0] = self._rng.random(int(np.count_nonzero(wrap)))
        xs = (self.xy[:, 0] * w).astype(np.int32)
        ys = (self.xy[:, 1] * h + 2.5 * np.sin(t * 2 + self.phase)).astype(np.int32)
        for x, y in zip(xs, ys):
            if 0 <= x < w and 0 <= y < h:
                frame[y, x] = (220, 180, 255)


class MagicEffects:
    def __init__(self) -> None:
        self.glow_enabled = config.MAGIC_GLOW_ENABLED
        self.ripple_enabled = config.RIPPLE_ENABLED
        self.particles = ParticleSystem(config.PARTICLE_COUNT)
        self.dust = DustSystem(config.DUST_COUNT)
        self.fade = 1.0
        self._was_detected = False
        self._activation_until = 0.0
        self._ripple_phase = 0.0
        self._frame_i = 0
        self._cached_glow: np.ndarray | None = None

    def sync_from_config(self) -> None:
        self.glow_enabled = config.MAGIC_GLOW_ENABLED
        self.ripple_enabled = config.RIPPLE_ENABLED
        self.particles.resize(config.PARTICLE_COUNT)
        self.dust.resize(config.DUST_COUNT)

    def on_cloak_state(self, detected: bool) -> None:
        if detected and not self._was_detected:
            self._activation_until = time.perf_counter() + 0.8
            self.fade = 0.35
        self._was_detected = detected
        target = 1.0 if detected else 0.0
        self.fade += (target - self.fade) * config.FADE_SPEED

    def apply(
        self,
        invisible: np.ndarray,
        original: np.ndarray,
        cloak_mask: np.ndarray,
        detected: bool,
    ) -> np.ndarray:
        self._frame_i += 1
        self.on_cloak_state(detected)
        out = invisible

        if 0.05 < self.fade < 0.98:
            out = cv2.addWeighted(invisible, self.fade, original, 1.0 - self.fade, 0)

        run_fx = (self._frame_i % max(1, config.FX_EVERY_N_FRAMES) == 0)

        if self.glow_enabled and detected:
            if run_fx or self._cached_glow is None:
                self._cached_glow = self._build_glow(cloak_mask, out.shape)
            if self._cached_glow is not None:
                out = cv2.add(out, self._cached_glow)
            if run_fx:
                self.particles.spawn_on_mask(cloak_mask, n=3)
            self.particles.update_and_draw(out)

        if self.ripple_enabled and detected and run_fx:
            out = self._cheap_ripple(out, cloak_mask)

        if run_fx:
            self.dust.update_and_draw(out)

        if time.perf_counter() < self._activation_until:
            out = self._activation_burst(out, cloak_mask)

        return out

    def _build_glow(self, mask: np.ndarray, shape: tuple) -> np.ndarray:
        edges = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, _EDGE_KERNEL)
        edges = cv2.dilate(edges, _GLOW_KERNEL, iterations=config.GLOW_THICKNESS)
        glow = np.zeros(shape, dtype=np.uint8)
        glow[edges > 0] = config.COLOR_PURPLE
        return cv2.GaussianBlur(glow, (0, 0), 3)

    def _cheap_ripple(self, frame: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """Edge shimmer without full-frame remap (major FPS saver)."""
        self._ripple_phase += 0.25
        edges = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, _EDGE_KERNEL)
        pulse = int(80 + 60 * abs(math.sin(self._ripple_phase)))
        tint = np.zeros_like(frame)
        tint[edges > 0] = (pulse, pulse // 2, pulse)
        tint = cv2.GaussianBlur(tint, (0, 0), 2)
        return cv2.add(frame, tint)

    def _activation_burst(self, frame: np.ndarray, mask: np.ndarray) -> np.ndarray:
        t = self._activation_until - time.perf_counter()
        pulse = max(0.0, min(1.0, t / 0.8))
        edges = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, _EDGE_KERNEL)
        flash = np.zeros_like(frame)
        flash[edges > 0] = (int(255 * pulse), int(255 * pulse), int(100 * pulse))
        return cv2.add(frame, flash)
