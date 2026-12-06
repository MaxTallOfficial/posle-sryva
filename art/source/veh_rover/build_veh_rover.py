# Вездеход — veh_rover (Каталог 3.10, План моделей 4ж) + состояние «экранирование» (узлы shield, shield_door_l/r).
# Образец — короткий пикап-вездеход на шинах сверхнизкого давления класса ТРЭКОЛ: четыре огромных толстых
# колеса с грунтозацепами «ёлочкой», узкий корпус-лодка между колёсами, коробчатая кабина из дюраля на заклёпках
# с плоскими стёклами, короткий капот, кузов-платформа сзади, арки-крылья над колёсами. Признаки из Каталога:
# гидравлика подвески напоказ (продольные рычаги и гидроцилиндры на боку между колёсами), жёлтые силовые модули
# на крыше (рецепт: 4 силовых модуля), выхлопная труба за кабиной, люстра на крыше.
# Экранирование (Каталог: 10 титана, 6 неодимовых магнитов, 4 золота, 2 военных процессора) — узел shield:
# медная клетка из полос поверх кабины (над дверями — створки shield_door_l/r на дверях, в клетке — проём),
# две складные мачты mast_l/mast_r с неодимовыми кольцами, золотые клеммы на углах.
# Масштаб ×1,45 к настоящему (5,0 × 2,8 × 2,4 м до крыши) → 7,3 × 4,1 × 3,45 м до крыши кабины. Площадка 3 × 5 клеток
# (4,5 × 7,5 м). Высоты: крыша кабины 3,45, силовые модули 4,07, крыша клетки 4,17, мачты подняты ≈ 5,03,
# сложены (−120° вокруг X) ≈ 4,2 м — печатает сборка (MAST_TOP_*).
# Перёд — к −Y (к камере), начало — центр основания на земле.
# Тона: светлый дюраль / чёрные шины, рама, рычаги / жёлтые силовые модули, гидроцилиндры, поручни (акцент);
# экранирование + розоватая медь с патиной в стыках, светлое золото клемм, серебро колец.
# Износ по месту: грязь снизу корпуса и крыльев (до ~0,8 м над низом корпуса), выгоревшая крыша, затёртые кромки
# и места у ручек; разномастные панели — левая дверь в выцветшей оливковой краске со сколами до дюраля, заплата
# из тёмного дюраля на капоте со сварным швом. Стёкла — тёмные сине-серые, светлее кверху, один мягкий блик,
# за стеклом — силуэты спинок сидений, руля и приборной панели (в текстуре).
# Подвижное: arm_fl, arm_fr, arm_rl, arm_rr (рычаг подвески, шарнир — ось качания по X) → steer_fl, steer_fr
#   (поворот передних колёс по Z) → wheel_* (вращение по X); door_l, door_r (петли у переднего края, по Z;
#   открыть: door_r −70°, door_l +70°) → shield_door_l, shield_door_r (створки клетки, показываются вместе с shield);
#   tailgate (задний борт, петля внизу, по X); shield (экранирование — показывает игра) → mast_l, mast_r (мачты,
#   шарнир у основания, ось X: сложить назад — −120°).
# Свет: RoverLight (фары, люстра), RoverMod (янтарные огни силовых модулей).
# Пустышки: seat, seat_2, trunk (кузов, тап — 20 ячеек), use (у лестницы справа, на стыке кабины и кузова — со
#   стороны камеры: отсюда герой лезет в кузов), enter_l, enter_r (у лестниц, к дверям), light_l, light_r,
#   light_bar, exhaust (срез трубы, дым вверх), fx_dust_l, fx_dust_r.
# Подъём: на каждом борту лестница (ступени 0,45 / 0,90 / 1,35 / 1,80 м; порог двери 2,03, пол кузова 2,04) и
#   жёлтый поручень на углу кузова.
#
# Запуск (из корня репозитория):
#   T=/private/tmp/claude-501/s/085864068538/scratchpad/stream2p1/tools
#   $T/brun.sh art/source/veh_rover/build_veh_rover.py                                       (→ veh_rover.blend)
#   $T/brun.sh -f art/source/veh_rover/veh_rover.blend art/source/veh_rover/export_veh_rover.py   (→ art/export/veh_rover.glb)
#   $T/brun.sh art/source/lib/building_shots_full.py art/export/veh_rover.glb cells=3x5 out=<папка> [hide=shield,shield_door_l,shield_door_r tag=_plain]
#   $T/brun.sh art/source/lib/icon_render.py art/export/veh_rover.glb kind=building hide=decal,shield
#   $T/brun.sh art/source/lib/icon_render.py art/export/veh_rover.glb kind=building name=veh_rover_shield
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K, kit_p1 as KP, items_s2 as IT, geo, veh_kit as V
from lib.nodes import hx, fm, mixc, maprange, sepxyz, texco

