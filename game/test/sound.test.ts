import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { admit, busGain, silent, type Voice } from '../src/sound.ts'
import sounds from '../content/core/sounds.json' with { type: 'json' }

const P = { vol: 80, music: 0, sfx: 50, voice: 100, bg: false }

test('громкость шины — квадрат ползунка, музыка на нуле не глушит эффекты', () => {
  assert.equal(busGain(P, 'master').toFixed(2), '0.64')
  assert.equal(busGain(P, 'music'), 0)
  assert.equal(busGain(P, 'sfx'), 0.25)
})

test('в скрытой вкладке тишина, если фоновый звук не включён', () => {
  assert.equal(silent(P, true), true)
  assert.equal(silent(P, false), false)
  assert.equal(silent({ ...P, bg: true }, true), false)
})

const v = (id: string, prio: number, at: number): Voice => ({ id, prio, at })

test('сверх предела вытесняется самый тихий по важности и самый старый', () => {
  const act = [v('mower_attack', 3, 1), v('step', 1, 2), v('step', 1, 3)]
  assert.deepEqual(admit(act, v('hit_light', 2, 4), 3, 8), { play: true, stop: act[1] })
  // шаг не вытесняет более важное
  assert.deepEqual(admit([act[0]], v('step', 1, 4), 1, 8), { play: false })
  assert.deepEqual(admit(act, v('x', 1, 4), 24, 8), { play: true })
})

test('одно событие не звучит чаще своего max', () => {
  const act = [v('step', 1, 1), v('step', 1, 2)]
  assert.deepEqual(admit(act, v('step', 1, 3), 24, 2), { play: true, stop: act[0] })
})

test('каждый звуковой файл на месте и записан в SOURCES.md', () => {
  const dir = new URL('../public/audio/', import.meta.url)
  const listed = readFileSync(new URL('SOURCES.md', dir), 'utf8')
  const files = readdirSync(dir, { recursive: true, encoding: 'utf8' }).filter((f) => f.endsWith('.m4a'))
  for (const f of files) assert.ok(listed.includes(f), `нет источника: ${f}`)
  for (const e of Object.values(sounds)) for (const f of e.files) assert.ok(existsSync(new URL(f, dir)), `нет файла: ${f}`)
})
