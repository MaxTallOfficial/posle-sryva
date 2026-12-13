"""crop_corn_s1: принято приёмкой 2026-12-14 без правок — в игру уходит тот же файл.
Значок — с kind=building (стоя): в пресете item росток лежал и читался как сломанный прут.
art/source/lib/brun.sh art/source/tripo/crop_corn_s1_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b4_kit import copy_as_is

copy_as_is('crop_corn_s1')
