# Кадры для ревью предметов героя потока 2 — по готовому .glb (честный вид: запечённые карты + тун-шейдер).
#
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/lib/item_shots.py -- art/export/items_p0.glb bat_lead core_simple
#   … -- файл.glb предмет … out=папка frames=close,hands38,hands8,lying,night8
# Кадры каждого предмета — в out/<предмет>/ (по умолчанию временная папка потока 2):
#   01_close.png    — крупно, лежит на траве, 3/4 сверху-спереди-слева;
#   02_hands_3.8m.png / 03_hands_8m.png — в руках у болванки героя (1,75 м), игровая камера 55°, в кадре 3,8 и 8 м;
#   04_lying_3.8m.png — лежит на земле рядом с героем (как лут), игровая камера 3,8 м;
#   05_night_8m.png — в руках ночью (с фонарём героя).
# Позы — POSES ниже (по имени предмета).
import bpy, sys, os, math
from mathutils import Vector, Matrix, Euler

for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH, toon
rad = math.radians

ROOT_DIR = os.path.abspath(os.path.join(HERE, '..', '..'))
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(x.split('=', 1) for x in a if '=' in x)
a = [x for x in a if '=' not in x]
SRC = a[0] if os.path.isabs(a[0]) else os.path.join(ROOT_DIR, '..', a[0])
SRC = os.path.abspath(SRC)
WANT = a[1:]
OUT = OPT.get('out', '/private/tmp/claude-501/s/085864068538/scratchpad/stream2')
FRAMES = OPT.get('frames', 'close,hands38,hands8,lying,night8').split(',')

sc = P.setup_scene((1920, 1080), 32)
SH.make_shelter_ground()
new, roots = IT.import_glb(SRC)
rl = list(roots.values())
if len(rl) == 1 and rl[0].name.startswith('__') and all(c.type == 'EMPTY' for c in rl[0].children):
    rl = list(rl[0].children)
ITEMS = {r.name: r for r in rl}
for o in new:
    if o.type == 'MESH':
        o.pass_index = 1
P.setup_outline([([o for o in new if o.type == 'MESH'], 1, False)])
PARK = Matrix.Translation((60, 60, 0))
for r in ITEMS.values():
    r.matrix_world = PARK

# лампа героя на ночь
lamp_d = bpy.data.lights.new('Lantern', 'SPOT')
lamp_d.spot_size = rad(62)
lamp_d.spot_blend = 0.45
lamp_d.color = (1.0, 0.7, 0.4)
lamp_d.energy = 0.0
lamp = bpy.data.objects.new('Lantern', lamp_d)
sc.collection.objects.link(lamp)
P.add_night_light(lamp_d, 450.0)


def emp(it, name):
    return next((o for o in IT.descendants(ITEMS[it]) if o.name == it + '.' + name), None)


def local(it, name):
    """положение пустышки в осях предмета"""
    bpy.context.view_layer.update()
    e = emp(it, name)
    r = ITEMS[it]
    return r.matrix_world.inverted() @ e.matrix_world.translation if e else None


# ---------- позы ----------
# hero: yaw героя (0 — лицом к камере, −Y), руки — в осях героя (x — влево от героя… см. ниже), предмет — как лежит
# в руке. Оси героя: перёд −Y, правая рука — −X, верх +Z.
def H(RW, x, y, z):
    return RW @ Vector((x, y, z))


def pose_box2(it, RW, yaw):
    """двумя руками перед грудью (батарея): grip_r — в правой руке, grip_l — в левой"""
    gl = local(it, 'grip_l')
    w = gl.length
    hr = H(RW, -w / 2, -0.34, 1.02)
    R = RW.to_3x3().to_4x4()
    M = Matrix.Translation(hr) @ R
    hl = M @ gl
    return M, hr, hl, dict(lean=4)


