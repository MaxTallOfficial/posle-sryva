// Тонкая обёртка над localStorage для сохранения убежища и вход для действий игрока.
// Формат и проверка — sim/save.ts; действия — sim/actions.ts: каждое применяется здесь и уходит на сервер (net.ts).
import { makeShelter, parseShelter, serializeShelter, type Shelter } from './sim/save.ts'
import { act, type Action, type ActResult, type Stamped } from './sim/actions.ts'

/** Результат действия нужного вида: сцены сразу видят свои поля. */
export type ResultOf<T extends Action['t']> = Extract<ActResult, { t: T }> | Extract<ActResult, { t: 'bad' }>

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
  /**
   * Сделать действие: применить к состоянию, записать и отправить на сервер. Все изменения убежища — только так,
   * иначе сервер о них не узнает и при сверке вернёт своё состояние.
   */
  act<A extends Action>(a: A): ResultOf<A['t']>
  /** Стереть запись и больше не писать до перезагрузки (кнопка «Сброс»: иначе pagehide запишет всё обратно). */
  wipe(): void
  /** Больше не писать до перезагрузки: в хранилище уже запись сервера, своё состояние разошлось с ним. */
  lock(): void
}

export interface ActLink {
  /** серверное время */
  now(): number
  /** отправить сделанное действие на сервер */
  send(st: Stamped): void
  /** действие сделано: на него отзываются звуки */
  done?(a: Action, r: ActResult): void
  /** принимать ли действия отладки */
  dev: boolean
}

const OFFLINE: ActLink = { now: () => Date.now(), send: () => {}, dev: false }

/** store — функцией: в закрытом хранилище браузер бросает ошибку уже на слове localStorage. */
export function openSave(store: () => TextStore, now: number, link: ActLink = OFFLINE): Opened {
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
    lock() {
      writable = false
    },
    wipe() {
      writable = false
      try {
        store().removeItem(SAVE_KEY)
      } catch (e) {
        console.warn('[save] не стёрлось:', e)
      }
    },
    act<A extends Action>(a: A): ResultOf<A['t']> {
      const at = link.now()
      const r = act(state, a, at, { dev: link.dev })
      // отказ проверки формы — ошибка игры, на сервер такое не шлём
      if (r.t !== 'bad') link.send({ at, a })
      else console.warn('[act] неверное действие:', r.reason, a)
      this.save()
      link.done?.(a, r)
      return r as ResultOf<A['t']>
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
