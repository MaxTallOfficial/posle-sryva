// Карманы в бою для «Рюкзака»: остатки и применение знает только боевой HUD (CombatView и CombatActions),
// а окно рюкзака создаётся отдельно от него. HUD пишет сюда, окно читает.
export const carried: {
  /** вещь → сколько осталось в кармане */
  items: Record<string, number>;
  /** применить; отказ — незачем (здоровье полное, сыты) */
  use(id: string): 'full_hp' | 'full' | null;
} = { items: {}, use: () => null };