def pose_hand1(it, RW, yaw, up=0.12, fwd=-0.40, tilt=(0, 0, 0)):
    """одной правой перед собой на уровне груди (рассмотреть, съесть, перевязать)"""
    hr = H(RW, -0.16, fwd, 1.08 + up)
    R = RW.to_3x3().to_4x4() @ Euler([rad(t) for t in tilt]).to_matrix().to_4x4()
    M = Matrix.Translation(hr) @ R
    return M, hr, None, dict(lean=4)


def pose_tool_swing(it, RW, yaw):
    """топор: замах для рубки сбоку — топорище горизонтально справа на высоте пояса, лезвие вперёд"""
    gr, gl = Vector((0, 0, 0)), local(it, 'grip_l')
    dist = (gl - gr).length
    R3 = RW.to_3x3()
    fwd, right, up = R3 @ Vector((0, -1, 0)), R3 @ Vector((-1, 0, 0)), Vector((0, 0, 1))
    hl = H(RW, -0.12, -0.22, 0.98)
    dz = (right * 0.66 - fwd * 0.72 + up * 0.10).normalized()      # от grip_l к grip_r … к голове
    hr = hl + dz * dist
    # оси предмета: от grip_l к grip_r — −Z предмета; лезвие (−Y предмета) — вперёд героя
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), dz, (0, -1, 0), fwd)
    return M, hr, hl, dict(lean=6, twist=-28)


def pose_pick_swing(it, RW, yaw):
    """кирка: замах сверху из-за правого плеча"""
    gl = local(it, 'grip_l')
    dist = gl.length
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hl = H(RW, -0.13, -0.12, 1.36)
    dz = (up * 0.78 - fwd * 0.62).normalized()
    hr = hl + dz * dist
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), dz, (0, -1, 0), fwd * 0.62 + up * 0.78)
    return M, hr, hl, dict(lean=-4, twist=-16)


def pose_shovel(it, RW, yaw):
    """лопата: «отвалить» — Т-ручка у бедра, левая на черенке, полотно лицом вверх"""
    gl = local(it, 'grip_l')
    R3 = RW.to_3x3()
    up = Vector((0, 0, 1))
    hr = H(RW, -0.12, -0.22, 0.84)
    tip = H(RW, 0.10, -0.80, 0.30)
    d = (tip - hr).normalized()
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), d, (1, 0, 0), up)
    hl = M @ gl
    return M, hr, hl, dict(lean=20, twist=-8)


def pose_pipe(it, RW, yaw):
    """труба: замах одной правой — труба над правым плечом, угольник назад-вверх"""
    R3 = RW.to_3x3()
    fwd, right, up = R3 @ Vector((0, -1, 0)), R3 @ Vector((-1, 0, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.30, -0.18, 1.30)
    dz = (right * 0.55 + up * 0.55 - fwd * 0.62).normalized()       # к угольнику (−Z предмета)
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), dz, (0, -1, 0), fwd)
    return M, hr, None, dict(lean=4, twist=-24)


def pose_gun(it, RW, yaw):
    """самопал: рука вытянута к цели"""
    R3 = RW.to_3x3()
    fwd = R3 @ Vector((0, -1, 0))
    hr = H(RW, -0.17, -0.55, 1.30)
    M = IT.pose_item(ITEMS[it], hr, (0, -1, 0), fwd, (0, 0, 1), (0, 0, 1))
    return M, hr, None, dict(lean=2)


POSES = {
    'bat_lead': (pose_box2, 25),
    'core_simple': (lambda it, RW, y: pose_hand1(it, RW, y, tilt=(40, 0, 0)), 25),
    'tool_axe_rusty': (pose_tool_swing, 90), 'tool_axe_1': (pose_tool_swing, 90),
    'tool_pick_1': (pose_pick_swing, 90), 'tool_shovel_1': (pose_shovel, 0),
    'wpn_pipe': (pose_pipe, 60), 'gun_zip_revolver': (pose_gun, 90),
}


