"""mine_drift_wall — принята без правок: выход finish.py идёт в art/export как есть."""
import os, shutil

art = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
shutil.copyfile(f'{art}/concept/tripo/mine_drift_wall/mine_drift_wall.glb', f'{art}/export/mine_drift_wall.glb')
print('EXPORTED mine_drift_wall')
