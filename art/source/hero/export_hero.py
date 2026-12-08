# Герои, шаг 2: hero_<кто>.blend из build_hero.py → скелет, веса, телосложение, гнёзда, анимации → art/export/hero_<кто>.glb
# и рабочий файл hero_<кто>.blend с готовым ригом (коллекции Master, Game).
#   python3 art/source/hero/hero_anims.py female male      — если менялись позы (подгонка под анатомию, poses_*.json, frames_*.json)
#   art/source/lib/brun.sh art/source/hero/export_hero.py female male
#
# ===== Договор с игрой =====
# Файл на героя: hero_female.glb, hero_male.glb (грузим только выбранного). Корень hero → hero_rig (арматура) → сетки и кости.
# Сетки (одна кожа, один материал): body_head, hair, body_torso, body_arms, body_forearms, body_hands, cloth_top, cloth_bottom,
#   body_legs, body_feet. Голого тела под майкой и шортами нет: новая вещь прячет зоны из своего свойства hides
#   (например куртка: cloth_top,body_torso,body_arms,body_forearms).
# Ключи телосложения на всех сетках: build_slim, build_wide (0…1). Рост ±5 % — общим масштабом.
# Гнёзда (пустышки на костях), оси glTF:
#   hand_r, hand_l — центр кулака на оси рукояти; −Y — к большому пальцу, +Z — куда бьёт кулак; +X у правой — тыл кисти.
#     Рукоять лежит в ладони наискось (24°). Топор и кирка — без поворота, лопата — −90° вокруг X.
#   hand_r_gun — для стволов: hand_r, повёрнутое на 180° вокруг направления удара; ствол ставится без поворота.
#   back_tool — +Z в спину, +Y вверх к правому плечу; back_gun — +Z в спину, −X вверх к левому плечу (так у стволов повёрнут stow);
#   hip_r — −X вниз, +Z от тела (ствол вниз, рукоять назад); hip_l — +Z в тело, +Y вниз-назад (клинок вниз, рукоять вперёд);
#   chest_r — фонарь: +Z вперёд, +Y вверх; pack — +Z в спину, +Y вверх; head_top — макушка.
#   Предмет в покое: его пустышка stow совмещается с гнездом. Рюкзака пока нет, back_* стоят у самой спины;
#   у рюкзака будут свои back_tool и back_gun поверх него.
# Анимации — по имени клипа, 30 к/с, на месте. У корня hero свойство clips: JSON {клип: {dur, loop, hit, tool}},
#   hit — секунда удара или события, tool — что в руках (axe, shovel, gun, rifle, one — одной рукой).
import sys, os, time, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_common import *
import hero_parts as H, hero_rig as G, hero_anims as A, hero_mocap as MC
from hero_data import JOINTS, FINGERS
EXPORT = os.path.join(ROOT, 'art', 'export')


def mat4(R, t=(0, 0, 0)): m = Matrix(np.asarray(R, float).tolist()).to_4x4(); m.translation = Vector([float(x) for x in t]); return m


def cols(x=None, y=None, z=None):
    """матрица поворота по двум осям (столбцы)"""
    if x is None: x = np.cross(y, z)
    if y is None: y = np.cross(z, x)
    if z is None: z = np.cross(x, y)
    return np.stack([G.unit(np.asarray(v, float)) for v in (x, y, z)], 1)


def surf(P, I, o, d):
    """самая дальняя точка поверхности на луче из o вдоль d"""
    o, d = np.asarray(o, float), G.unit(np.asarray(d, float)); A0, B, C = (P[I[:, k]] for k in range(3)); e1, e2 = B - A0, C - A0; h = np.cross(d, e2); a = (e1 * h).sum(1); a = np.where(abs(a) < 1e-12, 1e-12, a)
    s = o - A0; u = (s * h).sum(1) / a; q = np.cross(s, e1); v = (q @ d) / a; t = (e2 * q).sum(1) / a; ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0); return o + d * t[ok].max()


