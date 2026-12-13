// Голод в убежище, правила интерфейса (design/ТЗ — голод в убежище.md, §5). Без DOM — проверяется тестом.
import { Storage, eatHome, type ResourceId, type Shelter } from '../sim/index.ts'

/** ниже этой сытости видна плашка и «Вы голодны» в «Сборах» */
export const HUNGER_SHOW = 50
/** ниже этой — голоден: полоса красная, уведомление */
export const HUNGER_LOW = 30

/** «Переход через 30»: одно уведомление, следующее — только после подъёма до 50. */
export function hungerCross(armed: boolean, food: number): { armed: boolean; notify: boolean } {
  if (food < HUNGER_LOW) return { armed: false, notify: armed }
  return { armed: armed || food >= HUNGER_SHOW, notify: false }
}

/** «Поесть» на копии склада: что съест сим. want — вещь с карточки; сим без него берёт по своему правилу. */
const probe = (s: Shelter, want?: ResourceId): ResourceId | null =>
  (eatHome as (s: Shelter, want?: ResourceId) => ResourceId | null)({ ...s, storage: new Storage(s.storage.snapshot()) }, want)

/** что съест «Поесть»; null — нечего или сыт */
export const nextMeal = (s: Shelter): ResourceId | null => probe(s)
/** «Съесть» на карточке: только когда сим съест именно эту вещь */
export const canEatItem = (s: Shelter, id: ResourceId): boolean => probe(s, id) === id
