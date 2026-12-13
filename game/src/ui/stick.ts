// Стик телефона (решение пользователя 2026-12-09): палец в левой половине экрана ведёт героя.
// Стик стоит на месте, слева внизу (баг 2026-12-13): круг не переезжает к пальцу и не тянется за ним.
// Касание без движения — обычный тап (вещь, земля).
// Второй палец, пока стик не сдвинут, отдаёт оба касания камере — щипок работает и слева.

import type { IsoCamera } from '../camera';
import { device } from '../device';

const R = 52; // радиус хода ручки, CSS px
const DEAD = 10; // столько надо сдвинуть палец, чтобы касание стало стиком, px
/** касание не дальше этого от центра круга — стик, px */
export const STICK_ZONE = 100;

/** центр круга стика: он нарисован в HUD вылазки или убежища; null — не нарисован */
export function stickHome(): { x: number; y: number } | null {
  for (const q of ['.sh-stick', '.hh-stick']) {
    const r = document.querySelector(q)?.getBoundingClientRect();
    if (r?.width) return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  }
  return null;
}

export function createStick(layer: HTMLElement, cam: IsoCamera, opts: {
  /** можно ли сейчас вести героя (не стройка, не перенос) */
  allowed(): boolean;
  /** вектор по экрану: x вправо, y вверх, длина 0…1; null — отпустили */
  move(v: { x: number; y: number } | null): void;
  /** касание без движения — тап */
  tap(x: number, y: number, e: PointerEvent): void;
}) {
  const base = document.createElement('div');
  base.className = 'st-base';
  base.hidden = true;
  base.innerHTML = '<div class="st-knob"></div>';
  const knob = base.firstElementChild as HTMLElement;
  layer.append(base);

  // cx, cy — центр стика; x0, y0 — где палец коснулся; всё в координатах холста
  let id = -1, x0 = 0, y0 = 0, cx = 0, cy = 0, t0 = 0, live = false, sx = 0, sy = 0;
  const canvas = cam.canvasEl;

  function end() {
    id = -1;
    if (live) opts.move(null);
    live = false;
    base.hidden = true;
  }

  // перехватываем до камеры и переноса: true — касание наше
  const prev = cam.capture;
  cam.capture = (e) => {
    if (id >= 0 && e.pointerId !== id && !live) {
      // второй палец до начала хода — это щипок: отдаём оба касания камере
      cam.adoptPointer(id, sx, sy);
      end();
      return prev?.(e) ?? false;
    }
    if (id < 0 && device.touch && e.pointerType !== 'mouse' && opts.allowed()) {
      const r = canvas.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top;
      const home = stickHome() ?? { x: r.left + 76, y: r.bottom - 68 };
      if (Math.hypot(e.clientX - home.x, e.clientY - home.y) <= STICK_ZONE) {
        cx = home.x - r.left;
        cy = home.y - r.top;
        id = e.pointerId;
        x0 = sx = x;
        y0 = sy = y;
        t0 = performance.now();
        canvas.setPointerCapture?.(e.pointerId);
        return true;
      }
    }
    return prev?.(e) ?? false;
  };

  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerId !== id) return;
    const r = canvas.getBoundingClientRect();
    sx = e.clientX - r.left;
    sy = e.clientY - r.top;
    if (!live && Math.hypot(sx - x0, sy - y0) < DEAD) return;
    if (!live) {
      live = true;
      base.hidden = false;
      base.style.transform = `translate(${cx}px, ${cy}px)`;
    }
    // палец дальше хода — ручка упирается в край, круг стоит
    let dx = sx - cx, dy = sy - cy;
    const d = Math.hypot(dx, dy);
    if (d > R) {
      dx *= R / d;
      dy *= R / d;
    }
    knob.style.transform = `translate(${dx}px, ${dy}px)`;
    opts.move({ x: dx / R, y: -dy / R });
  });
  const up = (e: PointerEvent) => {
    if (e.pointerId !== id) return;
    const tap = !live && e.type === 'pointerup' && performance.now() - t0 < 600;
    end();
    if (tap) opts.tap(sx, sy, e);
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  addEventListener('blur', end);
  return { cancel: end };
}
