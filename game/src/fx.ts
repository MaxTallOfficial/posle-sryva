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

/** Ячейка листа завитков стружки: CURL_CELLS штук в ряд, по CURL_CELL px. */
export const CURL_CELL = 64;
export const CURL_CELLS = 3;

/**
 * Лист завитков стружки: три разные неровные спирали (тугая, раскрытая, длинная лента), белые — цвет задают частицы.
 * Частица берёт случайную ячейку (spriteRandomStartCell), поэтому стружка не выглядит одинаковыми буквами «С».
 */
export function curls(name: string, scene: Scene) {
  const c = CURL_CELL;
  const tex = new DynamicTexture(name, { width: c * CURL_CELLS, height: c }, scene, true);
  const g = tex.getContext() as CanvasRenderingContext2D;
  g.clearRect(0, 0, c * CURL_CELLS, c);
  g.strokeStyle = 'rgba(255,255,255,1)';
  g.lineCap = 'round';
  // витки, радиус от/до, толщина от/до (в долях ячейки), сплющенность, поворот
  const shapes = [
    { turns: 1.7, r0: 0.36, r1: 0.07, w0: 0.15, w1: 0.05, squash: 0.72, rot: 0.4 },
    { turns: 1.0, r0: 0.34, r1: 0.18, w0: 0.11, w1: 0.07, squash: 0.5, rot: -0.9 },
    { turns: 2.3, r0: 0.42, r1: 0.05, w0: 0.09, w1: 0.03, squash: 0.86, rot: 1.9 },
  ];
  shapes.forEach((s, i) => {
    const cx = c * (i + 0.5);
    const cy = c * 0.5;
    const steps = 56;
    let px = 0;
    let py = 0;
    for (let k = 0; k <= steps; k++) {
      const t = k / steps;
      const a = s.rot + t * s.turns * Math.PI * 2;
      // лента неровная: радиус чуть «гуляет», края рваные
      const r = c * (s.r0 + (s.r1 - s.r0) * t) * (1 + 0.09 * Math.sin(t * 17 + i * 2.1));
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r * s.squash;
      if (k > 0) {
        g.lineWidth = c * (s.w0 + (s.w1 - s.w0) * t);
        g.beginPath();
        g.moveTo(px, py);
        g.lineTo(x, y);
        g.stroke();
      }
      px = x;
      py = y;
    }
  });
  tex.hasAlpha = true;
  tex.update(false);
  return tex;
}
