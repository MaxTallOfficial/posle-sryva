"""mine_portal_deep — принята без правок: выход finish.py идёт в art/export как есть."""
import os, shutil

art = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
shutil.copyfile(f'{art}/concept/tripo/mine_portal_deep/mine_portal_deep.glb', f'{art}/export/mine_portal_deep.glb')
print('EXPORTED mine_portal_deep')
