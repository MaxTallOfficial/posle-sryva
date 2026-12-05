// Общие мелочи для эффектов: мягкие пятна для частиц и декалей, детерминированный случайный ряд.
import { DynamicTexture, type Scene } from '@babylonjs/core';

/** Детерминированный случайный ряд: у каждого экземпляра свои «выгоревшие» точки лица. */
export function rng(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Мягкое круглое пятно: искры и пятно света на земле. */
export function softDot(name: string, scene: Scene, size: number) {
  const tex = new DynamicTexture(name, { width: size, height: size }, scene, true);
  const g = tex.getContext() as CanvasRenderingContext2D;
  const r = size / 2;
  const grad = g.createRadialGradient(r, r, 0, r, r, r);
  grad.addColorStop(0, 'rgba(255,255,255,1)');
  grad.addColorStop(0.35, 'rgba(255,255,255,0.55)');
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  tex.hasAlpha = true;
  tex.update(false);
  return tex;
}

/** Завиток стружки: дуга с утолщением, белая — цвет задают частицы. */
export function curl(name: string, scene: Scene, size = 64) {
  const tex = new DynamicTexture(name, { width: size, height: size }, scene, true);
  const g = tex.getContext() as CanvasRenderingContext2D;
  g.clearRect(0, 0, size, size);
  g.strokeStyle = 'rgba(255,255,255,1)';
  g.lineCap = 'round';
  g.lineWidth = size * 0.16;
  g.beginPath();
  g.arc(size * 0.5, size * 0.52, size * 0.3, Math.PI * 0.15, Math.PI * 1.55);
  g.stroke();
  tex.hasAlpha = true;
  tex.update(false);
  return tex;
}
