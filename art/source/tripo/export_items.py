"""Принятые вещи из Tripo (не станки и не постройки станков) -> art/export/<id>.glb.

art/source/lib/brun.sh art/source/tripo/export_items.py [id ...]     (без id — все из IDS)

Вход всегда art/concept/tripo/<id>/<id>.glb (ярлык LFS разворачивается сам), он не меняется — запуск повторяем.
Без правки файл копируется байт в байт. Правки по приёмке 2026-12-12 и по записям (FIX):
- tool_axe_1, tool_axe_rusty, tool_axe_stone, tool_shovel_1, wpn_pipe: цельная сетка разрезана на узлы поломки
  head / haft_a / haft_b из записи; срезы закрыты;
- tool_axe_stone: узел head — камень целиком (достроена середина под обмоткой);
- tool_shovel_1: Т-ручка и полотно сжаты поперёк с 0,35 до 0,25 м, черенок не тронут;
- gun_smg_homemade: магазин вдвое короче (габарит вбок 0,47 -> 0,35 м);
- gun_zip_revolver: узел drum переименован в cylinder, курок отделён узлом hammer;
- stump_birch, stump_pine: выше в 1,45 / 1,55 раза (0,45 м), точка hit на переднем крае среза;
- food_baked_potato, med_bandage: упрощены до 2000 треугольников."""
import bpy, bmesh, os, subprocess, sys
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tools8a_kit import load, take, cap, node, islands, split_z, decimate_to
from split_kit import set_body
from fix_kit import finish

ART = os.path.dirname(os.path.dirname(HERE))
IDS = ('att_rockdrill_1 bat_lead bobber bobber_2 branches_pile bunker_alarm bunker_blast_door bunker_bunk '
       'bunker_console bunker_door bunker_elevator bunker_lamp bunker_lockers bunker_wall cleaner construction_pile '
       'construction_tarp food_baked_potato gun_army_rifle gun_assault_rifle gun_discharger gun_pump_shotgun '
       'gun_railgun gun_smg_homemade gun_steel_pistol gun_ti_sniper gun_zip_revolver loot_stash loot_toolchest '
       'loot_wardrobe med_bandage part_drive_1 pickup_scrap pickup_stone pickup_wire relay_tower stone_pile '
       'stump_birch stump_pine thr_emp thr_emp_trap thr_noise_lure thr_smoke token_terminal tool_axe_1 tool_axe_2 '
       'tool_axe_3 tool_axe_rusty tool_axe_stone tool_cutter_1 tool_cutter_2p tool_lantern tool_pick_2 tool_pick_3 '
       'tool_rod_1 tool_rod_2 tool_shovel_1 tool_shovel_2 tool_shovel_2p worker_cook_1 wpn_fireaxe wpn_pipe '
       'wpn_steel_blade wpn_ti_hammer wpn_w_breaker '
       'crop_carrot_s1 crop_flax_s1 crop_potato_ripe crop_potato_s1 deco_rubbish_b geode pack_dural pickup_plank '
       'pickup_stick').split()


def bounds(faces):
    P = [v.co for f in faces for v in f.verts]
    return [min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)]


def pick(bm, test):
    """номера граней островов, чей габарит (lo, hi) проходит test"""
    bm.faces.index_update()
    return {f.index for F in islands(bm) if test(*bounds(F)) for f in F}


def part(bm, idx):
    return take(bm, lambda c, f: f.index in idx)


def finish_parts(root, body, parts):
    """parts: {имя: (bmesh, шарнир)} вместо сетки Body"""
    mats = list(body.data.materials)
    bpy.data.objects.remove(body)
    for name, (b, piv) in parts.items():
        cap(b, name=name)
        node(b, name, mats, root, piv)


def halve(bm, z):
    """(верх, низ) по плоскости z"""
    split_z(bm, z)
    top = take(bm, lambda c, f: c.z > z)
    return top, bm


def bridge(bm):
    """соединить две открытые петли; UV грани — из соседней грани у её первой вершины"""
    uvl = bm.loops.layers.uv.active
    old = set(bm.faces)
    new = bmesh.ops.bridge_loops(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1])['faces']
    for f in new:
        near = [l for l in f.loops[0].vert.link_loops if l.face in old]
        uv = near[0][uvl].uv.copy() if near else (0.5, 0.5)
        for l in f.loops:
            l[uvl].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    print('BRIDGE', len(new))


def axe_1(root, body, bm):
    head = part(bm, pick(bm, lambda lo, hi: lo[2] > -0.3))
    a, b = halve(bm, -0.10)
    finish_parts(root, body, {'head': (head, (0, 0, 0.17)), 'haft_a': (a, (0, 0, -0.10)), 'haft_b': (b, (0, 0, -0.10))})


