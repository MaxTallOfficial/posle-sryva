"""Бур для руды, тир 2: конус с диском — узел Bit, хвостовик остаётся.
art/source/lib/brun.sh art/source/tripo/att_oredrill_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_oredrill_2', 0.113, 'Bit', axis_z=0.06)
