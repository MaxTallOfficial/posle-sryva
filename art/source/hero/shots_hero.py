# Кадры героя для ревью — по готовому .glb (запечённые карты + тун-шейдер), с настоящими предметами в гнёздах.
#   art/source/lib/brun.sh art/source/hero/shots_hero.py female [out=папка] [frames=close,face,hands,g8,g20,night,sil,stow,acts]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_common import *
sys.path.insert(0, os.path.join(LIB, '..'))
from lib import preview as P, items_s2 as IT, shelter as SH
a = args(); who = a[0]; OPT = dict(x.split('=', 1) for x in a[1:]); OUT = OPT.get('out', f'{TMP}/shots/{who}'); os.makedirs(OUT, exist_ok=True)
FR = OPT.get('frames', 'close,face,hands,g8,g20,night,sil,stow,acts').split(','); EXP = os.path.join(ROOT, 'art', 'export')
sc = P.setup_scene((1280, 960), 32); SH.make_shelter_ground(); sc.render.fps = 30
new, _ = IT.import_glb(os.path.join(EXP, WHO[who] + '.glb')); arm = next(o for o in new if o.type == 'ARMATURE'); body = [o for o in new if o.type == 'MESH' and o.find_armature()]
for o in [o for o in new if o.type == 'MESH' and o not in body]: bpy.data.objects.remove(o, do_unlink=True)      # форма костей импортёра
sock = {o.name: o for o in bpy.data.objects if o.type == 'EMPTY'}; hero = sock['hero']; acts = {}
print('SHOTS действия', [x.name for x in bpy.data.actions][:40]); arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
items = {}
for f, want in (('tools_t1.glb', ('tool_axe_1', 'tool_pick_1', 'wpn_pipe')), ('tools_hero.glb', ('tool_shovel_wood',)), ('items_p0.glb', ('gun_zip_revolver',)), ('items_p1a.glb', ('gun_hunting_rifle', 'wpn_machete')), ('items_p2c.glb', ('gun_steel_pistol',))):
    n2, r2 = IT.import_glb(os.path.join(EXP, f)); every = {o.name: o for o in n2}
    for w in want: items[w] = every[w]
    keep = {d for w in want for d in IT.descendants(every[w])}
    for o in n2:
        if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
mesh = lambda r: [o for o in IT.descendants(r) if o.type == 'MESH']
P.setup_outline([(body, 2, False)] + [(mesh(r), 2, False) for r in items.values()])


def show(name=None, at=None):
    for k, r in items.items():
        on = k == name
        for m in mesh(r): m.hide_render = not on
        if on:
            s = sock[at]; r.parent = s; r.matrix_parent_inverse = Matrix.Identity(4); M = Matrix.Identity(4)
            if at.startswith('hand'): M = Matrix.Rotation(math.radians(-90), 4, 'X') if 'shovel' in k else M
            else: st = next(o for o in r.children if o.name.endswith('.stow')); M = st.matrix_local.inverted()
            r.matrix_basis = M


def pose(clip, t):
    ac = next(x for x in bpy.data.actions if x.name == clip or x.name.startswith(clip + '_hero') or x.name.startswith(clip + '.')); ad = arm.animation_data; ad.action = ac
    if ad.action_slot is None and len(ac.slots): ad.action_slot = ac.slots[0]
    f = t * 30; sc.frame_set(int(f), subframe=f - int(f)); bpy.context.view_layer.update()


def cam(d, target, w): look(P.ST['cam'], Vector(target) + Vector(d).normalized() * 12, target, w)


def shot(name, res=(1280, 960)): p = f'{OUT}/{name}.png'; P.render(p, res); return p


ISO = (1, -1, math.sqrt(2)); P.set_mode(False); show(); pose('idle', 0)
if 'close' in FR:
    ps = []
    for i, d in enumerate([(-.6, -1, .35), (1, -.15, .3), (.5, 1, .4)]): cam(d, (0, 0, .9), 1.95); ps.append(shot(f'c{i}', (900, 1000)))
    P.montage(ps, 3, f'{OUT}/01_close.png')
if 'face' in FR:
    ps = []
    for i, d in enumerate([(-.15, -1, .08), (.8, -1, .25), (0.9, -.9, 1.1)]): cam(d, (0, 0, 1.56), .52); ps.append(shot(f'f{i}', (900, 900)))
    P.montage(ps, 3, f'{OUT}/02_face.png')
