// Строки окон производства и стройки. Тексты черновые: финальные даст копирайтер (design/Голос игры.md).
// Имена предметов совпадают с файлами art/export/icons.
import type { BuildingId, NodeId, RecipeId, ResourceId, ToolId } from './sim/index.ts';

export const ITEM_NAME: Record<ResourceId | ToolId, string> = {
  res_logs: 'Брёвна',
  res_planks: 'Доски',
  res_sticks: 'Палки',
  res_wire: 'Проволока',
  res_stone: 'Камень',
  res_scrap_iron: 'Лом железа',
  res_scrap_copper: 'Лом меди',
  res_scrap_lead: 'Лом свинца',
  seed_potato: 'Семена картофеля',
  seed_carrot: 'Семена моркови',
  res_blocks: 'Блоки',
  res_iron: 'Железо',
  res_copper: 'Медь',
  res_lead: 'Свинец',
  res_cable: 'Провод',
  res_flax: 'Лён',
  res_cloth: 'Ткань',
  med_bandage: 'Бинт',
  part_chip: 'Плата',
  part_frame_1: 'Каркас I',
  part_drive_1: 'Привод I',
  part_control_1: 'Плата управления I',
  crop_potato: 'Картофель',
  crop_carrot: 'Морковь',
  food_baked_potato: 'Печёный картофель',
  food_canned: 'Консервы',
  herb_chamomile: 'Ромашка',
  core_simple: 'Простое ядро',
  bp_fragment: 'Обрывок чертежа',
  gun_zip_revolver: 'Самопал',
  ammo_scrap: 'Патроны',
  wpn_pipe: 'Труба',
  tool_axe_rusty: 'Ржавый топор',
  tool_axe_stone: 'Самодельный топор',
  tool_pick_stone: 'Самодельная кирка',
  tool_shovel_wood: 'Самодельная лопата',
  tool_axe_1: 'Железный топор',
  tool_pick_1: 'Железная кирка',
  tool_shovel_1: 'Железная лопата',
};

export const BUILDING_NAME: Record<BuildingId, string> = {
  workbench: 'Верстак',
  storage: 'Склад',
  sawmill: 'Лесопилка',
  stonecutter: 'Камнерезка',
  smelter: 'Плавильня',
  loom: 'Ткацкий станок',
  kitchen: 'Кухня',
  assembly_rig: 'Станок',
  forge: 'Кузница',
};

/** Что делает постройка — строка под названием в каталоге стройки. */
export const BUILDING_NOTE: Record<BuildingId, string> = {
  workbench: 'инструменты, бинты, детали',
  storage: 'место для запасов',
  sawmill: 'доски из брёвен',
  stonecutter: 'блоки из камня',
  smelter: 'железо, медь, свинец, провод',
  loom: 'ткань изо льна',
  kitchen: 'еда',
  assembly_rig: 'сборка работников',
  forge: 'оружие и броня',
};

/** Точки добычи: имя и как с ними работают — для «Где взять?». */
export const NODE_NAME: Record<NodeId, string> = {
  birch_young: 'Молодая берёза',
  birch: 'Берёза',
  pine: 'Сосна',
  stump: 'Пень',
  fallen_trunk: 'Упавший ствол',
  ruin_beams: 'Балки руин',
  branch_pile: 'Куча веток',
  deadwood: 'Валежник',
  bush: 'Куст',
  fence_section: 'Старый забор',
  pallet_stack: 'Поддоны',
  stone_pile: 'Кучка камней',
  boulder_small: 'Малый валун',
  boulder: 'Валун',
  concrete_block: 'Бетонный блок',
  ruin_bricks: 'Кирпич руин',
  tin_pile: 'Куча жести',
  old_machinery: 'Старая техника',
  car_body: 'Кузов легковушки',
  truck_cab: 'Кабина грузовичка',
  mower_frame: 'Остов косилки',
  battery_stack: 'Старые аккумуляторы',
  cable_reel: 'Кабельная катушка',
  ruin_roof_sheets: 'Листы кровли',
};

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
  not_built: 'Сначала почините верстак',
  max_level: 'Последний уровень',
  after_tutorial: 'После обучения',
  requires: 'Нужен',
  builder_busy: 'Идёт другая стройка',
  no_room: 'Здесь не встанет',
} as const;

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
  return ITEM_NAME[id];
}
