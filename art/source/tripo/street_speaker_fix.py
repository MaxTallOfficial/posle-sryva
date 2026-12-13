"""Уличный рупор: точка radio_src на хомуте (приёмка 56: модель верна, size_m поправлен в записи).
art/source/lib/brun.sh art/source/tripo/street_speaker_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix56_kit import *

root, body = whole('street_speaker')
put(root, 'radio_src', V(0, 0, 3.5))
end('street_speaker', body)
