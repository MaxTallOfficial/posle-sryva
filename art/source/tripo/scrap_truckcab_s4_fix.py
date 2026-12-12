"""scrap_truckcab_s4 — рама грузовика, собранная заново (приёмка 2026-12-12): 2 швеллера высотой 0,3 м с тёмной
внутренней полкой, 4 поперечины в половину высоты, 2,4×1,4×0,3. Фактура с картинки.
brun.sh scrap_truckcab_s4_fix.py IN OUT"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from scrap_kit import *

out = scene('scrap_truckcab_s4')
I = 'scrap_truckcab_s4'
rust = mat(I, 'rust', (0.075, 0.296, 0.58, 0.338), (1.8, 0.3), size=512, gain=(1.3, 1.1, 0.95))
dark = flat('scrap_frame_dark', (0.13, 0.085, 0.06))
edge = flat('scrap_frame_edge', (0.72, 0.64, 0.56), 0.22)
bolt = flat('scrap_bolt', (0.62, 0.52, 0.42))

parts = []
for side in (-1, 1):
    parts += channel(2.4, 1.4, side, 0.0, 0.3, rust, dark, edge, flange=0.15, rivets=(bolt, (-1.11, 1.11)))
for x in (-0.99, -0.33, 0.33, 0.99):
    parts.append(box('cross', (0.14, 1.31, 0.15), (x, 0, 0.15), rust, bevel=0.018, long=1, edge=edge))
assemble(parts)
point('hit', (0.45, -0.71, 0.2))
export(out)
