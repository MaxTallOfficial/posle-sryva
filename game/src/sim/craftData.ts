// Рецепты, очереди и цены построек первого периода убежища.
// Источники: «Экономика и ресурсы» 3, «Схема крафтов и прогресса» 4, 5, 8, 9, 14, «ТЗ — убежище» 4.2.
// Предложения, которых в документах нет: время инструментов и деталей на верстаке, очередь верстака,
// очереди камнерезки и ткацкого станка, TUTORIAL_BUILD_MS.
const SEC = 1000

// Таблицы — в content/core/recipes.json и buildings.json, собираются реестром (registry.ts, content.ts).
export { BUILDINGS, BUILDING_DEFS, RECIPES, type BuildingId, type RecipeId } from './content.ts'
export type { BuildingDef, LevelDef, RecipeDef } from './content.ts'

/** В обучении любая вещь в очереди делается за секунду. */
export const TUTORIAL_ITEM_MS = SEC
