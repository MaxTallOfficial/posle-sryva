"""ore_incubator_2 — приёмка 2026-12-12: кристаллы и синяя бочка убраны, стойка батарей внутри купола, аноды в ваннах.
Правки — в art/source/ore_incubator_2/build_ore_incubator_2.py.  art/source/lib/brun.sh art/source/tripo/ore_incubator_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from old_rebuild import rebuild
rebuild('ore_incubator_2')
