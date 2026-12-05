// Камера «как в Зомби Ферме и Last Day on Earth»: ортографическая изометрия под фиксированным углом.
// Числа — общий файл art/source/lib/camera_iso.json (его же читают сборщики моделей), документ — design/Камера и сетка.md.
// Масштаб задаётся шириной кадра на земле в метрах: 8 м по умолчанию, щипком и колесом до 20, в стройке до 36.
import { ArcRotateCamera, Camera, Vector3, type Scene } from '@babylonjs/core';
import iso from '../../art/source/lib/camera_iso.json';

const DEG = Math.PI / 180;
export const ISO = iso;

export interface IsoCameraOptions {
  /** во что смотреть в начале */
  target: Vector3;
}

/**
 * Изометрическая камера: наклон и азимут постоянные, меняются только точка, куда смотрим, и ширина кадра.
 * Ввод (перетаскивание, щипок, колесо) разбирает сама; перенос объектов перехватывает его через `capture`.
 */
export class IsoCamera {
  readonly cam: ArcRotateCamera;
  /** ширина кадра на земле, м */
  width = iso.frame_width_m.default;
  private wantWidth = iso.frame_width_m.default;
  /** верхний предел масштаба: 20 м обычно, 36 м в режиме стройки */
  maxWidth = iso.frame_width_m.pinch_max;
  minWidth = iso.frame_width_m.close_min;
  /** за кем следуем; null — камера свободна (игрок её двигал) */
  follow: (() => Vector3) | null = null;
  /** кто-то другой (перенос объекта) забрал жест: камеру не двигать */
  capture: ((e: PointerEvent) => boolean) | null = null;

  private pointers = new Map<number, { x: number; y: number }>();
  private pinchDist = 0;
  private dragged = 0;

  constructor(private scene: Scene, private canvas: HTMLCanvasElement, opt: IsoCameraOptions) {
    // ArcRotateCamera: alpha — откуда смотрим в плоскости земли, beta — от вертикали.
    // Азимут 45° = камера на юго-востоке. В сцене восток = −x, юг = +z (fromBlender), поэтому alpha = 90° + 45°.
    const alpha = (90 + iso.azimuth_deg) * DEG;
    const beta = (90 - iso.elevation_deg) * DEG;
    // радиус 20 м: только для отсечения и глубины контура (в орто от него размер не зависит)
    this.cam = new ArcRotateCamera('cam', alpha, beta, 20, opt.target.clone(), scene);
    this.cam.mode = Camera.ORTHOGRAPHIC_CAMERA;
    this.cam.minZ = 0.5;
    this.cam.maxZ = 120;
    this.cam.inputs.clear(); // ввод — свой, ниже
    this.applyOrtho();

    canvas.addEventListener('pointerdown', this.onDown);
    window.addEventListener('pointermove', this.onMove);
    window.addEventListener('pointerup', this.onUp);
    window.addEventListener('pointercancel', this.onUp);
    canvas.addEventListener('wheel', this.onWheel, { passive: false });
    scene.onBeforeRenderObservable.add(() => this.update());
  }

  /** Плавно сменить масштаб (ширину кадра, м) */
  zoomTo(w: number, instant = false) {
    this.wantWidth = Math.min(this.maxWidth, Math.max(this.minWidth, w));
    if (instant) this.width = this.wantWidth;
  }

  /** Режим стройки: предел 36 м; при выходе — назад к 20 м, если отъехали дальше */
  setBuildMode(on: boolean) {
    this.maxWidth = on ? iso.frame_width_m.build_max : iso.frame_width_m.pinch_max;
    this.zoomTo(this.wantWidth);
  }

  /** Вернуться к герою в масштабе по умолчанию (пробел, двойной тап) */
  home() {
    this.zoomTo(iso.frame_width_m.default);
    if (this.followSrc) this.follow = this.followSrc;
  }
  private followSrc: (() => Vector3) | null = null;
  setFollow(fn: (() => Vector3) | null) {
    this.followSrc = this.follow = fn;
  }

