"""Бур для руды, тир 3: конус с диском — узел Bit, хвостовик остаётся.
art/source/lib/brun.sh art/source/tripo/att_oredrill_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch2_kit import *

split_tool('att_oredrill_3', 0.118, 'Bit', axis_z=0.06)
