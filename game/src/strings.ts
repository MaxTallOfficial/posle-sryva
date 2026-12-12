// Строки окон производства и стройки. Тексты черновые: финальные даст копирайтер (design/Голос игры.md).
// Имена предметов совпадают с файлами art/export/icons.
import { ITEM_NAME } from './sim/content.ts';
import { RECIPES, type RecipeId } from './sim/index.ts';

// Имена ресурсов, инструментов, построек и точек — в content/core/*.json (поле name, у построек ещё note):
// их, как и остальные данные, может поменять мод.
import { BUILDING_NAME } from './sim/content.ts';
export { BUILDING_NAME, BUILDING_NOTE, ITEM_NAME, NODE_NAME } from './sim/content.ts';

export const HOW = { hand: 'руками', axe: 'топором', pickaxe: 'киркой' } as const;

/** Вкладки окна производства по началу имени рецепта. */
export const TAB_NAME: Record<string, string> = {
  tool: 'Инструменты',
  med: 'Расходники',
  part: 'Детали',
  res: 'Сырьё',
};

export const REASON = {
  no_resources: 'Не хватает',
  queue_full: 'Очередь полна',
  not_built: 'Сначала почини верстак',
  low_level: 'Сначала улучши постройку',
  no_master: 'Нужен мастер',
  no_charge: 'Мастеру нужна батарея',
  max_level: 'Последний уровень',
  after_tutorial: 'После обучения',
  requires: 'Нужен',
  builder_busy: 'Идёт другая стройка',
  no_room: 'Здесь не встанет',
} as const;

/** Кому из мастеров не хватает места в мастерской (ТЗ этапа 2). */
export const NO_MASTER: Partial<Record<string, string>> = { forge: 'Нужен кузнец', medbay: 'Нужен медик' };
/** Мастер на месте, но разряжен: кнопка ведёт в его карточку. */
export const DRY_MASTER: Partial<Record<string, string>> = { forge: 'Зарядить кузнеца', medbay: 'Зарядить медика' };

/** «38 мин», «1 ч 5 мин», «12 с». */
export function duration(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000));
  if (s < 60) return `${s} с`;
  const m = Math.ceil(s / 60);
  if (m < 60) return `${m} мин`;
  const h = Math.floor(m / 60);
  return m % 60 ? `${h} ч ${m % 60} мин` : `${h} ч`;
}

/** Имя рецепта: что получится. */
export function recipeName(id: RecipeId): string {
  return ITEM_NAME[recipeItem(id)];
}
/** Вещь рецепта: у второго рецепта той же вещи (бинты в медпункте) свой id. */
export function recipeItem(id: RecipeId) {
  const g = RECIPES[id].gives;
  return ('tool' in g ? g.tool : Object.keys(g.items)[0]) as keyof typeof ITEM_NAME;
}

/** Первая буква строчной: название шага или предмета внутри фразы */
export const low = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);

/**
 * Сообщения игроку, реплики, записки и диалоги сцены — всё, что переживёт новый интерфейс.
 * Тексты окон (ui/craft.ts, ui/build.ts, ui/hud.ts) — временный слой, уйдут вместе с ним.
 * Правит копирайтер по design/Голос игры.md; до 90 знаков, без рода.
 */
export const MSG = {
  close: 'Закрыть',
  // обучение
  stepDone: (done: string, next: string) => `Готово: ${low(done)}. Дальше — ${low(next)}`,
  tutorialDone: 'Обучение пройдено',
  stepLabel: (step: string, goal: string, have: number, need: number) => `Обучение, ${step}: ${low(goal)}, ${have} из ${need}. Открыть шаг`,
  noteToolbox: 'Записка: «Палка, камень, проволока — вот и кирка»',
  rustyAxe: 'Ржавый топор — у героя',
  noteCache: 'Записка: «Убежище твоё. Не ходи к центру ночью. И не верь тишине»',
  credits: (n: number) => `Кредиты: +${n}`,
  creditsSpent: (n: number) => `Кредиты: −${n}`,
  miraWho: 'Мира',
  miraFirst: 'На связи, это Мира! Голос в эфире тоже слышишь? По краю ещё живут люди, и мы держимся вместе. Приём.',
  radioOff: 'Конец связи',
  friendsOpen: 'В панели появились «Друзья»',
  poleQuiet: 'Рупор молчит',
  poleHiss: 'В рупоре только шипение',
  roadBlocked: 'Дорогу закрывает завал',
  sortieLater: 'Вылазки откроются после обучения',
  sortieWho: 'Вылазка',
  sortieStub: 'Лесополоса: газонокосильщик на краю, ящик, остов, лён и ромашка. В первый раз герой вернётся сразу с добычей.',
  sortieGo: 'Выехать',
  sortieLoot: 'Добыча с Лесополосы',
  gateLater: 'Ворота к свалке — после первой вылазки',
  gateNeed: (need: string) => `Для ворот нужно: ${need}`,
  gateDone: 'Ворота починены. Дорога на свалку открыта',
  // добыча
  needAxe: 'Нужен топор',
  needPick: 'Нужна кирка',
  axeBroke: 'Топор сломался',
  pickBroke: 'Кирка сломалась',
  shovelBroke: 'Лопата сломалась',
  cantReach: 'К этому месту не подойти',
  saveRejected: 'Сохранение не читается. Убежище начато заново, старая запись отложена',
  saveFailed: 'Прогресс не сохраняется: хранилище браузера недоступно',
  // грядки
  needShovel: 'Нужна лопата',
  noCredits: 'Не хватает кредитов',
  bedExists: 'Грядка уже есть',
  noBed: 'Нет грядки',
  cantDig: 'Здесь не вскопать',
  bedDug: (price: number) => `Грядка вскопана. Кредиты: −${price}`,
  bedSold: (n: number) => `Грядка продана. Кредиты: +${n}`,
  ripeIn: (crop: string, time: string) => `${crop} созреет через ${time}`,
  noSeeds: 'Нет семян',
  // станки
  toolToHero: (name: string, n: number) => (n > 1 ? `${name} ×${n} — у героя` : `${name} — у героя`),
  // отладка и загрузка
  resetAsk: 'Начать убежище заново? Сохранение пропадёт.',
  loadFailed: 'Не удалось загрузить модели',
} as const;

const NEED_AT: Record<string, string> = { workbench: 'верстак', forge: 'кузнец' };
/** Рецепт закрыт уровнем постройки: «Нужен верстак ур. 2» (неразрывный пробел перед цифрой); нет данных — общая причина. */
export function levelNeed(recipe: { building: string; level?: number } | undefined): string {
  if (!recipe?.level) return REASON.low_level;
  const who = NEED_AT[recipe.building] ?? (BUILDING_NAME as Record<string, string>)[recipe.building]?.toLowerCase() ?? recipe.building;
  return `Нужен ${who} ур.\u00a0${recipe.level}`;
}
