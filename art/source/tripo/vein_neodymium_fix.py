"""Жила неодима: глубина 0,8 м, hit у нижнего края пролома.
art/source/lib/brun.sh art/source/tripo/vein_neodymium_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

vein('vein_neodymium', hit=(0.0, 0.5, 0.17))
