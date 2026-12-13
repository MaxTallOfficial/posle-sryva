// Движение частей моделей: что двигает какой узел. Без Babylon — чтобы тест сверял таблицу с .glb.
// Оси и ходы в записях вещей почти не заданы (ревизия 2026-12-13, anim.md): пока ось берётся по форме узла.

type Axis = 'x' | 'y' | 'z';
/** axis без значения — ось берётся по форме узла */
export type Motion =
  | { kind: 'spin'; speed: number; axis?: Axis }
  | { kind: 'rock'; deg: number; hz: number; axis?: Axis; mid?: number }
  | { kind: 'hop'; m: number; hz: number; axis?: Axis }
  | { kind: 'shake'; m: number; axis?: Axis }
  | { kind: 'squash'; k: number; hz: number; axis?: Axis; mid?: number }
  | { kind: 'slide'; m: number; hz: number; axis?: Axis; mid?: number }
  /** дверь или крышка: открыта на deg, пока работает постройка или пока герой рядом. С осью из записи знак угла — в самом deg. */
  | { kind: 'hinge'; deg: number; when: 'near' | 'work'; axis?: Axis };

/** Движущаяся часть из записи вещи (content/core/motion.json, собирает tools/motion.mjs) */
export interface PartRecord { type: string; axis?: string; range?: number[]; with?: string[] }

/** Движение узла по записи: ось и ход — из записи, скорость, частота и повод — из таблицы ниже. null — не двигать. */
export function fromRecord(node: string, r: PartRecord): Motion | null {
  const base = MOTION[node];
  const axis = r.axis as Axis | undefined;
  const [a, b] = r.range ?? [0, 0];
  const mid = (a + b) / 2, half = (b - a) / 2;
  const hz = base && 'hz' in base ? base.hz : 0.5;
  switch (r.type) {
    case 'spin': return { kind: 'spin', speed: base?.kind === 'spin' ? base.speed : 8, axis };
    case 'slide':
      if (base?.kind === 'shake') return { kind: 'shake', m: Math.abs(b - a), axis };
      // прыжок — только когда ход весь вверх от покоя
      if (a === 0 && (base?.kind === 'hop' || node === 'pot_lid')) return { kind: 'hop', m: Math.abs(b - a), hz: base?.kind === 'hop' ? base.hz : 3, axis };
      return { kind: 'slide', m: half, mid, hz, axis };
    case 'stretch': return { kind: 'squash', k: half, mid: mid - 1, hz, axis };
    case 'hinge':
      // ход в обе стороны — качание, в одну — дверца
      if (a < 0 && b > 0) return { kind: 'rock', deg: half, mid, hz, axis };
      return { kind: 'hinge', deg: a === 0 ? b : a, axis, when: base?.kind === 'hinge' ? base.when : /door|gate|hatch|lid/.test(node) ? 'near' : 'work' };
    // бегущий ремень: сдвигать нечего (текстура общая на всю модель) — дрожит на ходу
    case 'scroll': return { kind: 'shake', m: 0.006 };
    default: return null;
  }
}

/** Двигать ли части постройки. Без очереди (slots 0) «работы» нет: оживает при герое, стенд — ещё и на стройке. */
export function partsMove(o: { id: string; slots: number; queued: number; near: boolean; building: boolean }): boolean {
  if (o.slots > 0) return o.queued > 0;
  return o.near || (o.id === 'assembly_rig' && o.building);
}

/** Загрузка печи по кругу, с: доли хода 0…1 — стрела вверх, стрела в сторону, бадья наверх, опрокинулась, слив котла. */
export const CHARGE_SEC = 24;
export function chargeCycle(t: number): { lift: number; swing: number; skip: number; tip: number; tap: number } {
  const s = ((t % CHARGE_SEC) + CHARGE_SEC) % CHARGE_SEC;
  // 0 до from, плавно к 1 за up секунд, держится до back и за down обратно
  const move = (from: number, up: number, back: number, down: number) => {
    const k = Math.min((s - from) / up, (back + down - s) / down);
    const x = Math.max(0, Math.min(1, k));
    return x * x * (3 - 2 * x);
  };
  return { lift: move(0, 1.5, 13.5, 1.5), swing: move(1.5, 1.5, 12, 1.5), skip: move(3, 4, 9, 3), tip: move(7, 1, 8, 1), tap: move(17, 1.5, 21, 1.5) };
}

