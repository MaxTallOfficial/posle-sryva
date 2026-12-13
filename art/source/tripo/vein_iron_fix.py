"""Жила железа: сетка к size_m записи (была на 44 % глубже), точка hit на полосе руды спереди, около 1,1 м.
art/source/lib/brun.sh art/source/tripo/vein_iron_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

rust = lambda c: c[0] - c[2] > 0.2                                   # рыжая ржавчина
grey = lambda c: abs(c[0] - c[2]) < 0.07 and c[0] < 0.6               # серый камень руды
vein('vein_iron', (2.7, 1.8, 1.6), lambda c: rust(c) or grey(c), 0.45)
