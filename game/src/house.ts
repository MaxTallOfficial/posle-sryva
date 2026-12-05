// Дом хозяина (убежище): заколочен на старте → на шаге 5 под облаком пыли доски сняты, дом обжит.
// Договор с моделями — шапка art/source/house/export_house.py (art/export/house_0.glb, house_1.glb):
//   оси glTF, фасад и крыльцо смотрят в +Z; корень — на земле в центре площадки 9 × 7 м, без поворота.
//   Body, roof (отдельно — чтобы потом делать крышу прозрачной, когда герой за домом), Details (общий внешний контур,
//   без внутренних линий), door (петли; открыть — −100° вокруг локальной Y, наружу), cellar (люк погреба; открыть —
//   −110° вокруг локальной X от покоя), boards (только house_0: доски на окнах и подпорка двери), window_l / window_r
//   (материал HouseWindow: днём занавески, ночью тёплый свет; у house_0 свечения нет), mast_light (HouseMastLight:
//   янтарь Опекуна, горит всегда, «дышит» — цикл 3–4 с); сила свечения в .glb — 1. Под крышей в Body — потолок:
//   крышу можно делать прозрачной, но часть Details сидит на крыше (гвозди знака, растяжки мачты, берёзка в трубе) —
//   гасить их вместе с roof. Пустышки: use, bubble, smoke, radio_src (середина дна радио на полке справа от двери,
//   ассет radio — шаг 10), pile (центр «кучи у дома» 1,2 × 0,8 м до склада), panel, use_panel, use_cellar, fx_dust.
// Сценарий — design/Каталог станков и предметов.md, 2.1 «Дом»; ТЗ убежища, шаги 3 и 5.
import {
  Color3,
  Color4,
  ParticleSystem,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Scene,
} from '@babylonjs/core';
import { dustCloud, softDot } from './fx';
import { approach, Model, type Asset } from './parts';

const SETTLE = 2.4; // с — обустройство под облаком пыли (дом крупнее верстака — облако держится дольше)
const SWAP_AT = 1.1; // с — когда под пылью подменяется модель
const DOOR_OPEN = (-100 * Math.PI) / 180;
const CELLAR_OPEN = (-110 * Math.PI) / 180;
const BREATH = 3.5; // с — цикл «дыхания» лампы Опекуна (Стиль 5.2: 3–4 с)

export class House {
  /** Ставить и поворачивать дом — через него. Фасад смотрит в +z держателя. */
  readonly holder: TransformNode;
  level: 0 | 1 = 0;

  private readonly lv: [Model, Model];
  private readonly doorBase: (Quaternion | null)[];
  private readonly cellarBase: (Quaternion | null)[];
  private readonly windowMats: StandardMaterial[] = [];
  private readonly mastMats: StandardMaterial[] = [];
  private readonly dust: ParticleSystem;
  private readonly smoke: ParticleSystem;
  private settleT = -1;
  private door = 0;
  private doorTarget = 0;
  private cellar = 0;
  private cellarTarget = 0;
  private night = false;
  private windowsK = 0; // свет в окнах: 0 днём, 1 ночью (плавно, за ~1 с)
  private t = 0;

