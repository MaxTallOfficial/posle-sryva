// Порядок карточек в «Стройке». Отдельно от окна, чтобы тест сверял его с контентом.
import { BUILDINGS, type BuildingId } from '../sim/index.ts';

export const BUILD_ORDER: BuildingId[] = ['storage', 'stash_box', 'sawmill', 'smelter', 'loom', 'kitchen', 'stonecutter', 'assembly_rig', 'medbay', 'forge', 'wardrobe'];

/** Всё, что можно построить по реестру: сначала порядок выше, потом постройки модов. Верстак не строят, а чинят. */
export const buildList = (): BuildingId[] => [
  ...BUILD_ORDER.filter((id) => BUILDINGS[id]),
  ...(Object.keys(BUILDINGS) as BuildingId[]).filter((id) => id !== 'workbench' && !BUILD_ORDER.includes(id)),
];