if 'hands' in FR:
    ps = []
    for clip, t, it, at in (('idle', 0, None, None), ('chop_side', 0, 'tool_axe_1', 'hand_r'), ('aim_pistol', 0, 'gun_zip_revolver', 'hand_r_gun'), ('dig', 0, 'tool_shovel_wood', 'hand_r'), ('aim_rifle', 0, 'gun_hunting_rifle', 'hand_r_gun')):
        show(it, at); pose(clip, t); g = sock['hand_r'].matrix_world.translation; l = sock['hand_l'].matrix_world.translation
        for d, c in (((-1, -.7, .5), g), ((.9, -1, .4), g), ((1, -.5, .5), l)): cam(d, c, .34); ps.append(shot(f'h{len(ps)}', (560, 500)))
    P.montage(ps, 6, f'{OUT}/03_hands.png'); show()
for tag, w in (('g8', 8), ('g20', 20)):
    if tag in FR: pose('idle', 0); cam(ISO, (0, 0, .6), w); shot(f'04_{tag}_day', (1920, 1080))
if 'night' in FR:
    ld = bpy.data.lights.new('Lantern', 'SPOT'); ld.spot_size = math.radians(62); ld.spot_blend = .45; ld.color = (1, .7, .4); lo = bpy.data.objects.new('Lantern', ld); sc.collection.objects.link(lo); lo.location = sock['chest_r'].matrix_world.translation; lo.rotation_euler = Vector((0, -1, -.45)).to_track_quat('-Z', 'Y').to_euler()
    P.add_night_light(ld, 450.0); P.set_mode(True)
    for w in (8, 20): cam(ISO, (0, 0, .6), w); shot(f'05_g{w}_night', (1920, 1080))
    P.set_mode(False)
if 'stow' in FR:
    ps = []; pose('idle', 0)
    for it, at, d in (('tool_axe_1', 'back_tool', (.5, 1, .5)), ('tool_shovel_wood', 'back_tool', (.5, 1, .5)), ('gun_hunting_rifle', 'back_gun', (.5, 1, .5)), ('gun_steel_pistol', 'hip_r', (-1, -.4, .3)), ('wpn_machete', 'hip_l', (1, -.4, .3))): show(it, at); cam(d, (0, 0, .95), 2.0); ps.append(shot(f's{len(ps)}', (640, 760)))
    show('tool_axe_1', 'back_tool'); pose('run', .3); cam((.9, .6, .5), (0, 0, .95), 2.0); ps.append(shot('s9', (640, 760))); P.montage(ps, 6, f'{OUT}/06_stow.png'); show()
if 'acts' in FR:
    ps = []; T = {'run': (None, (0, .15, .3, .45)), 'chop_side': ('tool_axe_1', (0, .38, .5, .56)), 'pick_strike': ('tool_pick_1', (0, .42, .54, .6)), 'dig': ('tool_shovel_wood', (.24, .42, .7, .94)), 'gather': (None, (.2, .45, .62, .86)),
                'melee': ('wpn_pipe', (0, .2, .33, .42)), 'aim_rifle': ('gun_hunting_rifle', (0,)), 'aim_pistol': ('gun_zip_revolver', (0,)), 'knockdown_loop': (None, (0, .6))}
    for c, (it, ts) in T.items():
        for t in ts: show(it, None if it is None else 'hand_r_gun' if it.startswith('gun') else 'hand_r'); pose(c, t); cam((-.9, -1, .75), (0, -.15, .85), 2.5); ps.append(shot(f'a{len(ps)}', (560, 560)))
    P.montage(ps, 7, f'{OUT}/07_acts.png'); show()
if 'sil' in FR:
    pose('run', .0); P.silhouette(True, keep=body); ps = []
    for i in range(8): hero.rotation_mode = 'XYZ'; hero.rotation_euler = (0, 0, math.radians(45 * i)); bpy.context.view_layer.update(); cam(ISO, (0, 0, .85), 3); ps.append(shot(f'q{i}', (300, 300)))
    hero.rotation_euler = (0, 0, 0); P.montage(ps, 8, f'{OUT}/08_silhouettes.png'); P.silhouette(False)
print('SHOTS готово', OUT)
