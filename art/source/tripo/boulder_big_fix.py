"""boulder_big — принята без правок: выход finish.py идёт в art/export как есть."""
import os, shutil

art = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
shutil.copyfile(f'{art}/concept/tripo/boulder_big/boulder_big.glb', f'{art}/export/boulder_big.glb')
print('EXPORTED boulder_big')