def axe_rusty(root, body, bm):
    head = part(bm, pick(bm, lambda lo, hi: lo[1] < -0.1))
    a, b = halve(bm, 0.12)
    finish_parts(root, body, {'head': (head, (0, 0, 0.2)), 'haft_a': (a, (0, 0, 0.12)), 'haft_b': (b, (0, 0, 0.12))})


def axe_stone(root, body, bm):
    head = part(bm, pick(bm, lambda lo, hi: lo[1] < -0.1 or lo[1] > 0.045))  # камень: клин спереди и обушок сзади
    stick = part(bm, pick(bm, lambda lo, hi: lo[2] < -0.2))
    bridge(head)  # середина камня под обмоткой: без неё вылетали бы два отдельных куска
    finish_parts(root, body, {'head': (head, (0, 0.02, 0.33)), 'haft_a': (bm, (0, 0.02, 0.21)), 'haft_b': (stick, (0, 0.02, 0.2))})


def shovel_1(root, body, bm):
    shaft = pick(bm, lambda lo, hi: hi[0] < 0.06 and lo[0] > -0.06 and hi[2] - lo[2] > 0.8)
    bm.faces.ensure_lookup_table()
    keep = {v for i in shaft for v in bm.faces[i].verts}
    for v in bm.verts:
        if v not in keep:
            v.co.x *= 0.25 / 0.352
    head = part(bm, pick(bm, lambda lo, hi: lo[2] > 0.7))
    a, b = halve(bm, 0.40)
    finish_parts(root, body, {'head': (head, (0, 0, 0.77)), 'haft_a': (a, (0, 0, 0.40)), 'haft_b': (b, (0, 0, 0.40))})


def pipe(root, body, bm):
    a, b = halve(bm, 0.28)
    finish_parts(root, body, {'haft_a': (a, (0, 0, 0.28)), 'haft_b': (b, (0, 0, 0.28))})


def smg(root, body, bm):
    bm.free()
    mag = bpy.data.objects['mag']
    M = mag.matrix_world
    x0 = min((M @ v.co).x for v in mag.data.vertices)
    for v in mag.data.vertices:
        p = M @ v.co
        p.x = x0 + (p.x - x0) * 0.5
        v.co = M.inverted() @ p


def revolver(root, body, bm):
    bm.faces.index_update()
    hammer = part(bm, pick(bm, lambda lo, hi: lo[1] > -0.03 and hi[0] < 0.015 and lo[0] > -0.016 and lo[2] > 0.07))
    cap(hammer, name='hammer')
    node(hammer, 'hammer', list(body.data.materials), root, (0, 0.004, 0.085))
    set_body(body, bm)
    bpy.data.objects['drum'].name = 'cylinder'


def stump(k):
    def fix(root, body, bm):
        bm.free()
        S = Matrix.Diagonal((1, 1, k, 1))
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.data.transform(o.matrix_world.inverted() @ S @ o.matrix_world)
        top = max((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == 'MESH' for v in o.data.vertices)
        hit = bpy.data.objects['hit']
        hit.location.z = top - hit.parent.matrix_world.translation.z
        hit.location.y = min(p.y for o in bpy.data.objects if o.type == 'MESH' for p in (o.matrix_world @ v.co for v in o.data.vertices)
                             if p.z > top - 0.02)  # передний край среза
    return fix


def thin(root, body, bm):
    set_body(body, bm)
    decimate_to(2000)


FIX = {'tool_axe_1': axe_1, 'tool_axe_rusty': axe_rusty, 'tool_axe_stone': axe_stone, 'tool_shovel_1': shovel_1,
       'wpn_pipe': pipe, 'gun_smg_homemade': smg, 'gun_zip_revolver': revolver,
       'stump_birch': stump(1.45), 'stump_pine': stump(1.55), 'food_baked_potato': thin, 'med_bandage': thin}
MAIN = {'stump_birch': 'lo', 'stump_pine': 'lo'}  # у этих главная сетка называется не Body


def resolve(path):
    """ярлык LFS -> содержимое файла"""
    with open(path, 'rb') as f:
        data = f.read()
    if data.startswith(b'version https://git-lfs'):
        data = subprocess.run(['git', '-C', os.path.dirname(path), 'lfs', 'smudge'], input=data, capture_output=True, check=True).stdout
    return data


def export(ident):
    out = f'{ART}/export/{ident}.glb'
    data = resolve(f'{ART}/concept/tripo/{ident}/{ident}.glb')
    with open(out, 'wb') as f:
        f.write(data)
    if ident in FIX:
        if ident in MAIN:  # load() из split_kit ждёт сетку Body
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=out)
            root, body, bm = bpy.data.objects[ident], bpy.data.objects[MAIN[ident]], bmesh.new()
        else:
            root, body, bm = load(out, ident)
        bpy.context.view_layer.update()
        FIX[ident](root, body, bm)
        finish(out)
    print('EXPORTED', ident, os.path.getsize(out), 'fixed' if ident in FIX else 'copy')


for ident in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) or IDS:
    export(ident)
