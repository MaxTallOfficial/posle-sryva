"""Пересборка старой (собранной в Blender, не из Tripo) модели и выгрузка в art/export/<id>.glb.
Правки геометрии — в art/source/<id>/build_<id>.py, здесь только сборка → выгрузка; карты-превью — во временную
папку, после выгрузки удаляются. Вызывается из <id>_fix.py:  art/source/lib/brun.sh art/source/tripo/<id>_fix.py"""
import os, re, shutil, tempfile

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(path, maps):
    code = open(path, encoding='utf-8').read()
    code = re.sub(r'/private/tmp/claude-501/s/\d+/scratchpad', maps, code)
    exec(compile(code, path, 'exec'), {'__file__': path, '__name__': '__main__'})


def rebuild(ident, build=None, export=None):
    maps = tempfile.mkdtemp(prefix='maps_')
    try:
        run(f'{SRC}/{build or f"{ident}/build_{ident}.py"}', maps)
        run(f'{SRC}/{export or f"{ident}/export_{ident}.py"}', maps)
    finally:
        shutil.rmtree(maps, ignore_errors=True)