def sockets(rig, P, I, body, gap):
    """[(имя, кость, матрица 4×4 в мастер-позе)]; body — грани без рук"""
    J = rig.J; out = []; B = P, I[body]
    for s, k, n in (('L', 1, 'hand_l'), ('R', -1, 'hand_r')): out.append((n, 'hand.' + s, mat4(rig.sock[s], J['grip'] * G.V(k, 1, 1))))
    back = surf(*B, (0, 0, 1.17), (0, 1, 0)); u = G.unit(G.V(-.57, 0, .82)); w = G.unit(G.V(.57, 0, .82)); off = G.V(0, .012 + gap, 0)      # запас, чтобы на бегу спина не входила в предмет
    out.append(('back_tool', 'chest', mat4(cols(y=(0, 1, 0), z=u), back + off))); out.append(('back_gun', 'chest', mat4(cols(x=-w, y=(0, 1, 0)), back + off + G.V(0, .03, 0))))
    r = surf(*B, (0, .03, .86), (-1, 0, 0)); l = surf(*B, (0, .0, .90), (1, 0, 0))
    out.append(('hip_r', 'thigh.R', mat4(cols(x=(0, 0, 1), y=(1, 0, 0)), r + G.V(-.05, 0, 0)))); out.append(('hip_l', 'hips', mat4(cols(y=(1, 0, 0), z=(0, .45, -.89)), l + G.V(.012, 0, 0))))
    out.append(('chest_r', 'chest', mat4(np.eye(3), surf(*B, (-.095, .03, 1.295), (0, -1, 0)) + G.V(0, -.006, 0))))
    out.append(('pack', 'chest', mat4(np.eye(3), back))); out.append(('head_top', 'head', mat4(np.eye(3), surf(*B, (0, 0, 1.55), (0, 0, 1))))); return out


def build_rig(rig, coll):
    ad = bpy.data.armatures.new('hero_rig'); ob = bpy.data.objects.new('hero_rig', ad); coll.objects.link(ob); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT')
    for n, p, a, b in rig.B:
        e = ad.edit_bones.new(n); e.head, e.tail = a.tolist(), b.tolist(); e.use_deform = n != 'root'
        if p: e.parent = ad.edit_bones[p]
        base = n.split('.')[0]
        e.align_roll(Vector((0, -1, 0)) if base not in ('foot', 'toe', 'root') and base[:-2] not in FINGERS[1:] else Vector((-1 if n[-1] == 'L' else 1, 0, 0)) if base[:-2] in FINGERS[1:] else Vector((0, 0, 1)) if base != 'root' else Vector((0, -1, 0)))
    bpy.ops.object.mode_set(mode='OBJECT'); ad.display_type = 'STICK'
    for pb in ob.pose.bones: pb.rotation_mode = 'QUATERNION'
    return ob


def action(arm, rig, nm, poses):
    """запись клипа: повороты всех костей, сдвиг — только таз"""
    ac = bpy.data.actions.new(nm); ad = arm.animation_data_create(); ad.action = ac
    rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}; inv = {n: m.inverted() for n, m in rest.items()}; rel = {}
    for i, n in enumerate(rig.names): p = rig.par[i]; rel[n] = (inv[rig.names[p]] @ rest[n] if p >= 0 else rest[n]).inverted()
    prev = {}; data = {n: [] for n in rig.names}; loc = []
    for q in poses:
        R, T = q; M = {n: mat4(R[i], T[i] - R[i] @ rig.h[i]) @ rest[n] for i, n in enumerate(rig.names)}
        for i, n in enumerate(rig.names):
            p = rig.par[i]; b = rel[n] @ (M[rig.names[p]].inverted() @ M[n] if p >= 0 else M[n]); qt = b.to_quaternion()
            if n in prev and prev[n].dot(qt) < 0: qt.negate()
            prev[n] = qt; data[n].append(tuple(qt))
            if n == 'hips': loc.append(tuple(b.translation))
            elif b.translation.length > 2e-4: raise RuntimeError(f'{nm} {n} сдвиг {b.translation.length}')
    pb = arm.pose.bones; pb['hips'].keyframe_insert('location', frame=0)
    for n in rig.names: pb[n].keyframe_insert('rotation_quaternion', frame=0)
    cb = ac.layers[0].strips[0].channelbag(ad.action_slot)
    for fc in cb.fcurves:
        n = fc.data_path.split('"')[1]; v = [d[fc.array_index] for d in (loc if fc.data_path.endswith('location') else data[n])]
        fc.keyframe_points.clear(); fc.keyframe_points.add(len(v)); fc.keyframe_points.foreach_set('co', np.stack([np.arange(len(v)), v], 1).astype(np.float32).ravel())
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        fc.update()
    slot = ad.action_slot; ad.action = None; tr = ad.nla_tracks.new(); tr.name = nm; st = tr.strips.new(nm, 0, ac); st.name = nm
    if getattr(st, 'action_slot', None) is None: st.action_slot = slot
    tr.mute = True; ac.use_fake_user = True


