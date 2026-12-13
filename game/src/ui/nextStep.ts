// «Что делать дальше» (замечания после игры 2026-12-13, №2): следующее действие, где и чем, и куда смотреть
// по «Показать». Шаги — sim/tutorial, поручения — sim/tasks; здесь только слова. Без DOM: проверяет test/nextStep.
// Названия дел — в инфинитиве (design/Тексты интерфейса 2.0, п. 13). Тексты вычитаны копирайтером 2026-12-14.
import {
  GATE_COST, ITEM_NAME, NODES, TASKS, currentGoal, currentStep, entries,
  type ResourceId, type Shelter, type Target,
} from '../sim/index.ts';
import { HOW } from '../strings.ts';

export interface NextText {
  /** сменился ключ — карточка раскрывается заново */
  key: string;
  title: string;
  /** «1 из 3»; у дел на один раз — пусто */
  count: string;
  where: string;
}

/** куда ведёт «Показать»: цель во дворе, ближайшая точка ресурса, карта или раздел «Планшета» */
export type Aim = Target | { kind: 'res'; res: ResourceId } | { kind: 'map' } | { kind: 'tab'; name: string };

//   — неразрывный пробел после коротких предлогов и союзов (Голос игры, п. 5)
const BENCH = 'На верстаке';
const BUILD = '«Планшет» → «Строить»';

// цели шагов по порядку, как в STEPS; без второй строки — добыча: чем берут, берётся из nodes.json
export const GOAL_TEXT: Record<string, [title: string, where?: string][]> = {
  yard: [['Подобрать ржавый топор', 'У ворот, на земле'], ['Срубить молодые берёзы'], ['Собрать кучки камней'], ['Собрать валежник']],
  bench: [['Открыть ящик хозяина', 'У верстака'], ['Разобрать старый забор'], ['Починить верстак', 'Во дворе'], ['Сделать кирку', BENCH], ['Сделать топор', BENCH]],
  beds: [['Разобрать поддоны'], ['Сделать лопату', BENCH], ['Вскопать грядки', '«Строить» → «Грядка», лопатой'], ['Посадить картофель', 'На пустой грядке'], ['Собрать урожай', 'На грядке, когда созреет']],
  ruins: [['Разобрать балки'], ['Разобрать кирпич'], ['Разобрать листы кровли'], ['Открыть тайник', 'Под люком в руинах']],
  buildings: [['Поставить лесопилку', BUILD], ['Поставить плавильню', BUILD], ['Сделать железный топор', BENCH], ['Сделать железную кирку', BENCH], ['Поставить склад', BUILD], ['Поставить кухню', BUILD], ['Поставить ткацкий станок', BUILD]],
  road_forest: [['Срубить упавшие стволы'], ['Убрать кучу веток']],
  sortie: [['Сходить на вылазку', 'Жёлтое кольцо на краю двора']],
  home: [['Испечь картофель', 'На кухне'], ['Соткать ткань', 'На ткацком станке'], ['Сделать бинты', BENCH]],
  road_dump: [['Починить ворота свалки']],
  radio: [['Выйти на связь', 'Рупор на столбе у верстака']],
  efim: [['Выкопать клады у Ефима', '«Друзья» → «В гости», лопатой']],
  builder: [['Встретить Ефима', 'У ворот']],
  rig: [['Поставить станок сборки', BUILD]],
};

export const TASK_WHERE: Record<string, { where: string; aim: Aim }> = {
  chop: { where: 'Деревья во дворе, топором', aim: { kind: 'res', res: 'res_logs' } },
  stone: { where: 'Камни и валуны во дворе', aim: { kind: 'res', res: 'res_stone' } },
  harvest: { where: 'На грядках', aim: { kind: 'bed' } },
  cook: { where: 'На кухне', aim: { kind: 'building', id: 'kitchen' } },
  bench: { where: BENCH, aim: { kind: 'item', id: 'workbench' } },
  smelt: { where: 'В плавильне', aim: { kind: 'building', id: 'smelter' } },
  scrap: { where: 'На вылазке', aim: { kind: 'map' } },
  mower: { where: 'На вылазке', aim: { kind: 'map' } },
  battery: { where: 'На станке сборки', aim: { kind: 'building', id: 'assembly_rig' } },
  workers: { where: '«Планшет» → «Работники»', aim: { kind: 'tab', name: 'Работники' } },
};

const of = (have: number, need: number) => (need > 1 ? `${Math.min(have, need)} из ${need}` : '');

/** Эти точки по рассказу не двор (руины, лесная дорога): только чем добывать */
const AWAY = new Set(['ruin_beams', 'ruin_bricks', 'ruin_roof_sheets', 'fallen_trunk', 'branch_pile']);

/** Где и чем для добычи: «Во дворе, топором», вне двора — «Топором» */
function gatherWhere(target: Target | undefined): string {
  if (target?.kind !== 'node') return '';
  const def = NODES[target.def[0]];
  const how = def.mode === 'hand' || !def.tool ? HOW.hand : HOW[def.tool as keyof typeof HOW] ?? HOW.hand;
  return AWAY.has(target.def[0]) ? how[0].toUpperCase() + how.slice(1) : `Во дворе, ${how}`;
}

/** Обучение идёт — текущая цель шага; кончилось — первое невыполненное поручение; иначе ничего */
export function nextStep(s: Shelter): (NextText & { aim: Aim | null }) | null {
  const step = currentStep(s);
  if (step) {
    const goal = currentGoal(s);
    if (!goal) return null;
    const i = step.goals.indexOf(goal);
    const [title, where] = GOAL_TEXT[step.id]?.[i] ?? [goal.text];
    const gate = step.id === 'road_dump'
      ? `Нужно: ${entries(GATE_COST).map(([id, n]) => `${ITEM_NAME[id].toLowerCase()} ${n}`).join(', ')}` : '';
    return {
      key: `${step.id}:${i}`, title, count: of(goal.have(s), goal.need),
      where: where ?? (gate || gatherWhere(goal.target)), aim: goal.target ?? null,
    };
  }
  const task = s.tasks.slots.find((x) => TASKS[x.tpl] && x.done < x.need);
  if (!task) return null;
  const def = TASKS[task.tpl];
  const place = TASK_WHERE[def.deed];
  return {
    key: `${task.tpl}:${task.at}`, title: def.title, count: of(task.done, task.need),
    where: place?.where ?? '', aim: place?.aim ?? null,
  };
}