  /** Метров на один CSS-пиксель по горизонтали экрана */
  metersPerPx() {
    return this.width / this.canvas.clientWidth;
  }

  /** Луч из точки экрана (CSS-пиксели относительно холста) до земли y = 0 */
  groundAt(x: number, y: number, h = 0): Vector3 | null {
    const ray = this.scene.createPickingRay(x, y, null, this.cam);
    if (Math.abs(ray.direction.y) < 1e-4) return null;
    const t = (h - ray.origin.y) / ray.direction.y;
    return ray.origin.add(ray.direction.scale(t));
  }

  private applyOrtho() {
    const w = this.canvas.clientWidth || 1;
    const h = this.canvas.clientHeight || 1;
    const hw = this.width / 2;
    const hh = (hw * h) / w;
    this.cam.orthoLeft = -hw;
    this.cam.orthoRight = hw;
    this.cam.orthoTop = hh;
    this.cam.orthoBottom = -hh;
  }

  private update() {
    const dt = Math.min(this.scene.getEngine().getDeltaTime() / 1000, 0.1);
    // масштаб — плавно, за ~0,15 с
    this.width += (this.wantWidth - this.width) * (1 - Math.exp(-dt * 14));
    this.applyOrtho();
    if (this.follow) {
      const p = this.follow();
      const k = 1 - Math.exp(-dt * 6);
      const t = this.cam.target;
      this.cam.target = new Vector3(t.x + (p.x - t.x) * k, t.y + (p.y - t.y) * k, t.z + (p.z - t.z) * k);
    }
  }

  // ---------- ввод ----------
  private onDown = (e: PointerEvent) => {
    if (this.capture?.(e)) return;
    this.pointers.set(e.pointerId, { x: e.offsetX, y: e.offsetY });
    this.dragged = 0;
    if (this.pointers.size === 2) this.pinchDist = this.pinchSpan();
  };

  private onMove = (e: PointerEvent) => {
    const p = this.pointers.get(e.pointerId);
    if (!p) return;
    const r = this.canvas.getBoundingClientRect();
    const x = e.clientX - r.left;
    const y = e.clientY - r.top;
    if (this.pointers.size === 1) {
      this.pan(x - p.x, y - p.y);
    } else if (this.pointers.size === 2) {
      p.x = x;
      p.y = y;
      const d = this.pinchSpan();
      if (this.pinchDist > 0 && d > 0) this.zoomTo((this.wantWidth * this.pinchDist) / d, true);
      this.pinchDist = d;
      return;
    }
    p.x = x;
    p.y = y;
  };

  private onUp = (e: PointerEvent) => {
    this.pointers.delete(e.pointerId);
    this.pinchDist = this.pointers.size === 2 ? this.pinchSpan() : 0;
  };

  private onWheel = (e: WheelEvent) => {
    e.preventDefault();
    this.zoomTo(this.wantWidth * Math.exp(e.deltaY * 0.0015));
  };

  /** Перенос объекта забрал этот палец: камера его больше не двигает */
  releasePointer(id: number) {
    this.pointers.delete(id);
    this.pinchDist = 0;
  }

  private pinchSpan() {
    const [a, b] = [...this.pointers.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  /** Сдвиг по экрану в пикселях → сдвиг точки взгляда по земле (земля «прилипает» к пальцу) */
  private pan(dx: number, dy: number) {
    this.dragged += Math.abs(dx) + Math.abs(dy);
    if (this.dragged < 6) return; // дрожь пальца — не перетаскивание
    this.follow = null;
    const m = this.metersPerPx();
    // правый вектор экрана и «вверх экрана» по земле: вертикаль экрана сжата на sin(наклона)
    const a = this.cam.alpha;
    const right = new Vector3(-Math.sin(a), 0, Math.cos(a));
    const fwd = new Vector3(-Math.cos(a), 0, -Math.sin(a));
    const s = 1 / Math.sin(iso.elevation_deg * DEG);
    const t = this.cam.target;
    this.cam.target = t.subtract(right.scale(dx * m)).add(fwd.scale(dy * m * s));
  }
}