for who in args():
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, WHO[who] + '.blend')); sc = bpy.context.scene; sc.render.fps = A.FPS; J = JOINTS[who]
    coll = bpy.data.collections['Game']; src = bpy.data.objects.get(WHO[who] + '_whole') or bpy.data.objects[WHO[who]]
    for o in list(coll.objects):
        if o != src: bpy.data.objects.remove(o, do_unlink=True)
    for ac in list(bpy.data.actions): bpy.data.actions.remove(ac)
    for a in list(bpy.data.armatures): bpy.data.armatures.remove(a)
    src.name = WHO[who] + '_whole'; src.data.name = src.name; src.hide_render = True; src.hide_viewport = True
    me = src.data; P = verts_np(me).astype(float); I = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', I); I = I.reshape(-1, 3); L = np.empty(len(I), np.int32); me.attributes['part'].data.foreach_get('value', L)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2)
    # нормали — те же, с которыми запекалась карта (своя формула давала гранёные пятна)
    rig = G.Rig(J); W, names = G.weights(P, I, L, J); N = np.array([tuple(v.vector) for v in me.vertex_normals]); sh = G.build_shapes(P, I, W, names, L); print('RIG', who, 'костей', len(names), 'влияний', int((W > 0).sum(1).max()), round(time.time() - t0), 's')
    root = bpy.data.objects.new('hero', None); coll.objects.link(root); arm = build_rig(rig, coll); arm.parent = root; mat = me.materials[0]; objs = [root, arm]; total = 0
    for k, nm in enumerate(H.NAMES):
        f = np.where(L == k)[0]; u, inv = np.unique(I[f], return_inverse=True); m = bpy.data.meshes.new(nm); m.from_pydata(P[u].tolist(), [], inv.reshape(-1, 3).tolist()); m.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[f].ravel()); m.materials.append(mat)
        m.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); m.update(); m.normals_split_custom_set_from_vertices(N[u].tolist()); o = bpy.data.objects.new(nm, m); coll.objects.link(o); o.parent = arm; total += len(f)
        for b in np.where(W[u].any(0))[0]:
            g = o.vertex_groups.new(name=names[b])
            for i in np.where(W[u, b] > 0)[0]: g.add([int(i)], float(W[u[i], b]), 'REPLACE')
        md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm; o.shape_key_add(name='Basis', from_mix=False)
        for s, d in sh.items(): kb = o.shape_key_add(name=s, from_mix=False); kb.data.foreach_set('co', (P[u] + d[u]).astype(np.float32).ravel()); kb.value = 0
        objs.append(o)
    print('MESH', who, 'треугольников', total); bpy.context.view_layer.update()
    body = ~np.isin(L, [H.HANDS, H.FOREARMS, H.ARMS]); made = {}
    for nm, bone, M in sockets(rig, P, I, body, dict(female=.02, male=.035)[who]):
        e = bpy.data.objects.new(nm, None); coll.objects.link(e); e.empty_display_size = .06; e.empty_display_type = 'ARROWS'; e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone; bpy.context.view_layer.update(); e.matrix_world = M; made[nm] = e; objs.append(e)
    g = bpy.data.objects.new('hand_r_gun', None); coll.objects.link(g); g.empty_display_size = .05; g.parent = made['hand_r']; g.matrix_local = Matrix.Rotation(math.pi, 4, 'Y'); objs.append(g)
    iv = bpy.data.objects.new('icon_view', None); coll.objects.link(iv); iv.parent = root; d = Vector((-.55, -1, .28)).normalized(); iv.location = Vector((0, 0, .9)) + d * 3; iv.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); objs.append(iv)
    CL = MC.clips(rig, who); C = {nm: c for nm, (_, c) in CL.items()}; info = {}
    for nm, c in C.items(): action(arm, rig, nm, CL[nm][0]); info[nm] = {k: v for k, v in dict(dur=c['dur'], loop=c['loop'], hit=c['hit'], tool=c['tool']).items() if v is not None}
    root['clips'] = json.dumps(info); root['hero'] = who; print('ANIM', who, len(C), 'клипов', round(time.time() - t0), 's')
    for p in arm.pose.bones: p.matrix_basis = Matrix.Identity(4)
    sc.frame_start, sc.frame_end = 0, max(round(c['dur'] * A.FPS) for c in C.values()); sc.frame_set(0); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, WHO[who] + '.blend'), compress=True)
    for t in arm.animation_data.nla_tracks: t.mute = False
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.hide_viewport = False; o.select_set(True)
    path = os.path.join(EXPORT, WHO[who] + '.glb'); keys = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_materials='EXPORT', export_image_format='AUTO', export_texcoords=True, export_normals=True, export_tangents=False,
              export_extras=True, export_skins=True, export_influence_nb=4, export_all_influences=False, export_def_bones=False, export_rest_position_armature=True, export_morph=True, export_morph_normal=False, export_morph_animation=False,
              export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_range=False, export_optimize_animation_size=True, export_anim_slide_to_zero=True)
    miss = [k for k in kw if k not in keys]; print('EXPORT нет параметров', miss) if miss else None
    bpy.ops.export_scene.gltf(**{k: v for k, v in kw.items() if k in keys}); print('EXPORTED', path, os.path.getsize(path), round(time.time() - t0), 's')