# ---------- P1 (пакеты items_p1a…e) ----------
def pose_gun_hip(it, RW, yaw):
    """обрез: двумя руками от бедра — рукоять у правого бедра, стволы вперёд и чуть вверх, левая на цевье"""
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.14, -0.26, 0.98)
    d = (fwd + up * 0.12).normalized()
    M = IT.pose_item(ITEMS[it], hr, (0, -1, 0), d, (0, 0, 1), up)
    gl = local(it, 'grip_l')
    return M, hr, (M @ gl if gl is not None else None), dict(lean=4)


def pose_rifle(it, RW, yaw):
    """винтовка: приклад в плечо, ствол вперёд, левая на цевье"""
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.15, -0.30, 1.32)
    M = IT.pose_item(ITEMS[it], hr, (0, -1, 0), fwd, (0, 0, 1), up)
    gl = local(it, 'grip_l')
    return M, hr, (M @ gl if gl is not None else None), dict(lean=2)


def pose_cutter(it, RW, yaw):
    """резак: двумя руками перед собой, диск вперёд-вниз к шву"""
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.16, -0.22, 1.00)
    d = (fwd - up * 0.45).normalized()
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), d, (1, 0, 0), R3 @ Vector((1, 0, 0)))
    gl = local(it, 'grip_l')
    return M, hr, (M @ gl if gl is not None else None), dict(lean=10)


def pose_rod(it, RW, yaw):
    """удочка: правая у катушки, левая выше, удилище вперёд-вверх (ждём поклёвку)"""
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.14, -0.22, 0.98)
    d = (fwd + up * 0.75).normalized()
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), d, (0, -1, 0), up)
    gl = local(it, 'grip_l')
    return M, hr, (M @ gl if gl is not None else None), dict(lean=2)


def pose_chest(it, RW, yaw):
    """фонарь: на левой лямке на груди (strap), светом вперёд; руки свободны"""
    R3 = RW.to_3x3()
    p = H(RW, 0.12, -0.17, 1.30)
    st = local(it, 'strap') or Vector((0, 0, 0))
    R = R3.to_4x4()
    M = Matrix.Translation(p) @ R @ Matrix.Translation(-st)
    return M, H(RW, -0.18, -0.10, 0.80), None, dict(lean=2)


def pose_back(it, RW, yaw):
    """рюкзак: на спине (только для кадра; на герое — чехол прикида)"""
    R3 = RW.to_3x3()
    p = H(RW, 0.0, 0.30, 1.05)
    M = Matrix.Translation(p) @ R3.to_4x4() @ Matrix.Rotation(rad(180), 4, 'Z')
    return M, H(RW, -0.18, -0.10, 0.80), None, dict(lean=6)


POSES.update({
    'wpn_machete': (pose_pipe, 60), 'wpn_fireaxe': (pose_pick_swing, 90),
    'gun_sawnoff': (pose_gun_hip, 90), 'gun_hunting_rifle': (pose_rifle, 90),
    'thr_can_grenade': (lambda it, RW, y: pose_hand1(it, RW, y, up=0.45, fwd=-0.10), 60),
    'tool_rod_1': (pose_rod, 90), 'tool_cutter_1': (pose_cutter, 90), 'tool_lantern': (pose_chest, 25),
    'pack_cloth': (pose_back, 25),
})


# ---------- P2 (пакеты items_p2a…f, lib/items_p2.py) ----------
def pose_melee1(it, RW, yaw):
    """короткое холодное одной правой: перед собой, остриём вперёд-вверх (готов к маху)"""
    R3 = RW.to_3x3()
    fwd, right, up = R3 @ Vector((0, -1, 0)), R3 @ Vector((-1, 0, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.22, -0.30, 1.05)
    dz = (up * 0.75 - fwd * 0.45 + right * 0.25).normalized()     # к рабочему концу (−Z предмета)
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), dz, (0, -1, 0), fwd)
    return M, hr, None, dict(lean=4, twist=-10)


