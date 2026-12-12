"""mine_headframe_3 — приёмка 2026-12-12: руда в вагонетке, куча камней и щит с эмблемой убраны.
Правки — в art/source/mine_headframe_3/build_mine_headframe_3.py.  art/source/lib/brun.sh art/source/tripo/mine_headframe_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from old_rebuild import rebuild
rebuild('mine_headframe_3')
