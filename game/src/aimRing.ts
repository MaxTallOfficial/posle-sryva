// Кольцо направления (ТЗ «Бой и эффекты», 5.1): тонкое кольцо на земле вокруг героя диаметром ~1,2 м и стрелка на нём.
// Рисуется в мире, а не в HTML. Режимы: спокойно (почти прозрачное кольцо, только стрелка), прицел (сектор атаки),
// заряд (кольцо заполняется по кругу), удар (край со стороны удара на миг красный). В убежище кольца нет — только стрелка при ходьбе.
import { Color3, DynamicTexture, MeshBuilder, StandardMaterial, type Mesh, type Scene, type Vector3 } from '@babylonjs/core';

export const RING_DIAMETER = 1.2;
const SIZE = 256;
const HIT_FLASH = 0.35;
/** Высота над землёй: выше травы пола и ниже подошв, чтобы не мигало на стыке */
const LIFT = 0.025;

export type RingMode = 'calm' | 'aim' | 'charge';

export interface RingState {
  mode: RingMode
  /** кольцо видно: false — только стрелка (убежище) */
  ring: boolean
  /** стрелку видно (в убежище — пока герой идёт) */
  arrow: boolean
  /** прицел: ширина сектора, рад (ближний бой 90° = π/2, огнестрел — конус уже); иначе 0 */
  sector: number
  /** заряд/перезарядка: доля 0…1 */
  charge: number
}

export class AimRing {
  readonly mesh: Mesh
  private readonly tex: DynamicTexture
  private state: RingState = { mode: 'calm', ring: false, arrow: false, sector: 0, charge: 0 }
  private drawn = ''
  /** откуда пришёл последний удар, рад (в осях кольца); hit — сколько секунд ещё краснеть */
  private hitAt = 0
  private hit = 0

  constructor(scene: Scene) {
    this.tex = new DynamicTexture('aimRingTex', { width: SIZE, height: SIZE }, scene, true);
    this.tex.hasAlpha = true;
    const m = new StandardMaterial('aimRingMat', scene);
    m.disableLighting = true;
    m.emissiveTexture = this.tex;
    m.opacityTexture = this.tex;
    m.diffuseColor = Color3.Black();
    m.specularColor = Color3.Black();
    m.zOffset = -2;
    m.backFaceCulling = false;
    this.mesh = MeshBuilder.CreateGround('aimRing', { width: RING_DIAMETER, height: RING_DIAMETER }, scene);
    this.mesh.material = m;
    this.mesh.isPickable = false;
    this.mesh.receiveShadows = false;
    this.mesh.setEnabled(false);
    this.draw();
  }

  /** Менять только то, что изменилось: картинка перерисуется при смене. */
  set(patch: Partial<RingState>): void {
    Object.assign(this.state, patch);
  }

  /** Удар по герою: край кольца со стороны удара краснеет на миг. from — угол от стрелки, рад (0 — спереди). */
  flashHit(from: number): void {
    this.hitAt = from;
    this.hit = HIT_FLASH;
  }

  /** Каждый кадр: место героя, куда смотрит стрелка (рад, как rotation.y) и шаг времени. */
  update(at: Vector3, yaw: number, dt: number): void {
    this.hit = Math.max(0, this.hit - dt);
    const s = this.state;
    const visible = s.ring || s.arrow || this.hit > 0;
    this.mesh.setEnabled(visible);
    if (!visible) return;
    this.mesh.position.set(at.x, at.y + LIFT, at.z);
    this.mesh.rotation.y = yaw;
    this.draw();
  }

  dispose(): void {
    this.mesh.material?.dispose();
    this.tex.dispose();
    this.mesh.dispose();
  }

  private draw(): void {
    const s = this.state;
    const key = [s.mode, s.ring, s.arrow, s.sector.toFixed(2), s.charge.toFixed(2), this.hit > 0 ? this.hitAt.toFixed(2) : '-'].join('|');
    if (key === this.drawn) return;
    this.drawn = key;
    const g = this.tex.getContext() as CanvasRenderingContext2D;
    const c = SIZE / 2;
    const R = c - 10;
    g.clearRect(0, 0, SIZE, SIZE);
    // угол 0 — вперёд (+z героя): на текстуре земли это нижний край, поэтому «вперёд» рисуем вниз по холсту
    const ang = (a: number) => Math.PI / 2 - a;
    g.lineCap = 'round';
    if (s.ring) {
      g.strokeStyle = s.mode === 'calm' ? 'rgba(235,240,230,0.22)' : 'rgba(255,244,214,0.7)';
      g.lineWidth = 4;
      g.beginPath();
      g.arc(c, c, R, 0, Math.PI * 2);
      g.stroke();
      if (s.mode === 'aim' && s.sector > 0) {
        g.fillStyle = 'rgba(255,214,140,0.32)';
        g.beginPath();
        g.moveTo(c, c);
        g.arc(c, c, R, ang(s.sector / 2), ang(-s.sector / 2), false);
        g.closePath();
        g.fill();
      }
      if (s.mode === 'charge' && s.charge > 0) {
        g.strokeStyle = 'rgba(255,214,140,0.95)';
        g.lineWidth = 7;
        g.beginPath();
        g.arc(c, c, R, ang(0), ang(0) + Math.PI * 2 * Math.min(1, s.charge));
        g.stroke();
      }
    }
    if (this.hit > 0) {
      g.strokeStyle = 'rgba(232,68,52,0.95)';
      g.lineWidth = 9;
      g.beginPath();
      g.arc(c, c, R, ang(this.hitAt + 0.5), ang(this.hitAt - 0.5), false);
      g.stroke();
    }
    if (s.arrow) {
      g.fillStyle = 'rgba(255,244,214,0.92)';
      g.beginPath();
      const tip = c + R + 6, base = c + R - 20;
      g.moveTo(c, tip);
      g.lineTo(c - 15, base);
      g.lineTo(c + 15, base);
      g.closePath();
      g.fill();
    }
    this.tex.update(false);
  }
}
