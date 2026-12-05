# Цвета и короткие помощники для узлов шейдера (Blender 5.x).
import bpy


def s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hx(h):
    """'#RRGGBB' → линейный RGBA, как ждут узлы Blender."""
    h = h.lstrip('#')
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (s2l(r), s2l(g), s2l(b), 1.0)


def S(node, key, out=False):
    socks = node.outputs if out else node.inputs
    if isinstance(key, int):
        return socks[key]
    for s in socks:
        if (s.identifier == key or s.name == key) and s.enabled:
            return s
    for s in socks:
        if s.identifier == key or s.name == key:
            return s
    raise KeyError(key)


def put(nt, sock, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, sock)
    else:
        sock.default_value = v


def fm(nt, op, a, b=None, clamp=False, c=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    if c is not None:
        put(nt, n.inputs[2], c)
    return n.outputs[0]


def mixc(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = blend
    put(nt, n.inputs[0], fac)
    put(nt, S(n, 'A_Color'), a)
    put(nt, S(n, 'B_Color'), b)
    return S(n, 'Result_Color', True)


def vm(nt, op, a, b=None):
    n = nt.nodes.new('ShaderNodeVectorMath')
    n.operation = op
    put(nt, n.inputs[0], a)
    if b is not None:
        put(nt, n.inputs[1], b)
    return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs['Vector']


def maprange(nt, v, a, b, c, d):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.clamp = True
    put(nt, S(n, 'Value'), v)
    S(n, 'From Min').default_value = a
    S(n, 'From Max').default_value = b
    S(n, 'To Min').default_value = c
    S(n, 'To Max').default_value = d
    return S(n, 'Result', True)


def noise(nt, vec, scale, detail=1.0, offset=(0, 0, 0), stretch=None):
    if stretch or any(offset):
        mp = nt.nodes.new('ShaderNodeMapping')
        put(nt, mp.inputs['Vector'], vec)
        mp.inputs['Location'].default_value = offset
        if stretch:
            mp.inputs['Scale'].default_value = stretch
        vec = mp.outputs[0]
    n = nt.nodes.new('ShaderNodeTexNoise')
    put(nt, n.inputs['Vector'], vec)
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    return n.outputs['Fac']


def sepxyz(nt, vec):
    n = nt.nodes.new('ShaderNodeSeparateXYZ')
    put(nt, n.inputs[0], vec)
    return n.outputs


def combxyz(nt, x, y, z=0.0):
    n = nt.nodes.new('ShaderNodeCombineXYZ')
    put(nt, n.inputs[0], x)
    put(nt, n.inputs[1], y)
    put(nt, n.inputs[2], z)
    return n.outputs[0]


def texco(nt, space=None):
    """Узел координат. space — объект, в координатах которого считать узор (обычно корень модели):
    тогда узор не зависит от того, где у детали точка поворота."""
    tc = nt.nodes.new('ShaderNodeTexCoord')
    if space is not None:
        tc.object = space
    return tc


def world_normal(nt):
    return nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal']


def band(nt, v, lo, hi, soft=0.004):
    """1 внутри [lo, hi], мягкие края."""
    a = maprange(nt, v, lo - soft, lo + soft, 0.0, 1.0)
    b = maprange(nt, v, hi - soft, hi + soft, 1.0, 0.0)
    return fm(nt, 'MULTIPLY', a, b)