  constructor(scene: Scene, closed: Asset, lived: Asset) {
    this.holder = new TransformNode('houseHolder', scene);
    this.lv = [new Model(closed, this.holder), new Model(lived, this.holder)];
    this.doorBase = this.lv.map((l) => l.rest('door'));
    this.cellarBase = this.lv.map((l) => l.rest('cellar'));

    // материалы окон и лампы — после toonify (имена HouseWindow_toon, HouseMastLight_toon), у каждого .glb свои
    for (const l of this.lv) {
      for (const m of l.meshes) {
        const mat = m.material;
        if (!(mat instanceof StandardMaterial)) continue;
        if (mat.name.startsWith('HouseWindow') && mat.emissiveTexture && !this.windowMats.includes(mat)) {
          mat.metadata = { glow: Color3.Black() };
          this.windowMats.push(mat);
        }
        if (mat.name.startsWith('HouseMastLight') && !this.mastMats.includes(mat)) {
          // лампа горит всегда: цвет только из свечения, освещение на неё не влияет
          mat.diffuseColor = Color3.Black();
          mat.metadata = { glow: Color3.White() };
          this.mastMats.push(mat);
        }
      }
    }

    // облако обустройства: закрывает дом от цоколя до конька (5,4 м) и по всей ширине с крыльцом. Облако рисуется
    // поверх всего за ним, поэтому глубина коробки — только чтобы клубы выглядели объёмом, а не стеной.
    // Мачта у обоих состояний одна и та же — верх её может торчать.
    this.dust = dustCloud('houseDust', scene, {
      capacity: 1400, size: [2.8, 4.6], life: [0.9, 1.5],
      min: new Vector3(-5.0, -0.2, -2.5), max: new Vector3(5.0, 4.6, 4.2),
    });
    // клубы — внутри эллипсоида, а не коробки: у облака круглый край, а не прямоугольник со скруглёнными углами.
    // Эллипсоид заходит назад и вверх: к подмене закрыты и задний свес, и конёк (износ крыши у состояний разный)
    const C = new Vector3(0, 2.4, 0.2);
    const R = new Vector3(6.6, 3.5, 4.2);
    this.dust.startPositionFunction = (world, pos, _p, isLocal) => {
      let x: number, y: number, z: number;
      do {
        x = Math.random() * 2 - 1; y = Math.random() * 2 - 1; z = Math.random() * 2 - 1;
      } while (x * x + y * y + z * z > 1);
      x = C.x + x * R.x; y = Math.max(-0.2, C.y + y * R.y); z = C.z + z * R.z;
      if (isLocal) pos.set(x, y, z);
      else Vector3.TransformCoordinatesFromFloatsToRef(x, y, z, world, pos);
    };

    // дым из трубы у обжитого дома: редкие мягкие клубы, тянутся вверх и чуть по ветру
    this.smoke = new ParticleSystem('houseSmoke', 40, scene);
    this.smoke.particleTexture = softDot('houseSmokePuff', scene, 64);
    this.smoke.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    this.smoke.color1 = new Color4(0.86, 0.84, 0.8, 0.7);
    this.smoke.color2 = new Color4(0.76, 0.74, 0.72, 0.6);
    this.smoke.colorDead = new Color4(0.8, 0.79, 0.77, 0);
    this.smoke.minSize = 0.35;
    this.smoke.maxSize = 0.6;
    this.smoke.addSizeGradient(0, 0.5);
    this.smoke.addSizeGradient(1, 1.6);
    this.smoke.minLifeTime = 2.2;
    this.smoke.maxLifeTime = 3.2;
    this.smoke.minEmitPower = 0.35;
    this.smoke.maxEmitPower = 0.55;
    this.smoke.direction1 = new Vector3(-0.1, 1, -0.05);
    this.smoke.direction2 = new Vector3(0.1, 1, 0.05);
    this.smoke.gravity = new Vector3(0.12, 0.05, 0);
    this.smoke.minAngularSpeed = -0.4;
    this.smoke.maxAngularSpeed = 0.4;
    this.smoke.createPointEmitter(new Vector3(-0.05, 1, -0.05), new Vector3(0.05, 1, 0.05));
    this.smoke.emitRate = 0;
    this.smoke.emitter = Vector3.Zero();
    this.smoke.start();

    this.applyLevel();
    this.update(0);
  }

  /** Все сетки обоих состояний: для теней и контура. */
  get meshes(): AbstractMesh[] {
    return [...this.lv[0].meshes, ...this.lv[1].meshes];
  }

  /** Мировая точка пустышки текущего состояния (use, bubble, smoke, radio_src, pile, panel, use_panel, use_cellar). */
  point(name: string) {
    return this.lv[this.level].point(name);
  }

  /** Обустроить (шаг 5): пыль, под ней доски сняты и дом обжит. */
  settle() {
    if (this.level === 1 || this.settleT >= 0) return;
    this.settleT = 0;
    this.doorTarget = 0;
  }

