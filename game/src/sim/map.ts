// Раскладка точек добычи — одна на всех (ТЗ 3.5, 9.5): по ней игра ставит точки, а сервер проверяет,
// что удар пришёл по точке, которая есть на карте. Постоянные номера не менять и не отдавать другой точке.
// Сама раскладка — данные: content/core/points.json и раздел points у модов (design/Моды.md, 4).
import { POINT_BY_ID } from './content.ts'

export { MAP_POINTS, type MapPoint } from './content.ts'

/** Точка карты по номеру; нет — такой точки нет. */
export function mapPoint(id: string) {
  return POINT_BY_ID.get(id)
}