K.reset()
K.hq()
KP.install_hq()
rad = math.radians
B = K.Building('veh_rover', cells=(3, 5))
K.PAL['dural'] = ('tin_plate', '#C9CED2', 0.0, 1.4, dict(under='#EDF0F2', fade='#E1E4E5'), {})
K.PAL['dural_d'] = ('tin_plate', '#8E959C', 0.0, 1.0, dict(under='#B8BEC3', fade='#9AA1A7'), {})
K.PAL['olive_f'] = ('paint_khaki_chipped', '#6A7450', 0.2, 0.5,
                    dict(under='#B4BABF', fade='#7C8662', peel=dict(thr=0.66, scale=2.4, col='#B4BABF')), {})
K.PAL['alloy'] = ('steel_dull', '#3A3E46', 0.22, 0.6, dict(under='#4A4660', fade='#464B54'), {})
K.PAL['hazard'] = ('paint_khaki_chipped', '#F0B81C', 0.12, 0.4, dict(under='#5A5650', fade='#F6CA48'), {})
K.PAL['olive_c'] = ('paint_khaki_chipped', '#56603C', 0.25, 0.5, dict(under='#3E4430', fade='#66704A'), {})
K.PAL['copper_s'] = ('tin_plate', '#DC8C68', 0.0, 0.5, dict(under='#DC8C68', fade='#E9A282'), {})
K.PAL['gold_t'] = ('tin_plate', '#F5CC74', 0.0, 0.4, dict(under='#F5CC74', fade='#FBE0A2'), {})
K.PAL['neo'] = ('tin_plate', '#DCE1E5', 0.0, 0.4, dict(under='#DCE1E5', fade='#E8ECEF'), {})
K.PAL['glass_r'] = ('glass_frosted', '#253140', 0.0, 0.8, dict(under='#253140', fade='#253140'), {})
m = K.mats('alloy', 'graphite', 'rubber', 'hazard', 'black', 'steel_l', 'canvas', 'olive_c', 'rope', 'iron_c')
SEAMS_Z = (2.02, 2.72, 3.42)
DOOR_HANDLES = [(-0.22, 2.36)]


