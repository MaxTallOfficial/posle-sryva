// Руки к вещи (IK поверх клипа): кисть идёт к точке касания, таз опускается к низкой вещи, ступни стоят на месте.
// Клип даёт движение целиком, а эта поправка — высоту и место: ящик на земле, стол на уровне пояса, полка выше головы.
// Решатель — двухзвенный (плечо → локоть → кисть, бедро → колено → стопа) в пространстве родителя звена:
// так зеркало корня glTF (scaling z = −1) не мешает кватернионам.
import { Matrix, Quaternion, Ray, Vector3, type AbstractMesh, type TransformNode } from '@babylonjs/core';

const tmpM = new Matrix();

function worldOf(n: TransformNode) {
  return n.getAbsolutePosition().clone();
}

/** повернуть узел так, чтобы его точка from (мир) смотрела в to (мир); w — доля поворота */
export function aimNode(node: TransformNode, from: Vector3, to: Vector3, w: number) {
  const parent = node.parent as TransformNode | null;
  if (!parent || w <= 0) return;
  parent.getWorldMatrix().invertToRef(tmpM);
  const o = Vector3.TransformCoordinates(worldOf(node), tmpM);
  const a = Vector3.TransformCoordinates(from, tmpM).subtractInPlace(o);
  const b = Vector3.TransformCoordinates(to, tmpM).subtractInPlace(o);
  if (a.lengthSquared() < 1e-8 || b.lengthSquared() < 1e-8) return;
  a.normalize();
  b.normalize();
  const q = new Quaternion();
  Quaternion.FromUnitVectorsToRef(a, b, q);
  const cur = node.rotationQuaternion ?? Quaternion.FromEulerVector(node.rotation);
  const next = q.multiply(cur);
  node.rotationQuaternion = w >= 1 ? next : Quaternion.Slerp(cur, next, w);
}

function refresh(...nodes: TransformNode[]) {
  for (const n of nodes) n.computeWorldMatrix(true);
}

/** двухзвенная цепь: upper → lower → (twist) → end; конец тянется к target, сгиб — в сторону текущего (или pole) */
export function twoBone(upper: TransformNode, lower: TransformNode, end: TransformNode, target: Vector3, w: number, chain: TransformNode[], pole?: Vector3) {
  if (w <= 0) return;
  refresh(...chain);
  const S = worldOf(upper), E = worldOf(lower), W = worldOf(end);
  const a = Vector3.Distance(S, E), b = Vector3.Distance(E, W);
  const toT = target.subtract(S);
  const dRaw = toT.length();
  if (dRaw < 1e-4) return;
  const d = Math.min(Math.max(dRaw, Math.abs(a - b) + 1e-3), a + b - 1e-3);
  const dir = toT.scale(1 / dRaw);
  let bend = E.subtract(S);
  bend.subtractInPlace(dir.scale(Vector3.Dot(bend, dir)));
  if (pole) bend.addInPlace(pole.subtract(dir.scale(Vector3.Dot(pole, dir))).scale(0.5));
  if (bend.lengthSquared() < 1e-8) bend = Vector3.Cross(dir, Vector3.Up());
  bend.normalize();
  const cosA = Math.min(1, Math.max(-1, (a * a + d * d - b * b) / (2 * a * d)));
  const E2 = S.add(dir.scale(a * cosA)).addInPlace(bend.scale(a * Math.sqrt(1 - cosA * cosA)));
  aimNode(upper, E, E2, w);
  refresh(...chain);
  const T2 = S.add(dir.scale(d));
  aimNode(lower, worldOf(end), T2, w);
  refresh(...chain);
}

/**
 * Точка касания вещи: ближайшая к героине точка её тела по земле, по высоте — верх вещи
 * (не выше 1,45 м: выше героиня не тянется, и не ниже 0,12 — земля).
 */
export function touchPoint(root: TransformNode, from: Vector3): Vector3 | null {
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity, top = 0;
  const meshes = root.getChildMeshes(false).filter((m: AbstractMesh) => m.isEnabled() && m.isVisible && m.visibility > 0 && m.getTotalVertices() > 0);
  for (const m of meshes) {
    m.computeWorldMatrix(true);
    const bb = m.getBoundingInfo().boundingBox;
    if (bb.minimumWorld.y > 1.6) continue;
    x0 = Math.min(x0, bb.minimumWorld.x); z0 = Math.min(z0, bb.minimumWorld.z);
    x1 = Math.max(x1, bb.maximumWorld.x); z1 = Math.max(z1, bb.maximumWorld.z);
    // верх рабочей части — по деталям ниже 1,6 м: стойки навеса и столбы до крыши в счёт не идут
    if (bb.maximumWorld.y <= 1.6) top = Math.max(top, bb.maximumWorld.y);
  }
  if (!Number.isFinite(x0)) return null;
  if (top === 0) top = 1.1;
  // ближний край тела и внутрь к середине, пока луч сверху не встретит поверхность (стол под полкой, крышка ящика, верх кучи)
  const ex = Math.min(x1, Math.max(x0, from.x)), ez = Math.min(z1, Math.max(z0, from.z));
  const cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
  const toC = Math.hypot(cx - ex, cz - ez);
  const set = new Set(meshes);
  const scene = root.getScene();
  let x = ex, z = ez, y = top;
  for (let inset = 0.08; inset <= Math.max(0.08, toC); inset += 0.1) {
    const k = toC > 1e-3 ? Math.min(inset, toC) / toC : 0;
    const px = ex + (cx - ex) * k, pz = ez + (cz - ez) * k;
    const hit = scene.pickWithRay(new Ray(new Vector3(px, 1.55, pz), Vector3.Down(), 1.55), (m) => set.has(m));
    if (hit?.hit && hit.pickedPoint) {
      [x, z, y] = [px, pz, hit.pickedPoint.y];
      break;
    }
  }
  return new Vector3(x, Math.min(1.45, Math.max(0.12, y)), z);
}
