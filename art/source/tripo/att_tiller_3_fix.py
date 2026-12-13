"""att_tiller_3: вал с зубьями — узел Tines, глубина 0,40 → 0,45, точка Stub.
art/source/lib/brun.sh art/source/tripo/att_tiller_3_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_tiller import build

build('att_tiller_3', 0.066)
