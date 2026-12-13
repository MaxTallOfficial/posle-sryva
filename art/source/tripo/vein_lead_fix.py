"""Жила свинца: ширина к 2,7 м, порода из песочной в светло-серую (руда серая и под маску не попадает), hit на полосе.
art/source/lib/brun.sh art/source/tripo/vein_lead_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

def grey_rock(c):
    sat = (c.max(-1) - c.min(-1)) / (c.max(-1) + 1e-5)
    warm = smooth(0.11, 0.22, sat)[..., None]
    g = np.clip(lum(c) * 1.2 * np.array((1.0, 0.995, 0.975), np.float32), 0, 1)
    # свинец темнее и с синевой, чтобы кубики читались на серой породе
    lead = c * np.array((0.66, 0.71, 0.82), np.float32)
    return lead * (1 - warm) + g * warm


vein('vein_lead', lambda c: abs(c[0] - c[2]) < 0.07, -0.2, recolor=grey_rock)
