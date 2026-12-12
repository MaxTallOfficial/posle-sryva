"""oil_press — приёмка 2026-12-12: убраны мешки, бутыли, бидоны и стеллаж, вместо них низкая пустая полка.
Правки — в art/source/oil_press/build_oil_press.py.  art/source/lib/brun.sh art/source/tripo/oil_press_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from old_rebuild import rebuild
rebuild('oil_press')
