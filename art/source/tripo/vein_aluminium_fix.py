"""Жила алюминия: принята по приёмке пачки 5 без правок (точка hit из finish.json).
art/source/lib/brun.sh art/source/tripo/vein_aluminium_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

copy('vein_aluminium')