def rub_extra(spots, col='#EEF1F3', r=0.20):
    """затёрто до блеска вокруг ручек дверей (на бортах |x| > 1,15)"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        side = maprange(nt, fm(nt, 'ABSOLUTE', x), 1.12, 1.18, 0.0, 1.0)
        for yc, zc in spots:
            d = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, yc), fm(nt, 'SUBTRACT', y, yc)),
                                 fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', z, zc), fm(nt, 'SUBTRACT', z, zc))))
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, d, r, r * 0.35, 0.0, 0.75), side), c, hx(col))
        return c
    return f


def glass_extra(nt, p, n, c):
    """стекло: светлее кверху, за стеклом — силуэты спинок с подголовниками, руля (слева) и панели; поверх — один
    мягкий диагональный блик на каждом стекле"""
    x, y, z = sepxyz(nt, p)
    nx, ny, nz = sepxyz(nt, texco(nt, None).outputs['Normal'])
    c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, z, 2.35, 3.45, 0.0, 1.0), 0.75), c, hx('#5C6E80'))
    side = maprange(nt, fm(nt, 'SUBTRACT', fm(nt, 'ABSOLUTE', nx), fm(nt, 'ABSOLUTE', ny)), -0.05, 0.05, 0.0, 1.0)
    fb = fm(nt, 'SUBTRACT', 1.0, side)
    front = maprange(nt, ny, -0.2, -0.4, 0.0, 1.0)

    def box2(u, uc, hu, v, top):
        return fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', u, uc)), hu, hu - 0.035, 0.0, 1.0),
                  maprange(nt, v, top, top - 0.035, 0.0, 1.0))
    sil = 0.0
    for xc in (-0.52, 0.52):                                   # спинки спереди и сзади (лобовое, заднее окно)
        sb = fm(nt, 'MAXIMUM', box2(x, xc, 0.30, z, 3.02), box2(x, xc, 0.15, z, 3.20))
        sil = fm(nt, 'MAXIMUM', sil, fm(nt, 'MULTIPLY', sb, fb))
    sb = fm(nt, 'MAXIMUM', box2(y, -1.40, 0.10, z, 3.02), box2(y, -1.38, 0.07, z, 3.20))      # спинка сбоку
    sil = fm(nt, 'MAXIMUM', sil, fm(nt, 'MULTIPLY', sb, side))
    # руль водителя (слева, −X): спереди — эллипс, сбоку — узкий наклонный овал
    e = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'POWER', fm(nt, 'DIVIDE', fm(nt, 'ADD', x, 0.52), 0.24), 2.0),
                          fm(nt, 'POWER', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, 2.62), 0.13), 2.0)))
    ring = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', e, 1.0)), 0.24, 0.13, 0.0, 1.0)
    sil = fm(nt, 'MAXIMUM', sil, fm(nt, 'MULTIPLY', ring, fm(nt, 'MULTIPLY', front, fb)))
    e2 = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'POWER', fm(nt, 'DIVIDE', fm(nt, 'ADD', y, 2.02), 0.06), 2.0),
                           fm(nt, 'POWER', fm(nt, 'DIVIDE', fm(nt, 'SUBTRACT', z, 2.72), 0.24), 2.0)))
    ring2 = maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', e2, 1.0)), 0.40, 0.22, 0.0, 1.0)
    sil = fm(nt, 'MAXIMUM', sil, fm(nt, 'MULTIPLY', ring2, side))
    # панель приборов: тёмная полоса внизу лобового и передних боковых стёкол
    dash_f = fm(nt, 'MULTIPLY', maprange(nt, z, 2.47, 2.43, 0.0, 1.0), fm(nt, 'MULTIPLY', front, fb))
    dash_s = fm(nt, 'MULTIPLY', fm(nt, 'MULTIPLY', maprange(nt, z, 2.62, 2.58, 0.0, 1.0), maprange(nt, y, -1.86, -1.90, 0.0, 1.0)), side)
    sil = fm(nt, 'MAXIMUM', sil, fm(nt, 'MAXIMUM', dash_f, dash_s))
    c = mixc(nt, fm(nt, 'MULTIPLY', sil, 0.85), c, hx('#0D1217'))
    # блик: одна мягкая диагональная полоса на стекло (период ≈ ширина стекла)
    u = fm(nt, 'ADD', fm(nt, 'MULTIPLY', y, side), fm(nt, 'MULTIPLY', x, fb))
    fr = fm(nt, 'FRACT', fm(nt, 'DIVIDE', fm(nt, 'ADD', u, fm(nt, 'MULTIPLY', z, 0.8)), 1.1))
    d = fm(nt, 'MULTIPLY', fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', fr, 0.5)), 1.1)
    return mixc(nt, maprange(nt, d, 0.10, 0.02, 0.0, 0.5), c, hx('#A8BACB'))


def gloss_extra(nt, p, n, c):
    """золото: светлый блик сверху, тёплая тень снизу — глянец в запечённом цвете"""
    nz = sepxyz(nt, texco(nt, None).outputs['Normal'])[2]
    c = mixc(nt, maprange(nt, nz, 0.45, 0.85, 0.0, 0.6), c, hx('#FFF4D2'))
    return mixc(nt, maprange(nt, nz, -0.1, -0.6, 0.0, 0.45), c, hx('#B8862E'))


rivets = V.rivet_extra(z_lines=SEAMS_Z + (1.02, 1.98), y_lines=(-2.70, -1.05, -0.05, 0.15, 3.38), x_lines=(-1.15, 1.15))
m['dural'] = V.mat_clean('dural', 'B_dural', dirt=0.55, fade=0.5, zlow=1.05, zhigh=1.85, edge_thr=0.3, dirt_col='#8A7F69',
                         contrast=0.7, extra=V.chain(rivets, rub_extra(DOOR_HANDLES)))
m['dural_d'] = V.mat_clean('dural_d', 'B_dural_patch', dirt=0.3, fade=0.3, zlow=1.05, zhigh=1.85, contrast=0.9)
m['olive_door'] = K.mat('olive_f', name='B_olive_door', extra=rub_extra(DOOR_HANDLES, col='#C4CACE'))
m['copper_s'] = K.mat('copper_s', contrast=0.7, edge=0.7, edge_col='#FFD9C2', edge_r=0.006, cav=0.9, cav_col='#3E9478',
                      cav_d=0.05)
m['gold'] = K.mat('gold_t', name='B_gold_t', contrast=0.6, edge=0.8, edge_col='#FFF4D6', edge_r=0.01, extra=gloss_extra)
m['glass'] = K.mat('glass_r', name='B_glass_r', contrast=0.2, bump=0.0, edge=0.15, extra=glass_extra)
m['light'] = K.mat('glass_c', name='RoverLight', emit=('#FFE6B0', 3.0))
m['modlight'] = K.mat('hazard', name='RoverMod', emit=('#FFB030', 3.0))
B.node('Details')

YF, YR, XW, ZW = -2.05, 2.00, 1.53, 0.98          # оси колёс
RT, WT, RR = 0.98, 0.86, 0.42                     # шина: радиус, ширина, посадка на диск
BW = 1.00                                          # полуширина корпуса-лодки между колёсами
CW = 1.18                                          # полуширина кабины и кузова

# ---------- рама и корпус-лодка ----------
B.add('chassis', K.merge(*[K.box((0.16, 6.5, 0.22), (sx * 0.60, 0.0, 0.90)) for sx in (-1, 1)],
                         *[K.box((1.04, 0.14, 0.16), (0, y, 0.90)) for y in (-2.9, -1.0, 1.0, 2.9)]), m['alloy'], uvw=0.8)
hull = V.slab_x([(-3.30, 1.20), (-3.05, 1.00), (3.10, 1.00), (3.35, 1.25), (3.35, 2.00), (-3.30, 2.00)], BW, 0.08, 0.06)
B.add('hull', hull, m['dural'], uvw=1.2)
# капот (уже кабины) с решёткой и фарами
hood = V.slab_x([(-3.48, 1.10), (-2.70, 1.10), (-2.70, 2.40), (-3.22, 2.30), (-3.48, 2.05)], 0.92, 0.08, 0.06)
B.add('hood', hood, m['dural'], uvw=1.0)
B.add('grille', K.merge(*[K.box((1.10, 0.04, 0.05), (0, -3.50, 1.42 + k * 0.10)) for k in range(5)]), m['graphite'], uvw=0.4)
for sx in (-1, 1):
    hb = geo.bm_lathe([(0.0, -0.12), (0.13, -0.12), (0.15, -0.06), (0.15, 0.04)], axis='Y')
    geo.move(hb, Vector((sx * 0.64, -3.50, 1.78)))
    B.add('lamp_body', hb, m['graphite'], uvw=0.3, smooth=True)
    B.add('lamp_glass', K.disc((sx * 0.64, -3.625, 1.78), 0.125, 0.01, 'Y'), m['light'], uvw=0.2)
B.add('bumper', K.merge(K.box((2.10, 0.22, 0.26), (0, -3.58, 1.18), r=0.03),
                        K.box((0.20, 0.30, 0.20), (-0.6, -3.45, 1.12)), K.box((0.20, 0.30, 0.20), (0.6, -3.45, 1.12))),
      m['alloy'], uvw=0.6)
B.add('tow_hooks', K.merge(*[K.merge(K.box((0.05, 0.16, 0.05), (sx * 0.75, -3.76, 1.08)),
                                       K.box((0.05, 0.05, 0.14), (sx * 0.75, -3.82, 1.13)),
                                       K.box((0.05, 0.10, 0.05), (sx * 0.75, -3.79, 1.19))) for sx in (-1, 1)]),
      m['hazard'], 'Details', uvw=0.1)

# заплата из тёмного дюраля на капоте со сварным швом (капот правили после удара)
PA = 10.89                                           # уклон верха капота
ca, sa = math.cos(rad(PA)), math.sin(rad(PA))
PC = Vector((-0.16, -2.96, 2.358))
B.add('bonnet_patch', K.box((0.92, 0.32, 0.012), tuple(PC), rot=(PA, 0, 0)), m['dural_d'], uvw=0.4)
beads = []
for dy in (-0.165, 0.165):
    beads.append(K.box((0.94, 0.022, 0.014), (PC.x, PC.y + dy * ca, PC.z + dy * sa + 0.004), rot=(PA, 0, 0)))
for dx in (-0.47, 0.47):
    beads.append(K.box((0.022, 0.34, 0.014), (PC.x + dx, PC.y, PC.z + 0.004), rot=(PA, 0, 0)))
B.add('weld_seam', K.merge(*beads), m['iron_c'], 'Details', uvw=0.1)

# ---------- кабина ----------
cab = V.slab_x([(-2.70, 2.00), (0.15, 2.00), (0.15, 3.45), (-2.25, 3.45), (-2.70, 2.15)], CW, 0.10, 0.07)
B.add('cab', cab, m['dural'], uvw=1.2)
# стёкла: лобовое (2 половины), боковые задние, заднее
ws = []
for sx in (-1, 1):
    ws.append(K.box((1.02, 0.04, 1.22), (sx * 0.56, -2.49, 2.80), rot=(-20, 0, 0)))
B.add('ws_glass', K.merge(*ws), m['glass'], uvw=0.5)
B.add('ws_pillar', K.box((0.08, 0.06, 1.28), (0, -2.51, 2.80), rot=(-20, 0, 0)), m['dural'], uvw=0.2)
B.add('side_glass', K.merge(*[K.box((0.03, 0.92, 0.95), (sx * (CW + 0.005), -1.68, 2.95)) for sx in (-1, 1)],
                            K.box((1.50, 0.03, 0.70), (0, 0.165, 3.00))), m['glass'], uvw=0.5)     # большие окна, как у прототипа
B.add('cab_seams', K.merge(*[K.box((0.025, 0.02, 1.35), (sx * (CW + 0.008), y, 2.72)) for sx in (-1, 1) for y in (-2.20, -1.17)],
                           *[K.box((0.02, 2.80, 0.03), (sx * (CW + 0.008), -1.25, 2.42)) for sx in (-1, 1)]),
      m['alloy'], 'Details', uvw=0.2)
# двери на петлях у переднего края (окно двери — на двери); левая — чужая, в выцветшей оливковой краске
for sx, nd in ((-1, 'door_l'), (1, 'door_r')):
    hx_ = sx * (CW + 0.02)
    V.node(B, nd, (hx_, -1.10, 2.70))
    B.add(nd + '_panel', K.box((0.04, 1.05, 1.34), (hx_, -0.58, 2.70), r=0.015),
          m['olive_door'] if sx < 0 else m['dural'], nd, uvw=0.6)
    B.add(nd + '_glass', K.box((0.03, 0.82, 0.85), (hx_ + sx * 0.022, -0.60, 2.95)), m['glass'], nd, uvw=0.3)
    B.add(nd + '_handle', K.box((0.05, 0.18, 0.05), (hx_ + sx * 0.035, -0.22, 2.36), r=0.012), m['black'], nd, uvw=0.1)
    # зеркало на штанге
    B.add('mirror', K.merge(K.cyl((sx * CW, -2.50, 2.85), (sx * (CW + 0.32), -2.62, 2.95), 0.02, cap=False),
                            K.box((0.06, 0.18, 0.28), (sx * (CW + 0.36), -2.63, 2.95), r=0.02)), m['black'], 'Details',
          uvw=0.1, smooth=True)

# ---------- подъём: лестница на каждом борту (стык кабины и кузова) и поручень на углу кузова ----------
LZ = (0.45, 0.90, 1.35, 1.80)                     # ступени; порог двери 2,03, пол кузова 2,04
for sx in (-1, 1):
    B.add('ladder_rails', K.merge(*[K.box((0.04, 0.05, 1.72), (sx * 1.25, y, 1.16)) for y in (-0.27, 0.27)]),
          m['steel_l'], uvw=0.4)
    B.add('ladder_treads', K.merge(*[K.box((0.22, 0.50, 0.035), (sx * 1.16, 0.0, z), r=0.008) for z in LZ]), m['steel_l'],
          uvw=0.4)
    B.add('ladder_lips', K.merge(*[K.box((0.02, 0.50, 0.03), (sx * 1.275, 0.0, z + 0.004)) for z in LZ]), m['hazard'],
          'Details', uvw=0.1)
    B.add('ladder_brackets', K.merge(*[K.box((0.26, 0.04, 0.05), (sx * 1.13, y, z)) for y in (-0.27, 0.27) for z in (1.20, 1.97)]),
          m['alloy'], 'Details', uvw=0.1)
    B.add('grab_handle', K.cyl((sx * 1.25, 0.42, 2.10), (sx * 1.25, 0.42, 2.96), 0.024), m['hazard'], uvw=0.2, smooth=True)
    B.add('grab_mounts', K.merge(*[K.box((0.08, 0.04, 0.04), (sx * 1.215, 0.42, z)) for z in (2.20, 2.86)]), m['alloy'],
          'Details', uvw=0.1)

# ---------- крыша: багажник, силовые модули, люстра ----------
rack = [K.box((0.06, 2.30, 0.06), (sx * 1.02, -1.08, 3.62)) for sx in (-1, 1)] + \
       [K.box((2.10, 0.06, 0.06), (0, y, 3.62)) for y in (-2.12, 0.05)] + \
       [K.box((0.05, 0.05, 0.17), (sx * 1.02, y, 3.53)) for sx in (-1, 1) for y in (-2.08, -1.08, 0.0)]
B.add('roof_rack', K.merge(*rack), m['black'], uvw=0.4)
mods, stripes, lamps = [], [], []
for y in (-1.62, -0.58):
    mods.append(K.box((1.30, 0.80, 0.42), (0, y, 3.86), r=0.05))
    stripes += [K.box((0.10, 0.82, 0.44), (x, y, 3.86)) for x in (-0.50, -0.30, 0.30, 0.50)]
    lamps.append(K.box((0.20, 0.03, 0.07), (0.0, y - 0.41, 3.96)))
B.add('power_modules', K.merge(*mods), m['hazard'], uvw=0.6)
B.add('module_stripes', K.merge(*stripes), m['black'], 'Details', uvw=0.3)
B.add('module_lamps', K.merge(*lamps), m['modlight'], 'Details', uvw=0.1)
B.add('module_cable', K.tube([(0.55, -1.20, 3.80), (0.62, -1.10, 3.70), (0.62, -0.98, 3.78)], 0.03), m['black'], 'Details',
      uvw=0.1, smooth=True)
B.add('light_bar', K.box((1.80, 0.16, 0.16), (0, -2.22, 3.70), r=0.03), m['graphite'], uvw=0.3)
B.add('light_bar_lamps', K.merge(*[K.box((0.34, 0.02, 0.10), (x, -2.305, 3.70)) for x in (-0.6, -0.2, 0.2, 0.6)]),
      m['light'], uvw=0.1)

# ---------- кузов-платформа ----------
B.add('bed_floor', K.box((2 * CW, 3.15, 0.08), (0, 1.82, 2.04)), m['alloy'], uvw=0.8)
B.add('bed_sides', K.merge(*[K.box((0.05, 3.15, 0.52), (sx * (CW - 0.025), 1.82, 2.34), r=0.012) for sx in (-1, 1)],
                           K.box((2 * CW, 0.06, 0.62), (0, 0.27, 2.39), r=0.012)), m['dural'], uvw=0.9)
B.add('bed_ribs', K.merge(*[K.box((0.06, 0.06, 0.52), (sx * (CW + 0.01), y, 2.34)) for sx in (-1, 1) for y in (0.95, 1.80, 2.65)]),
      m['alloy'], 'Details', uvw=0.1)
B.node('tailgate', (0, 3.38, 2.08))
B.add('tailgate_panel', K.box((2 * CW - 0.04, 0.06, 0.50), (0, 3.38, 2.33), r=0.012), m['dural'], 'tailgate', uvw=0.6)
B.add('tailgate_lamps', K.merge(*[K.box((0.22, 0.03, 0.10), (sx * 0.85, 3.42, 2.45)) for sx in (-1, 1)]), m['graphite'],
      'tailgate', uvw=0.1)
# груз: брезентовый тюк под верёвкой, ящики, канистра
tarp = K.box((1.70, 1.40, 0.62), (-0.10, 2.35, 2.40), r=0.20)
B.add('tarp', tarp, m['canvas'], uvw=0.8, smooth=True)
B.add('tarp_ropes', K.merge(*[K.box((1.74, 0.04, 0.03), (-0.10, y, 2.72)) for y in (1.95, 2.75)],
                            *[K.box((0.04, 1.44, 0.03), (x, 2.35, 2.72)) for x in (-0.60, 0.40)]), m['rope'], 'Details', uvw=0.2)
B.add('crates', K.merge(K.box((0.80, 0.55, 0.42), (-0.55, 0.85, 2.29), r=0.02), K.box((0.60, 0.50, 0.36), (0.55, 0.80, 2.26), r=0.02),
                        K.box((0.60, 0.50, 0.30), (0.55, 0.80, 2.60), r=0.02)), m['olive_c'], uvw=0.6)
B.add('crate_marks', K.merge(K.box((0.30, 0.01, 0.10), (-0.55, 0.57, 2.34)), K.box((0.24, 0.01, 0.08), (0.55, 0.545, 2.28))),
      m['hazard'], 'Details', uvw=0.1)
B.add('jerrycan', K.box((0.20, 0.40, 0.48), (0.92, 1.55, 2.32), r=0.03), m['olive_c'], uvw=0.4)
# выхлопная труба за кабиной (справа)
B.add('exhaust_pipe', K.merge(K.cyl((0.92, 0.32, 1.90), (0.92, 0.32, 3.75), 0.065, cap=False),
                              K.cyl((0.92, 0.32, 3.75), (0.92, 0.38, 3.82), 0.065)), m['iron_c'], uvw=0.4, smooth=True)
B.add('exhaust_clamp', K.merge(*[K.box((0.10, 0.20, 0.04), (0.92, 0.22, z)) for z in (2.40, 3.20)]), m['alloy'], 'Details', uvw=0.1)

# ---------- крылья над колёсами: дуга из 32 сегментов ----------
for sx in (-1, 1):
    for ya in (YF, YR):
        B.add('fender', V.arc_sheet((sx * XW, ya, ZW), RT + 0.12, 8.0, 172.0, 1.06, 0.035, 32), m['dural'], uvw=1.0,
              smooth=True)
        B.add('fender_brace', K.merge(K.box((0.56, 0.08, 0.06), (sx * 1.25, ya - 0.55, 2.02)),
                                      K.box((0.56, 0.08, 0.06), (sx * 1.25, ya + 0.55, 2.02))), m['alloy'], 'Details', uvw=0.1)

# ---------- подвеска напоказ: рычаги и гидроцилиндры ----------
hyd_b, hyd_r, hoses = [], [], []
for sx in (-1, 1):
    for ya, toward in ((YF, 1), (YR, -1)):
        nd_arm = 'arm_%s%s' % ('f' if ya < 0 else 'r', 'l' if sx < 0 else 'r')
        yp = ya + toward * 1.38                     # ось качания рычага ближе к середине
        B.node(nd_arm, (sx * 1.12, yp, 1.02))
        B.add(nd_arm + '_beam', K.beam((sx * 1.12, ya, ZW), (sx * 1.12, yp, 1.02), 0.20, 0.14, up=(0, 0, 1), r=0.03),
              m['alloy'], nd_arm, uvw=0.5)
        B.add(nd_arm + '_pin', K.cyl((sx * 1.00, yp, 1.02), (sx * 1.24, yp, 1.02), 0.06), m['steel_l'], nd_arm, uvw=0.1,
              smooth=True)
        # цилиндр: корпус к раме сверху, шток к рычагу
        a = Vector((sx * 1.14, ya + toward * 0.80, 1.06))
        b = Vector((sx * 1.08, ya + toward * 1.55, 1.86))
        mid = a.lerp(b, 0.45)
        hyd_r.append(K.cyl(tuple(a), tuple(mid), 0.042, cap=False))
        hyd_b.append(K.cyl(tuple(a.lerp(b, 0.40)), tuple(b), 0.090))
        hoses.append(K.cyl(tuple(b + Vector((0, 0, -0.10))), (sx * 0.98, ya + toward * 1.75, 1.55), 0.022, cap=False))   # шланг
        if ya < 0:
            nd_st = 'steer_f' + ('l' if sx < 0 else 'r')
            V.node(B, nd_st, (sx * XW, ya, ZW), parent=nd_arm)
            par = nd_st
        else:
            par = nd_arm
        nd_w = 'wheel_%s%s' % ('f' if ya < 0 else 'r', 'l' if sx < 0 else 'r')
        c = (sx * XW, ya, ZW)
        mt = V.tire_mat('rubber', 'RoverTire_' + nd_w[-2:], c, RT, WT, 16, 0.6)
        mr = V.rim_mat('steel_l', 'RoverRim_' + nd_w[-2:], c, RR, 'wide', 16)
        V.wheel(B, nd_w, c, RT, WT, RR, sx, mt, mr, m['iron_c'], parent=par, lug=0.035, n_lug=16, chevron=0.6,
                rim='wide', balloon=0.06, nuts=6)
B.add('hyd_body', K.merge(*hyd_b), m['hazard'], uvw=0.4, smooth=True)     # жёлтые, как у спецтехники
B.add('hyd_rod', K.merge(*hyd_r), m['steel_l'], uvw=0.2, smooth=True)
B.add('hyd_hoses', K.merge(*hoses), m['black'], 'Details', uvw=0.2, smooth=True)
B.add('hyd_brackets', K.merge(*[K.box((0.14, 0.18, 0.14), (sx * 1.04, ya + t * 1.55, 1.86)) for sx in (-1, 1)
                                for ya, t in ((YF, 1), (YR, -1))]), m['alloy'], 'Details', uvw=0.1)

# ---------- экранирование (состояние): медная клетка, складные мачты с неодимовыми кольцами, золотые клеммы ----------
B.node('shield', (0, -1.25, 3.3))
SX, SY0, SY1, SZ0, SZ1, SZR = CW + 0.12, -2.86, 0.28, 2.04, 3.60, 4.16      # SZR — крыша клетки выше силовых модулей
DY0, DY1 = -1.25, -0.02                                             # проём над дверью (створка — на двери)
strips = []
ys = [SY0 + (SY1 - SY0) * k / 9 for k in range(10)]
for y in [y for y in ys if y < DY0 - 0.05 or y > DY1 + 0.05]:      # бока: вертикальные полосы
    for sx in (-1, 1):
        strips.append(K.box((0.025, 0.05, SZ1 - SZ0), (sx * SX, y, (SZ0 + SZ1) / 2)))
for y in (DY0, DY1):                                                # рамка проёма
    for sx in (-1, 1):
        strips.append(K.box((0.03, 0.06, SZ1 - SZ0), (sx * SX, y, (SZ0 + SZ1) / 2)))
for z in (2.45, 3.05):                                              # пояса бортов — с проёмом над дверью
    for sx in (-1, 1):
        for y0, y1 in ((SY0, DY0), (DY1, SY1)):
            strips.append(K.box((0.03, y1 - y0, 0.05), (sx * SX, (y0 + y1) / 2, z)))
for sx in (-1, 1):
    strips.append(K.box((0.03, SY1 - SY0, 0.05), (sx * SX, (SY0 + SY1) / 2, SZ1)))
for z in (2.45, 3.05, SZ1):                                         # перёд и зад: пояса
    for y in (SY0, SY1):
        strips.append(K.box((2 * SX, 0.03, 0.05), (0, y, z)))
for x in [-SX + 2 * SX * k / 7 for k in range(8)]:                  # перёд и зад: вертикальные до крыши
    for y in (SY0, SY1):
        strips.append(K.box((0.05, 0.025, SZR - SZ0), (x, y, (SZ0 + SZR) / 2)))
for x in [-SX + 2 * SX * k / 7 for k in range(8)]:                  # крыша
    strips.append(K.box((0.05, SY1 - SY0, 0.025), (x, (SY0 + SY1) / 2, SZR)))
for y in ys:
    strips.append(K.box((2 * SX, 0.05, 0.025), (0, y, SZR)))
posts = [K.box((0.08, 0.08, SZR - SZ0), (sx * SX, y, (SZ0 + SZR) / 2)) for sx in (-1, 1) for y in (SY0, SY1)]
posts += [K.box((0.06, 0.06, SZR - SZ1), (sx * SX, y, (SZ1 + SZR) / 2)) for sx in (-1, 1) for y in (-2.16, -1.25, -0.02)]
B.add('shield_cage', K.merge(*strips, *posts), m['copper_s'], 'shield', uvw=0.8)
# створки клетки на дверях: ходят с дверью, показываются вместе с shield
for sx, nd in ((-1, 'door_l'), (1, 'door_r')):
    sd = 'shield_door_' + nd[-1]
    V.node(B, sd, (sx * (CW + 0.02), -1.10, 2.70), parent=nd)
    ds = [K.box((0.025, 0.05, 1.20), (sx * SX, y, 2.70)) for y in (-0.98, -0.70, -0.42, -0.14)]
    ds += [K.box((0.03, 0.96, 0.05), (sx * SX, -0.56, z)) for z in (2.45, 3.05)]
    ds += [K.box((0.07, 0.03, 0.03), (sx * (SX - 0.04), y, z)) for y in (-0.98, -0.14) for z in (2.45, 3.05)]
    B.add(sd + '_cage', K.merge(*ds), m['copper_s'], sd, uvw=0.4)
# золотые клеммы: круглые, с куполом — сверху на углах клетки
term = []
for sx in (-1, 1):
    for y in (SY0, SY1):
        t = geo.bm_lathe([(0.065, -0.045), (0.065, 0.01), (0.0, 0.05)], axis='Z', cap0=False, cap1=False)
        geo.move(t, Vector((sx * SX, y, SZR + 0.03)))
        term.append(t)
B.add('shield_terminals', K.merge(*term), m['gold'], 'shield', uvw=0.2, smooth=True)
# мачты: шарнир у основания (ось X), сложить назад — поворот −120°
MZ = SZR + 0.03
mast_nodes, RINGS = [], []
for sx in (-1, 1):
    nd = 'mast_' + ('l' if sx < 0 else 'r')
    mx, my = sx * (SX - 0.16), SY1 - 0.12
    B.add(nd + '_base', K.box((0.16, 0.12, 0.03), (mx, my, SZR + 0.01)), m['copper_s'], 'shield', uvw=0.1)
    V.node(B, nd, (mx, my, MZ), parent='shield')
    mast_nodes.append(nd)
    B.add(nd + '_knuckle', K.cyl((mx - 0.06, my, MZ), (mx + 0.06, my, MZ), 0.035, cap=False), m['copper_s'], nd, uvw=0.1,
          smooth=True)
    B.add(nd + '_pole', K.cyl((mx, my, MZ), (mx, my, MZ + 0.82), 0.045, cap=False), m['copper_s'], nd, uvw=0.3, smooth=True)
    rg = []
    for dz in (0.33, 0.63):
        r_ = geo.bm_lathe([(0.19, -0.035), (0.19, 0.035), (0.05, 0.045)], axis='Z', cap0=False, cap1=False)
        geo.move(r_, Vector((mx, my, MZ + dz)))
        rg.append(r_)
    tip = geo.bm_lathe([(0.06, -0.02), (0.06, 0.02), (0.0, 0.07)], axis='Z', cap0=False, cap1=False)
    geo.move(tip, Vector((mx, my, MZ + 0.84)))
    B.add(nd + '_tip', tip, m['gold'], nd, uvw=0.1, smooth=True)
    RINGS.append((nd, mx, my, rg))                 # кольца — после материала (полоса блика по их высотам)


def neo_extra(rings_xyz):
    """неодим: яркое серебро, светлая полоса блика по верху кольца, низ темнее"""
    def f(nt, p, n, c):
        x, y, z = sepxyz(nt, p)
        for mx, my, zc in rings_xyz:
            r = fm(nt, 'SQRT', fm(nt, 'ADD', fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', x, mx), fm(nt, 'SUBTRACT', x, mx)),
                                 fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', y, my), fm(nt, 'SUBTRACT', y, my))))
            outer = maprange(nt, r, 0.16, 0.18, 0.0, 1.0)
            dz = fm(nt, 'SUBTRACT', z, zc)
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, dz, -0.005, -0.03, 0.0, 0.45), outer), c, hx('#8E979E'))
            c = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', dz, 0.012)), 0.011, 0.005, 0.0, 1.0),
                            outer), c, hx('#FFFFFF'))
        return c
    return f


m['neo'] = K.mat('neo', contrast=0.5, edge=0.6, edge_col='#FFFFFF', edge_r=0.006,
                 extra=neo_extra([(mx, my, MZ + dz) for _, mx, my, _ in RINGS for dz in (0.33, 0.63)]))
for nd, mx, my, rg in RINGS:
    B.add(nd + '_rings', K.merge(*rg), m['neo'], nd, uvw=0.3, smooth=True)

# ---------- пустышки ----------
B.empty('seat', (-0.50, -1.50, 2.50))
B.empty('seat_2', (0.50, -1.50, 2.50))
B.empty('trunk', (0.0, 1.85, 2.75))
B.empty('use', (1.78, 0.34, 0.0), (0, 0, -90))           # у правой лестницы: отсюда в кузов (пол 2,04 м)
B.empty('enter_l', (-1.78, -0.20, 0.0), (0, 0, 90))       # у лестниц: подъём к дверям (порог 2,03 м)
B.empty('enter_r', (1.78, -0.20, 0.0), (0, 0, -90))
B.empty('light_l', (-0.64, -3.63, 1.78))
B.empty('light_r', (0.64, -3.63, 1.78))
B.empty('light_bar', (0.0, -2.31, 3.70))
B.empty('exhaust', (0.92, 0.40, 3.84))
B.empty('fx_dust_l', (-XW, YR + 0.9, 0.05))
B.empty('fx_dust_r', (XW, YR + 0.9, 0.05))

V.tris_by_node(B)


def top_z(nodes):
    bpy.context.view_layer.update()
    z = -1e9
    for o in B.it.parts:
        if o['node'] in nodes:
            for v in o.data.vertices:
                z = max(z, (o.matrix_world @ v.co).z)
    return z


shield_nodes = ('shield', 'mast_l', 'mast_r')
print('MAST_TOP_UP', round(top_z(shield_nodes), 3))
for nd in mast_nodes:
    B.it.nodes[nd].rotation_euler.x = rad(-120)
print('MAST_TOP_FOLDED', round(top_z(shield_nodes), 3))
for nd in mast_nodes:
    B.it.nodes[nd].rotation_euler.x = 0.0
print('BODY_TOP', round(top_z(('base',)), 3))
B.save(os.path.join(HERE, 'veh_rover.blend'))
