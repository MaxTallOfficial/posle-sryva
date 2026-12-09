// Перекрытие (ТЗ убежища 6.4, критерий 12; Стиль 2.4): дерево, постройка или кузов между камерой и героем
// становится полупрозрачным. Проверка — луч от героя к камере (камера ортографическая, луч один на кадр)
// против рамок вещей сетки. Вещь плавно гаснет до FADED и так же возвращается.

import { Material, Ray, Vector3, type AbstractMesh, type Camera, type Scene } from '@babylonjs/core';
import type { Placeable } from './place';

const FADED = 0.3; // видимость перекрывающей вещи
const SPEED = 6; // скорость гашения, доля в секунду
const PAD = 0.3; // запас вокруг рамки: герой не точка
const HEIGHTS = [0.25, 0.9, 1.6]; // по каким точкам героя проверять

interface Fade { item: Placeable; a: number; want: number; meshes: { m: AbstractMesh; v: number }[]; hidden: boolean }

export function createOcclusion(scene: Scene, camera: Camera, d: {
  items: () => readonly Placeable[];
  hero: () => Vector3 | null;
  /** убрать сетки из прохода контура, пока вещь прозрачна: сквозь неё видны линии героя */
  outlineHide: (meshes: AbstractMesh[], hidden: boolean) => void;
  /** выключено (стройка, перенос) */
  off: () => boolean;
}) {
  const fades = new Map<Placeable, Fade>();
  const boxes = new Map<Placeable, { list: { min: Vector3; max: Vector3 }[]; top: number; key: string }>();
  let frame = 0;
  // листва с вырезом по альфе (альфа-тест) прозрачность сетки не слушает: пока вещь гаснет, материал режет и смешивает.
  // Материал общий у всех деревьев вида — счётчик, кто его сейчас держит
  const cut = new Map<Material, number>();
  function hold(meshes: { m: AbstractMesh }[], on: boolean) {
    for (const { m } of meshes) {
      const mat = m.material;
      if (!mat) continue;
      const n = cut.get(mat) ?? 0;
      if (on && mat.transparencyMode === Material.MATERIAL_ALPHATEST && n === 0) {
        mat.transparencyMode = Material.MATERIAL_ALPHATESTANDBLEND;
        cut.set(mat, 1);
      } else if (n > 0) {
        const k = n + (on ? 1 : -1);
        if (k <= 0) {
          mat.transparencyMode = Material.MATERIAL_ALPHATEST;
          cut.delete(mat);
        } else cut.set(mat, k);
      }
    }
  }
  const ray = new Ray(Vector3.Zero(), Vector3.Up(), 100);

  /** рамки частей вещи (ствол, крона, ветки — отдельно): общая рамка дерева с кроной слишком грубая */
  function box(it: Placeable) {
    const p = it.node.position;
    const key = `${p.x.toFixed(2)},${p.z.toFixed(2)},${it.node.getChildMeshes().length}`;
    const c = boxes.get(it);
    if (c && c.key === key && frame % 60 !== 0) return c;
    const list: { min: Vector3; max: Vector3 }[] = [];
    let top = 0;
    for (const m of it.node.getChildMeshes(false)) {
      if (!m.isEnabled() || !m.isVisible || !m.getTotalVertices()) continue;
      if (m.visibility === 0 && !fades.get(it)?.meshes.some((x) => x.m === m)) continue;
      m.computeWorldMatrix(true);
      const b = m.getBoundingInfo().boundingBox;
      list.push({ min: b.minimumWorld.subtractFromFloats(PAD, 0, PAD), max: b.maximumWorld.add(new Vector3(PAD, 0, PAD)) });
      top = Math.max(top, b.maximumWorld.y);
    }
    const r = { list, top, key };
    boxes.set(it, r);
    return r;
  }

  /** герой стоит внутри рамки части, а сама часть дальше от камеры, чем он (ствол за спиной) — не заслоняет */
  function behind(r: { min: Vector3; max: Vector3 }, h: Vector3, back: Vector3) {
    const inside = h.x > r.min.x && h.x < r.max.x && h.z > r.min.z && h.z < r.max.z;
    if (!inside) return false;
    const cx = (r.min.x + r.max.x) / 2, cz = (r.min.z + r.max.z) / 2;
    return (cx - h.x) * back.x + (cz - h.z) * back.z <= 0;
  }

  scene.onBeforeRenderObservable.add(() => {
    const dt = Math.min(scene.getEngine().getDeltaTime() / 1000, 0.1);
    frame++;
    const h = d.off() ? null : d.hero();
    // какие вещи перекрывают героя — раз в 3 кадра, гаснут плавно каждый кадр
    if (frame % 3 === 0) {
      const hit = new Set<Placeable>();
      if (h) {
        // к камере: обратно её взгляду
        const back = camera.getForwardRay().direction.scale(-1);
        ray.direction.copyFrom(back);
        for (const it of d.items()) {
          if (!it.node.isEnabled()) continue;
          const b = box(it);
          // вещь ниже колена не заслоняет
          if (b.top < 0.6) continue;
          let hitIt = false;
          for (const y of HEIGHTS) {
            ray.origin.set(h.x, y, h.z);
            // луч к камере начинается у героя: часть, внутри которой он стоит, тоже считается — её край ближе к камере
            if (b.list.some((r) => ray.intersectsBoxMinMax(r.min, r.max) && !behind(r, h, back))) {
              hitIt = true;
              break;
            }
          }
          if (hitIt) hit.add(it);
        }
      }
      for (const it of hit) {
        let f = fades.get(it);
        if (!f) {
          f = { item: it, a: 1, want: FADED, hidden: false, meshes: it.node.getChildMeshes(false).filter((m) => m.visibility > 0).map((m) => ({ m, v: m.visibility })) };
          fades.set(it, f);
          hold(f.meshes, true);
        }
        f.want = FADED;
      }
      for (const f of fades.values()) if (!hit.has(f.item)) f.want = 1;
    }
    for (const f of fades.values()) {
      f.a += Math.sign(f.want - f.a) * Math.min(Math.abs(f.want - f.a), SPEED * dt);
      for (const { m, v } of f.meshes) if (!m.isDisposed()) m.visibility = v * f.a;
      const hide = f.a < 0.9;
      if (hide !== f.hidden) {
        f.hidden = hide;
        d.outlineHide(f.meshes.map((x) => x.m), hide);
      }
      if (f.a >= 1 && f.want >= 1) {
        hold(f.meshes, false);
        fades.delete(f.item);
      }
    }
  });
}
