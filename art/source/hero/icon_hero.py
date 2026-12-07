# Значок героя: icon_render.py не знает арматуры, поэтому сначала замораживаем позу idle в простую сетку.
#   art/source/lib/brun.sh art/source/hero/icon_hero.py female male          → временные hero_<кто>.glb без скелета
#   art/source/lib/brun.sh art/source/lib/icon_render.py <временный .glb> roots=hero_<кто> kind=legacy
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_common import *
os.makedirs(f'{TMP}/icon', exist_ok=True)
for who in args():
    wipe(); bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'art', 'export', WHO[who] + '.glb')); sc = bpy.context.scene; sc.render.fps = 30
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = [o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature()]; iv = bpy.data.objects['icon_view'].matrix_world.copy()
    ad = arm.animation_data_create()
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    ad.action = next(a for a in bpy.data.actions if a.name.split('_hero')[0].split('.')[0] == 'idle')
    if ad.action_slot is None: ad.action_slot = ad.action.slots[0]
    sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get(); root = bpy.data.objects.new(WHO[who], None); made = []
    for o in body: m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); m.transform(o.matrix_world); made.append((o.name, m))
    for o in list(bpy.data.objects):
        if o != root: bpy.data.objects.remove(o, do_unlink=True)
    sc.collection.objects.link(root); e = bpy.data.objects.new('icon_view', None); sc.collection.objects.link(e); e.parent = root; e.matrix_local = iv
    for n, m in made: x = bpy.data.objects.new(n, m); sc.collection.objects.link(x); x.parent = root
    bpy.ops.export_scene.gltf(filepath=f'{TMP}/icon/{WHO[who]}.glb', export_format='GLB', export_animations=False); print('ICON', f'{TMP}/icon/{WHO[who]}.glb')
