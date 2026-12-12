"""scrap_truckcab_s2 — та же правка, что и у scrap_truckcab (ветка s2 внутри). brun.sh scrap_truckcab_s2_fix.py IN OUT"""
import os, runpy
runpy.run_path(os.path.dirname(os.path.abspath(__file__)) + "/scrap_truckcab_fix.py", run_name="__main__")
