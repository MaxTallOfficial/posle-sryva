"""Жила титана: размер 2,7 × 1,8 м; порода из бежевой в серую; полоса почти чёрная, сине-фиолетовый отлив только на светлых гранях.
art/source/lib/brun.sh art/source/tripo/vein_titanium_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

def titan(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    sat = (c.max(-1) - c.min(-1)) / (c.max(-1) + 1e-5)
    ore = (smooth(0.0, 0.05, b - r) * smooth(0.08, 0.16, sat))[..., None]
    warm = (smooth(0.10, 0.2, sat) * smooth(0.0, 0.05, r - b))[..., None]
    L = lum(c)
    rock = np.clip(L * 1.02 * np.array((0.99, 1.0, 1.02), np.float32), 0, 1)
    band = L * 0.3 * np.array((0.95, 0.97, 1.12), np.float32) + smooth(0.40, 0.66, L) * np.array((0.10, 0.07, 0.25), np.float32)
    out = c * (1 - warm) + rock * warm
    return out * (1 - ore) + band * ore


vein('vein_titanium', lambda c: c[2] - c[0] > 0.04, -0.1, recolor=titan)
