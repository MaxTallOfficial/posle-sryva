"""ore_incubator_3 — приёмка 2026-12-12: шесть цилиндров в ряд, труба-коллектор убрана, сзади стойка 5 × 2 и 4 шкафа.
Правки — в art/source/ore_incubator_3/build_ore_incubator_3.py.  art/source/lib/brun.sh art/source/tripo/ore_incubator_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from old_rebuild import rebuild
rebuild('ore_incubator_3')
