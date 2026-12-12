"""overseer_post — приёмка 2026-12-12: на чёрном стекле значок, похожий на «включение» (логотип запрещён).
Узел decal_sign убран, стекло остаётся пустым. Идёт после overseer_post_fix.py.
art/source/lib/brun.sh art/source/tripo/overseer_post_fix2.py"""
import bpy, sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import nb_kit as N

o = N.load('overseer_post')
bpy.data.objects.remove(o['decal_sign'])
N.save('overseer_post')
