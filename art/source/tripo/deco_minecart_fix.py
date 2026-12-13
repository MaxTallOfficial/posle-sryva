"""deco_minecart: только размер. Пропорции концепта сохранены (равномерный масштаб, колёса круглые), высота 1,3 м.
art/source/lib/brun.sh art/source/tripo/deco_minecart_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import *

ID = 'deco_minecart'
root, body = load(ID)
lo, hi = bounds()
k = 1.3 / (hi.z - lo.z)
scale_all(k, k, k)
export(ID)
