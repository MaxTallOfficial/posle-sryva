"""crop_pumpkin_s1: принято приёмкой 2026-12-14 без правок — в игру уходит тот же файл.
art/source/lib/brun.sh art/source/tripo/crop_pumpkin_s1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import copy_as_is

copy_as_is('crop_pumpkin_s1')
