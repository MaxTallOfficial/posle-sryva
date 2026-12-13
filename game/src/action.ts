// Кнопка действия (телефон) и E (ПК) — design/ТЗ — кнопка действия.md. Кнопку и бирку «[E] Глагол» рисует интерфейс (src/ui):
// каждый кадр читает action.current(), по касанию зовёт press(), по отпусканию (и pointercancel) — release().
// Цель выбирают сцены (main.ts — двор, sortieScene.ts — вылазка) через sim/pick.ts.
import type { Vector3 } from '@babylonjs/core/Maths/math.vector';

/** ключ значка */
export type ActionKind = 'chop' | 'mine' | 'dig' | 'gather' | 'take' | 'open' | 'search' | 'pick' | 'hack' | 'leave' | 'revive';

/** тексты глаголов (ТЗ 3.3) */
export const VERB: Record<ActionKind, string> = {
  chop: 'Рубить', mine: 'Добыть', dig: 'Копать', gather: 'Собрать', take: 'Забрать', open: 'Открыть', search: 'Обыскать',
  pick: 'Поднять', hack: 'Взломать', leave: 'Уйти', revive: 'Поднять друга',
};

/** цель, как её отдаёт сцена */
export interface ActionTarget {
  kind: ActionKind;
  run(): void;
  /** точка мира под бирку */
  at: Vector3;
  /** номер контура для подсветки */
  outline: number;
  holdSec?: number;
  /** 0…1, пока идёт действие с кольцом (обыск) */
  readonly progress?: number;
}

export interface ActionView {
  verb: string;
  kind: ActionKind;
  /** действие требует держать столько секунд */
  holdSec?: number;
  progress: number;
  /** место цели на экране, CSS px холста (бирка на ПК); null — за краем */
  at: { x: number; y: number } | null;
}

/** fresh — пересчитать цель прямо сейчас, иначе последняя посчитанная */
type Find = (fresh: boolean) => ActionTarget | null;
let find: Find = () => null;
let project: (p: Vector3) => ActionView['at'] = () => null;
let held = false;

export function bindAction(source: Find, toScreen: typeof project): void {
  find = source;
  project = toScreen;
}

export const action = {
  current(): ActionView | null {
    const t = find(false);
    return t && { verb: VERB[t.kind], kind: t.kind, holdSec: t.holdSec, progress: t.progress ?? 0, at: project(t.at) };
  },
  press(): void {
    held = true;
    find(true)?.run();
  },
  release(): void {
    held = false;
  },
  /** кнопку или E держат: добыча переходит на следующую точку (ТЗ 3.6) */
  get held(): boolean {
    return held;
  },
};
