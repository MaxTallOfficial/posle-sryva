"""garage_2 — приёмка 2026-12-12: кран-балка внутри, дверь и окно сзади закрыты блоками, тракторная шина справа от ворот.
Правки — в art/source/garage_2/build_garage_2.py.  art/source/lib/brun.sh art/source/tripo/garage_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from old_rebuild import rebuild
rebuild('garage_2')
