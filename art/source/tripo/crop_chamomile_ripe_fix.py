"""crop_chamomile_ripe: принято приёмкой пачки 4 без правок — в игру уходит тот же файл.
art/source/lib/brun.sh art/source/tripo/crop_chamomile_ripe_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import copy_as_is

copy_as_is('crop_chamomile_ripe')
