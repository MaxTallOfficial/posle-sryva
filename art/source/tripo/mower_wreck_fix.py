"""mower_wreck — приёмка 2026-12-12: трава и вьюнок убраны, ручка стоит, экран чёрный с трещинами, треугольников ~3000.
Правки — в art/source/mower/build_mower.py (ветки WRECK) и export_mower.py.
art/source/lib/brun.sh art/source/tripo/mower_wreck_fix.py"""
import os, sys, shutil, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from old_rebuild import run, SRC

maps = tempfile.mkdtemp(prefix='maps_')
argv = sys.argv
try:
    sys.argv = argv[:1] + ['--', 'wreck', 'none']          # 'none' — без превью-рендеров
    run(f'{SRC}/mower/build_mower.py', maps)
    sys.argv = argv[:1] + ['--']
    bpy.ops.wm.open_mainfile(filepath=f'{SRC}/mower/mower_wreck.blend')
    run(f'{SRC}/mower/export_mower.py', maps)
finally:
    sys.argv = argv
    shutil.rmtree(maps, ignore_errors=True)
