// Ось и знак петли для узла загруженной модели.
import { Matrix, Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector';
import type { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import { hingeAxis, hingeSign } from './motion';

/** root — вся модель: дверь открывается от неё наружу, крышка — вверх. Считать в покое. */
export function hinge(node: TransformNode, root: TransformNode): { axis: Vector3; sign: number } {
  node.computeWorldMatrix(true);
  const inv = Matrix.Invert(node.getWorldMatrix());
  // габарит — в осях самого узла: мировой у повёрнутого ящика переводить обратно нельзя, получается мусор
  const min = new Vector3(Infinity, Infinity, Infinity);
  const max = min.scale(-1);
  for (const m of [node, ...node.getChildMeshes()] as TransformNode[]) {
    if (!(m instanceof AbstractMesh) || !m.getTotalVertices()) continue;
    m.computeWorldMatrix(true);
    const to = m.getWorldMatrix().multiply(inv);
    for (const v of m.getBoundingInfo().boundingBox.vectors) {
      const p = Vector3.TransformCoordinates(v, to);
      min.minimizeInPlace(p);
      max.maximizeInPlace(p);
    }
  }
  const e = max.subtract(min).scale(0.5);
  const c = max.add(min).scale(0.5);
  const h = hingeAxis([e.x, e.y, e.z]);
  let want: Vector3;
  if (h.lid) want = Vector3.TransformNormal(Vector3.Up(), inv);
  else {
    const b = root.getHierarchyBoundingVectors(true);
    const fromCenter = Vector3.TransformCoordinates(c, node.getWorldMatrix()).subtract(b.min.add(b.max).scale(0.5));
    const n = Vector3.TransformNormal(new Vector3(...h.normal), node.getWorldMatrix());
    want = new Vector3(...h.normal).scale(Vector3.Dot(fromCenter, n) < 0 ? -1 : 1);
  }
  return { axis: new Vector3(...h.axis), sign: hingeSign(h.axis, [c.x, c.y, c.z], [want.x, want.y, want.z]) };
}

export const rotated = (rest: Quaternion, axis: Vector3, angle: number): Quaternion => rest.multiply(Quaternion.RotationAxis(axis, angle));
