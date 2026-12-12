"""scrap_car_s2 — та же правка, что и у scrap_car (ветка s2 внутри). brun.sh scrap_car_s2_fix.py IN OUT"""
import os, runpy
runpy.run_path(os.path.dirname(os.path.abspath(__file__)) + "/scrap_car_fix.py", run_name="__main__")
