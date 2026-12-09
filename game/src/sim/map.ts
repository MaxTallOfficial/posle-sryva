// Раскладка точек добычи — одна на всех (ТЗ 3.5, 9.5): по ней игра ставит точки, а сервер проверяет,
// что удар пришёл по точке, которая есть на карте. Постоянные номера не менять и не отдавать другой точке.
import type { NodeId } from './data.ts'

export interface MapPoint {
  /** постоянный номер: по нему точка хранится в сохранении — не менять и не отдавать другой точке */
  id: string;
  def: NodeId;
  look: string;
  /** центр площадки: восток, север, м (округляется до клеток) */
  at: [number, number];
  /** поворот, градусы против часовой стрелки сверху */
  yaw?: number;
  /** сдвиг модели на восток внутри площадки, м */
  shift?: number;
  /** модель уже стоит на сетке под этим именем */
  item?: string;
}

// раскладка прототипа двора; числа точек каждого вида — таблица 2.3
export const MAP_POINTS: MapPoint[] = [
  { id: 'deadwood_1', def: 'deadwood', look: 'deadwood_a', at: [-3, -2.25], yaw: 8 },
  { id: 'deadwood_2', def: 'deadwood', look: 'deadwood_b', at: [4.5, -2.25], yaw: -7 },
  { id: 'deadwood_3', def: 'deadwood', look: 'deadwood_a', at: [-7.5, 5.25], yaw: -10 },
  { id: 'deadwood_4', def: 'deadwood', look: 'deadwood_b', at: [-10.5, -2.25], yaw: 6 },
  // секции по 2 м стоят парами вплотную: площадки по 3 м, сдвиг навстречу
  { id: 'fence_1', def: 'fence_section', look: 'fence_old_a', at: [7.5, -5.25], shift: 0.5 },
  { id: 'fence_2', def: 'fence_section', look: 'fence_old_b', at: [10.5, -5.25], shift: -0.5 },
  { id: 'fence_3', def: 'fence_section', look: 'fence_old_a', at: [13.5, -5.25], shift: 0.5 },
  { id: 'fence_4', def: 'fence_section', look: 'fence_old_b', at: [16.5, -5.25], shift: -0.5 },
  { id: 'pallets_1', def: 'pallet_stack', look: 'pallets', at: [0.75, -3.75] },
  { id: 'pallets_2', def: 'pallet_stack', look: 'pallets', at: [-8.25, 0.75], yaw: 5 },
  { id: 'mower_frame_1', def: 'mower_frame', look: 'mower_wreck', at: [-3.4, 2.4], item: 'mowerWreck' },
  // обучение (ТЗ 1.2): точки двора под шаги 1–6, сколько каких — sim TUTORIAL_YARD
  { id: 'mower_frame_2', def: 'mower_frame', look: 'mower_wreck_m', at: [-6.75, -8.25], yaw: 20 },
  { id: 'mower_frame_3', def: 'mower_frame', look: 'mower_wreck_m', at: [5.25, -9.75], yaw: -30 },
  { id: 'mower_frame_4', def: 'mower_frame', look: 'mower_wreck_m', at: [14.25, -8.25], yaw: 60 },
  { id: 'birch_young_1', def: 'birch_young', look: 'birch_young_a', at: [-1.5, 7.5], yaw: 40 },
  { id: 'birch_young_2', def: 'birch_young', look: 'birch_young_b', at: [1.5, 8.25], yaw: 160 },
  { id: 'birch_young_3', def: 'birch_young', look: 'birch_young_a', at: [4.5, 7.5], yaw: 250 },
  { id: 'stone_pile_1', def: 'stone_pile', look: 'stone_pile_a', at: [-6.75, -3.75], yaw: 10 },
  { id: 'stone_pile_2', def: 'stone_pile', look: 'stone_pile_b', at: [-0.75, -6.75], yaw: 75 },
  { id: 'stone_pile_3', def: 'stone_pile', look: 'stone_pile_c', at: [2.25, -6.75], yaw: -30 },
  { id: 'stone_pile_4', def: 'stone_pile', look: 'stone_pile_a', at: [11.25, 0.75], yaw: 120 },
  { id: 'stone_pile_5', def: 'stone_pile', look: 'stone_pile_b', at: [-12.75, 3.75], yaw: 200 },
  { id: 'stone_pile_6', def: 'stone_pile', look: 'stone_pile_c', at: [8.25, 3.75], yaw: 15 },
  { id: 'birch_1', def: 'birch', look: 'birch_a', at: [-8.25, 9.75], yaw: 0 },
  { id: 'birch_2', def: 'birch', look: 'birch_b', at: [-5.25, 11.25], yaw: 120 },
  { id: 'birch_3', def: 'birch', look: 'birch_c', at: [-2.25, 11.25], yaw: 240 },
  { id: 'birch_4', def: 'birch', look: 'birch_a', at: [7.75, 11.25], yaw: 60 },
  { id: 'birch_5', def: 'birch', look: 'birch_b', at: [10.75, 9.75], yaw: 180 },
  { id: 'birch_6', def: 'birch', look: 'birch_c', at: [13.75, 11.25], yaw: 300 },
  { id: 'pine_1', def: 'pine', look: 'pine_a', at: [-11.25, 8.25], yaw: 30 },
  { id: 'pine_2', def: 'pine', look: 'pine_b', at: [16.75, 8.25], yaw: 200 },
  { id: 'boulder_small_1', def: 'boulder_small', look: 'boulder_small_a', at: [14.25, 2.25], yaw: 20 },
  { id: 'boulder_small_2', def: 'boulder_small', look: 'boulder_small_b', at: [17.25, 3.75], yaw: 140 },
  { id: 'boulder_small_3', def: 'boulder_small', look: 'boulder_small_a', at: [-15.75, 0.75], yaw: 260 },
  { id: 'boulder_small_4', def: 'boulder_small', look: 'boulder_small_b', at: [-14.25, -5.25], yaw: 80 },
  { id: 'boulder_1', def: 'boulder', look: 'boulder_a', at: [19.5, -1.5], yaw: 30 },
  { id: 'ruin_beams_1', def: 'ruin_beams', look: 'ruin_beams', at: [-18.75, 2.25], yaw: 15 },
  { id: 'ruin_bricks_1', def: 'ruin_bricks', look: 'ruin_bricks', at: [-20.25, 3.75], yaw: -20 },
  { id: 'ruin_roof_1', def: 'ruin_roof_sheets', look: 'ruin_roof', at: [-17.25, 3.75], yaw: 90 },
  { id: 'fallen_1', def: 'fallen_trunk', look: 'fallen_birch', at: [22.5, 1.5], yaw: 75 },
  { id: 'fallen_2', def: 'fallen_trunk', look: 'fallen_birch', at: [24.75, -1.5], yaw: 100 },
  { id: 'fallen_3', def: 'fallen_trunk', look: 'fallen_birch', at: [22.5, -4.5], yaw: 60 },
  { id: 'branch_pile_1', def: 'branch_pile', look: 'branch_pile', at: [26.25, 1.5], yaw: 30 },
];

const BY_ID = new Map(MAP_POINTS.map((p) => [p.id, p]))
/** Точка карты по номеру; нет — такой точки нет. */
export function mapPoint(id: string): MapPoint | undefined {
  return BY_ID.get(id)
}
