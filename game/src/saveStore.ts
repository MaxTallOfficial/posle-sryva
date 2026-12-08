// Тонкая обёртка над localStorage для сохранения убежища. Сервера пока нет.
// Формат и проверка — sim/save.ts; здесь только чтение, запись и судьба нечитаемой записи.
import { makeShelter, parseShelter, serializeShelter, type Shelter } from './sim/save.ts'

export const SAVE_KEY = 'shelter'

/** Что нужно от localStorage; в тестах — простая подмена. */
export interface TextStore {
  getItem(key: string): string | null
  setItem(key: string, value: string): void
  removeItem(key: string): void
}

export interface Opened {
  shelter: Shelter
  /** Сохранение было, но не прочиталось: начато новое убежище. */
  rejected: boolean
  /** Записать состояние; false — не получилось. */
  save(): boolean
  /** Стереть запись и больше не писать до перезагрузки (кнопка «Сброс»: иначе pagehide запишет всё обратно). */
  wipe(): void
}

/** store — функцией: в закрытом хранилище браузер бросает ошибку уже на слове localStorage. */
export function openSave(store: () => TextStore, now: number): Opened {
  let shelter: Shelter | null = null
  let rejected = false
  // пока не ясно, что старая запись прочитана или отложена, поверх неё не пишем
  let writable = false
  try {
    const text = store().getItem(SAVE_KEY)
    if (text !== null) {
      const r = parseShelter(text, now)
      if (r.ok) shelter = r.shelter
      else {
        rejected = true
        console.warn('[save] сохранение не прочитано:', r.reason, r.detail)
        store().setItem(`${SAVE_KEY}.rejected.${now}`, text)
      }
    }
    writable = true
  } catch (e) {
    console.warn('[save] хранилище недоступно:', e)
  }
  const state = shelter ?? makeShelter()
  return {
    shelter: state,
    rejected,
    wipe() {
      writable = false
      try {
        store().removeItem(SAVE_KEY)
      } catch (e) {
        console.warn('[save] не стёрлось:', e)
      }
    },
    save() {
      if (!writable) return false
      try {
        store().setItem(SAVE_KEY, serializeShelter(state))
        return true
      } catch (e) {
        console.warn('[save] не записалось:', e)
        return false
      }
    },
  }
}