  /** Вернуть заколоченный дом (для проверки). */
  abandon() {
    this.settleT = -1;
    this.level = 0;
    this.doorTarget = this.door = 0;
    this.cellarTarget = this.cellar = 0;
    this.applyLevel();
  }

  /** Идёт обустройство под облаком пыли: герой у крыльца на это время рисуется поверх облака. */
  get dusty() {
    return this.settleT >= 0;
  }

  get doorOpen() {
    return this.doorTarget > 0.5;
  }
  get cellarOpen() {
    return this.cellarTarget > 0.5;
  }

  /** Дверь открывается, когда герой подходит к крыльцу. У заколоченного дома она подпёрта доской — не открыть. */
  setDoor(open: boolean) {
    this.doorTarget = open && this.level === 1 && this.settleT < 0 ? 1 : 0;
  }

  /** Люк погреба (шаг 3: присесть у use_cellar, 1 с). Крышка встаёт к стене и остаётся. */
  setCellar(open: boolean) {
    this.cellarTarget = open ? 1 : 0;
  }

  setNight(night: boolean) {
    this.night = night;
  }

  update(dt: number) {
    this.t += dt;

    // ---- обустройство ----
    let dustOn = false;
    if (this.settleT >= 0) {
      this.settleT += dt;
      dustOn = this.settleT < SETTLE - 0.6;
      if (this.level === 0 && this.settleT >= SWAP_AT) {
        this.level = 1;
        this.applyLevel();
      }
      if (this.settleT >= SETTLE) this.settleT = -1;
    }
    // облако ставим от корня: коробка задана от центра площадки
    this.holder.computeWorldMatrix(true);
    (this.dust.emitter as Vector3).copyFrom(this.holder.getAbsolutePosition());
    const k = this.settleT < SWAP_AT ? 1 : Math.max(0.25, 1 - (this.settleT - SWAP_AT) / (SETTLE - SWAP_AT));
    this.dust.emitRate = dustOn ? 1500 * k : 0;

    // ---- дверь и люк ----
    this.door = approach(this.door, this.doorTarget, 6, dt);
    this.cellar = approach(this.cellar, this.cellarTarget, 4, dt);
    this.lv.forEach((l, i) => {
      const door = l.node.get('door');
      const db = this.doorBase[i];
      if (door && db) door.rotationQuaternion = db.multiply(Quaternion.RotationAxis(Vector3.Up(), DOOR_OPEN * this.door));
      const cellar = l.node.get('cellar');
      const cb = this.cellarBase[i];
      if (cellar && cb) cellar.rotationQuaternion = cb.multiply(Quaternion.RotationAxis(Vector3.Right(), CELLAR_OPEN * this.cellar));
    });

    // ---- свет ----
    // окна: днём видны занавески и цветок (свечения нет), ночью — тёплый свет
    this.windowsK = approach(this.windowsK, this.night ? 1 : 0, 3, dt);
    for (const m of this.windowMats) {
      if (m.emissiveTexture) m.emissiveTexture.level = this.windowsK;
      (m.metadata.glow as Color3).set(this.windowsK, this.windowsK, this.windowsK);
    }
    // лампа Опекуна «дышит»; днём ореол слабее
    const breath = 0.72 + 0.28 * (0.5 + 0.5 * Math.sin((this.t / BREATH) * Math.PI * 2));
    const halo = breath * (this.night ? 1 : 0.45);
    for (const m of this.mastMats) {
      if (m.emissiveTexture) m.emissiveTexture.level = breath;
      (m.metadata.glow as Color3).set(halo, halo, halo);
    }

    // ---- дым ----
    const sp = this.lv[1].point('smoke');
    if (sp) (this.smoke.emitter as Vector3).copyFrom(sp);
    this.smoke.emitRate = this.level === 1 && this.settleT < 0 ? 3 : 0;
  }

  private applyLevel() {
    this.lv[0].setEnabled(this.level === 0);
    this.lv[1].setEnabled(this.level === 1);
  }
}