def pose_thrust(it, RW, yaw):
    """пешня: двумя руками, остриём вперёд (выпад)"""
    R3 = RW.to_3x3()
    fwd, up = R3 @ Vector((0, -1, 0)), Vector((0, 0, 1))
    hr = H(RW, -0.10, -0.12, 1.00)
    d = (fwd + up * 0.10).normalized()
    M = IT.pose_item(ITEMS[it], hr, (0, 0, -1), d, (0, -1, 0), up)
    gl = local(it, 'grip_l')
    return M, hr, (M @ gl if gl is not None else None), dict(lean=8)


def pose_pistol2(it, RW, yaw):
    """пистолет одной правой, рука вытянута"""
    return pose_gun(it, RW, yaw)


def pose_lay_hand(it, RW, yaw):
    """мелочь в правой руке перед грудью"""
    return pose_hand1(it, RW, yaw, tilt=(30, 0, 0))


POSES.update({
    'tool_axe_2': (pose_tool_swing, 90), 'tool_axe_2p': (pose_tool_swing, 90), 'tool_axe_3': (pose_tool_swing, 90),
    'tool_pick_2': (pose_pick_swing, 90), 'tool_pick_2p': (pose_pick_swing, 90), 'tool_pick_3': (pose_pick_swing, 90),
    'tool_shovel_2': (pose_shovel, 0), 'tool_shovel_2p': (pose_shovel, 0), 'tool_rod_2': (pose_rod, 90),
    'tool_cutter_2p': (pose_cutter, 90),
    'wpn_steel_blade': (pose_pipe, 60), 'wpn_stun_baton': (pose_pipe, 60), 'wpn_ti_hammer': (pose_pick_swing, 90),
    'wpn_w_breaker': (pose_thrust, 90),
    'gun_steel_pistol': (pose_gun, 90), 'gun_pump_shotgun': (pose_rifle, 90), 'gun_smg_homemade': (pose_rifle, 90),
    'gun_army_rifle': (pose_rifle, 90), 'gun_discharger': (pose_rifle, 90), 'gun_assault_rifle': (pose_rifle, 90),
    'gun_ti_sniper': (pose_rifle, 90), 'gun_railgun': (pose_rifle, 90),
    'thr_noise_lure': (lambda it, RW, y: pose_hand1(it, RW, y, up=0.45, fwd=-0.10), 60),
    'thr_smoke': (lambda it, RW, y: pose_hand1(it, RW, y, up=0.45, fwd=-0.10), 60),
    'thr_emp': (lambda it, RW, y: pose_hand1(it, RW, y, up=0.45, fwd=-0.10), 60),
    'thr_thermite': (lambda it, RW, y: pose_hand1(it, RW, y, up=0.45, fwd=-0.10), 60),
    'bat_lithium': (pose_box2, 25), 'pack_dural': (pose_back, 25), 'pack_ti': (pose_back, 25),
})
LIE_P2 = {k: (0, -90, 0) for k in ('tool_axe_2', 'tool_axe_2p', 'tool_axe_3', 'tool_pick_2', 'tool_pick_2p',
                                   'tool_pick_3', 'tool_rod_2', 'tool_rod_2_folded', 'tool_cutter_2p',
                                   'wpn_steel_blade', 'wpn_stun_baton', 'wpn_ti_hammer', 'wpn_w_breaker')}
LIE_P2.update({k: (0, 90, 0) for k in ('tool_shovel_2', 'tool_shovel_2p', 'gun_steel_pistol', 'gun_pump_shotgun',
                                       'gun_smg_homemade', 'gun_army_rifle', 'gun_discharger', 'gun_assault_rifle',
                                       'gun_ti_sniper', 'gun_railgun')})


def pose_default(it, RW, yaw):
    return pose_hand1(it, RW, yaw, tilt=(30, 0, 0))


