// Общие мелочи для эффектов: мягкие пятна для частиц и декалей, облако пыли, детерминированный случайный ряд.
import { Color4, DynamicTexture, ParticleSystem, Vector3, type Scene } from '@babylonjs/core';

/**
 * Облако пыли при починке и обустройстве: крупные мягкие клубы медленно поднимаются и тают.
 * Рисуется в группе 1 — поверх всего, что за ним: к подмене модели старый силуэт закрыт целиком.
 * Коробка выпуска — относительно точки emitter (её ставит владелец); emitRate задаёт владелец, по умолчанию 0.
 */
export function dustCloud(name: string, scene: Scene, opts: {
  capacity: number; min: Vector3; max: Vector3; size: [number, number]; life: [number, number];
}) {
  const ps = new ParticleSystem(name, opts.capacity, scene);
  ps.particleTexture = softDot(name + 'Puff', scene, 64);
  ps.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  ps.color1 = new Color4(0.8, 0.73, 0.62, 1);
  ps.color2 = new Color4(0.7, 0.63, 0.53, 1);
  ps.colorDead = new Color4(0.74, 0.68, 0.6, 0);
  [ps.minSize, ps.maxSize] = opts.size;
  [ps.minLifeTime, ps.maxLifeTime] = opts.life;
  ps.minEmitPower = 0.3;
  ps.maxEmitPower = 0.9;
  ps.minAngularSpeed = -1;
  ps.maxAngularSpeed = 1;
  ps.createBoxEmitter(new Vector3(-1, 0.4, -1), new Vector3(1, 1.2, 1), opts.min, opts.max);
  ps.renderingGroupId = 1;
  ps.emitRate = 0;
  ps.emitter = Vector3.Zero();
  ps.start();
  return ps;
}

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

/** Чем рассыпается убранная точка: пыль и мелкие куски своего цвета */
export type BurstKind = 'wood' | 'stone' | 'metal' | 'leaves';
const CHIPS: Record<BurstKind, [Color4, Color4]> = {
  wood: [new Color4(0.66, 0.5, 0.33, 1), new Color4(0.5, 0.36, 0.22, 1)],
  stone: [new Color4(0.62, 0.6, 0.56, 1), new Color4(0.46, 0.45, 0.42, 1)],
  metal: [new Color4(0.5, 0.52, 0.53, 1), new Color4(0.55, 0.38, 0.25, 1)],
  leaves: [new Color4(0.52, 0.64, 0.28, 1), new Color4(0.4, 0.5, 0.22, 1)],
};
let burstDot: DynamicTexture | null = null;

/**
 * Разовый выброс, когда точка кончилась: клубы пыли у земли и куски, которые разлетаются и падают.
 * Системы сами исчезают, когда частицы догорят.
 */
export function burst(scene: Scene, at: Vector3, kind: BurstKind, spread: number, count = 22, withDust = true) {
  burstDot ??= softDot('burstDot', scene, 32);
  if (withDust) dustPuff(scene, at, spread);
  chipsOut(scene, at, kind, spread, count);
}

function dustPuff(scene: Scene, at: Vector3, spread: number) {
  const dust = new ParticleSystem('burstDust', 24, scene);
  dust.particleTexture = burstDot!;
  dust.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  dust.color1 = new Color4(0.8, 0.74, 0.63, 0.75);
  dust.color2 = new Color4(0.7, 0.64, 0.54, 0.6);
  dust.colorDead = new Color4(0.75, 0.7, 0.62, 0);
  [dust.minSize, dust.maxSize] = [0.5 * spread + 0.3, 1.1 * spread + 0.5];
  [dust.minLifeTime, dust.maxLifeTime] = [0.6, 1.1];
  [dust.minEmitPower, dust.maxEmitPower] = [0.4, 1.1];
  dust.createBoxEmitter(new Vector3(-1, 0.3, -1), new Vector3(1, 0.9, 1), new Vector3(-spread / 2, 0, -spread / 2), new Vector3(spread / 2, 0.3, spread / 2));
  dust.addSizeGradient(0, 0.5);
  dust.addSizeGradient(1, 1.4);
  dust.emitter = at.clone();
  dust.manualEmitCount = 14;
  dust.targetStopDuration = 0.2;
  dust.disposeOnStop = true;
  dust.start();
}

function chipsOut(scene: Scene, at: Vector3, kind: BurstKind, spread: number, count: number) {
  const chips = new ParticleSystem('burstChips', count, scene);
  chips.particleTexture = burstDot!;
  chips.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  [chips.color1, chips.color2] = CHIPS[kind];
  chips.colorDead = CHIPS[kind][1].clone();
  chips.colorDead.a = 0;
  [chips.minSize, chips.maxSize] = kind === 'leaves' ? [0.08, 0.16] : [0.05, 0.13];
  [chips.minLifeTime, chips.maxLifeTime] = [0.5, 0.9];
  [chips.minEmitPower, chips.maxEmitPower] = [1.4, 2.6];
  chips.gravity = new Vector3(0, kind === 'leaves' ? -3 : -9.8, 0);
  chips.createBoxEmitter(new Vector3(-1, 2, -1), new Vector3(1, 3.2, 1), new Vector3(-spread / 3, 0.1, -spread / 3), new Vector3(spread / 3, 0.5, spread / 3));
  chips.emitter = at.clone();
  chips.manualEmitCount = count;
  chips.targetStopDuration = 0.1;
  chips.disposeOnStop = true;
  chips.start();
}
