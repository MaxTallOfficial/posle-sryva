"""card_reader_2: сырой ящик перекошен и мельче (0,34 × 0,24). Построен заново ровным 0,4 × 0,2 × 0,6:
чёрная пластина-считыватель и жёлтая планка, card_slot в центре пластины, use перед приёмником.
art/source/lib/brun.sh art/source/tripo/card_reader_2_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_readers import *

ID = 'card_reader_2'
root, C = begin(ID)
A = body_atlas(C, ((816, 392), (932, 252), (808, 1112), (932, 972)), 1.12)
A.put('plate', (512, 256, 896, 640), rect(C, (398, 512), (688, 554), (398, 802), (688, 850), 384, 384))
A.put('pedge', (896, 256, 1024, 384), np.clip(rect(C, (420, 540), (660, 575), (420, 760), (660, 800), 128, 128) * 1.45, 0, 1))
A.put('stripe', (512, 704, 1024, 768), rect(C, (350, 882), (742, 948), (350, 918), (742, 986), 512, 64))
mat = atlas_mat(ID, A, 0.62)

bm = newbm()
body(bm, A)
slab(bm, A, (-0.13, -0.1, 0.2), (0.13, BY0 + 0.002, 0.45), 0.01, 'plate', edge='pedge', side='pedge')
slab(bm, A, (-0.16, -0.089, 0.1), (0.16, BY0 + 0.002, 0.145), 0.004, 'stripe')
finish_reader(ID, root, bm, mat, 0.325)