# как лежит на земле: поворот предмета (инструменты — плашмя, +X вверх)
LIE = {'tool_axe_rusty': (0, -90, 0), 'tool_axe_1': (0, -90, 0), 'tool_pick_1': (0, -90, 0),
       'tool_shovel_1': (0, 90, 0), 'wpn_pipe': (0, -90, 0), 'gun_zip_revolver': (0, 90, 0),
       'bp_scrap_1': (0, 0, 0), 'note': (0, 0, 0),
       'wpn_machete': (0, -90, 0), 'wpn_fireaxe': (0, -90, 0), 'gun_sawnoff': (0, 90, 0),
       'gun_hunting_rifle': (0, 90, 0), 'tool_rod_1': (0, -90, 0), 'tool_cutter_1': (0, -90, 0),
       'card_1': (0, 0, 0)}
LIE.update(LIE_P2)


def lay(it, at, yaw=0.0):
    r = ITEMS[it]
    rot = Euler([rad(v) for v in LIE.get(it, (0, 0, 0))]).to_matrix().to_4x4()
    r.matrix_world = Matrix.Rotation(rad(yaw), 4, 'Z') @ rot
    bpy.context.view_layer.update()
    lo, hi = IT.world_bbox(IT.descendants(r))
    cen = (lo + hi) / 2
    r.matrix_world = Matrix.Translation(Vector((at[0] - cen.x, at[1] - cen.y, -lo.z + 0.002))) @ r.matrix_world
    bpy.context.view_layer.update()
    return lo, hi


def reset(night=False):
    IT.kill_heroes()
    for r in ITEMS.values():
        r.matrix_world = PARK
    P.set_mode(night)
    lamp_d.energy = 450.0 if night else 0.0


def hold(it, at=(0, 0)):
    fn, yaw = POSES.get(it, (pose_default, 25))
    RW = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Rotation(rad(yaw), 4, 'Z')
    M, hr, hl, kw = fn(it, RW, yaw)
    ITEMS[it].matrix_world = M
    bpy.context.view_layer.update()
    print('HOLD', it, 'hand_r', tuple(round(v, 3) for v in hr), 'hand_l', hl and tuple(round(v, 3) for v in hl),
          'root', tuple(round(v, 3) for v in ITEMS[it].matrix_world.translation))
    IT.make_hero((at[0], at[1], 0), yaw, hand_r=hr, hand_l=hl, **kw)
    fwd = RW.to_3x3() @ Vector((0, -1, 0))
    lamp.location = Vector((at[0], at[1], 1.25)) + fwd * 0.25
    lamp.rotation_euler = (Vector((at[0], at[1], 0)) + fwd * 4.0 - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    for root, parts in IT.HERO['all']:
        for o in parts:
            o.pass_index = 2


items = WANT or list(ITEMS)
for it in items:
    d = os.path.join(OUT, it)
    os.makedirs(d, exist_ok=True)
    if 'close' in FRAMES:
        reset()
        lay(it, (0, 0), yaw=-20)
        lo, hi = IT.world_bbox(IT.descendants(ITEMS[it]))
        size = max((hi - lo).length, 0.08)
        cen = (lo + hi) / 2
        P.look_at(cen + Vector((-0.55, -1.0, 0.85)).normalized() * size * 2.1, cen, fov_deg=30)
        P.render(os.path.join(d, '01_close.png'))
    if 'hands38' in FRAMES or 'hands8' in FRAMES:
        reset()
        hold(it)
        if 'hands38' in FRAMES:
            P.frame(3.8, (0, 0, 0.9))
            P.render(os.path.join(d, '02_hands_3.8m.png'))
        if 'hands8' in FRAMES:
            P.frame(8.0, (0, 0, 0.6))
            P.render(os.path.join(d, '03_hands_8m.png'))
    if 'lying' in FRAMES:
        reset()
        IT.make_hero((0.7, 0.35, 0), 20)
        lay(it, (0, -0.2), yaw=-25)
        P.frame(3.8, (0.2, 0, 0.4))
        P.render(os.path.join(d, '04_lying_3.8m.png'))
    if 'night8' in FRAMES:
        reset(night=True)
        hold(it)
        P.frame(8.0, (0, 0, 0.6))
        P.render(os.path.join(d, '05_night_8m.png'))
    print('SHOTS', it, d)