/** Движение рабочих частей (имена узлов — из описаний моделей) */
export const MOTION: Record<string, Motion> = {
  saw_disc: { kind: 'spin', speed: 14 },
  disc: { kind: 'spin', speed: 14 },
  drill_spindle: { kind: 'spin', speed: 16 },
  cloth_roller: { kind: 'spin', speed: 1.2 },
  crucible: { kind: 'rock', deg: 4, hz: 0.8 },
  batan: { kind: 'rock', deg: 10, hz: 1.4 },
  drill_lever: { kind: 'rock', deg: 12, hz: 0.5 },
  curtain: { kind: 'rock', deg: 3, hz: 0.3 },
  herbs: { kind: 'rock', deg: 4, hz: 0.4 },
  pot_lid: { kind: 'hop', m: 0.02, hz: 3 },
  heddles: { kind: 'hop', m: 0.03, hz: 1.4 },
  heddle_front: { kind: 'hop', m: 0.03, hz: 1.4 },
  heddle_back: { kind: 'hop', m: 0.03, hz: 1.4 },
  blower: { kind: 'shake', m: 0.004 },
  bellows: { kind: 'squash', k: 0.12, hz: 0.8 },
  // крюк висит на цепи: тянется цепь, и крюк идёт с ней
  chain: { kind: 'squash', k: 0.12, hz: 0.25 },
  shuttle: { kind: 'slide', m: 0.25, hz: 1.4 },
  log_feed: { kind: 'slide', m: 0.05, hz: 0.2 },
  // уровни выше первого: лесопилка 2 — портал по рельсам вдоль длинной стороны, 3 м за 4 с туда-обратно
  carriage: { kind: 'slide', m: 1.2, hz: 0.25, axis: 'x' },
  grinder: { kind: 'spin', speed: 14 },
  saws: { kind: 'spin', speed: 14 },
  // каждый ролик рольганга вокруг своей длинной оси (группа сама не крутится)
  ...Object.fromEntries([1, 2, 3, 4, 5, 6].map((n) => [`roller_${n}`, { kind: 'spin', speed: 3 } as Motion])),
  hermo_wheel: { kind: 'spin', speed: 1 },
  bridge_head: { kind: 'slide', m: 0.35, hz: 0.2, axis: 'x' },
  trolley: { kind: 'slide', m: 1, hz: 0.1, axis: 'x' },
  electrodes: { kind: 'hop', m: 0.03, hz: 2 },
  door_l: { kind: 'hinge', deg: 80, when: 'near' },
  door_r: { kind: 'hinge', deg: 80, when: 'near' },
  firebox_door: { kind: 'hinge', deg: 60, when: 'work' },
};

/** Узлы, у которых spin идёт вокруг длинной оси (валы), а не тонкой (диски) */
export const LONG_SPIN = /^(roller_\d|saws)$/;

/** Дверцы и клапаны ящиков вылазки: открываются, когда обыскали */
export const LOOT_HINGE = /^(door(_[lr]|_top|_low(_[lr])?)?|flap_[fblr]|lid)$/;

type V3 = [number, number, number];

/** Петля по габариту (полуразмеры): плоская — крышка (ось по длинной стороне), стоячая — дверь (ось вверх). */
export function hingeAxis(e: V3): { axis: V3; lid: boolean; normal: V3 } {
  const lid = e[1] <= e[0] && e[1] <= e[2];
  if (lid) return { axis: e[0] >= e[2] ? [1, 0, 0] : [0, 0, 1], lid, normal: [0, 1, 0] };
  return { axis: [0, 1, 0], lid, normal: e[0] <= e[2] ? [1, 0, 0] : [0, 0, 1] };
}

/** Знак угла, при котором середина части c (от петли) уходит в сторону want. */
export function hingeSign(axis: V3, c: V3, want: V3): number {
  const x = axis[1] * c[2] - axis[2] * c[1];
  const y = axis[2] * c[0] - axis[0] * c[2];
  const z = axis[0] * c[1] - axis[1] * c[0];
  return x * want[0] + y * want[1] + z * want[2] < 0 ? -1 : 1;
}
