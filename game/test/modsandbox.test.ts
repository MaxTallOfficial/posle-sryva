import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ModSandbox, type ModState } from '../src/modsandbox/index.ts'
import { BIRCH_MOD, runProbe, seeded } from '../src/modsandbox/probe.ts'
import { shelterRng } from '../src/sim/actions.ts'
import type { Shelter } from '../src/sim/index.ts'

const empty = (): ModState => ({ storage: {}, credits: 0, marks: {}, data: null })
const noRng = () => { throw new Error('rng не нужен') }

// отпечаток пробы, посчитанный в браузере (Chromium, страница sandbox.html на dev-сервере Vite)
const BROWSER_HASH = 'b84167ac'

test('мод «каждый 10-й удар по берёзе — +1 бревно» через after:hit', async () => {
  const box = await ModSandbox.create('birch10', BIRCH_MOD)
  assert.deepEqual([...box.hooks], ['after:hit'])
  let st: ModState = { storage: { res_logs: 2 }, credits: 0, marks: {}, data: null }
  for (let i = 1; i <= 25; i++) {
    const r = box.run('after:hit', { def: i % 7 === 0 ? 'pine' : 'birch', ok: true }, st, noRng)
    assert.ok(r.ok, !r.ok ? r.error.message : '')
    st = r.state
  }
  // ударов по берёзе: 25 − 3 (7, 14, 21 — сосна) = 22 → две награды
  assert.deepEqual(st.data, { hits: 22 })
  assert.equal(st.storage.res_logs, 4)
  // крючка нет — состояние то же, вызова не было
  const none = box.run('before:hit', { def: 'birch', power: 5 }, st, noRng)
  assert.ok(none.ok && !none.called)
  box.dispose()
})

test('состояние ходит копией: мод не трогает объект игры', async () => {
  const box = await ModSandbox.create('copy', `mod.on('after:hit', (ev, api) => { api.storage.add('res_logs', 5); ev.x = 1 })`)
  const st = { storage: { res_logs: 1 }, credits: 0, marks: {}, data: null }
  const ev = { def: 'birch' }
  const r = box.run('after:hit', ev, st, noRng)
  assert.ok(r.ok)
  assert.equal(r.state.storage.res_logs, 6)
  assert.equal(st.storage.res_logs, 1)
  assert.deepEqual(ev, { def: 'birch' })
  box.dispose()
})

test('before: отмена с причиной и смена чисел', async () => {
  const box = await ModSandbox.create('before', `
    mod.on('before:hit', (ev, api) => {
      if (ev.def === 'oak' && !api.marks.get('oak_ok')) return { cancel: 'дуб рубят после задания' }
      ev.power = ev.power * 2
      ev.def = 'hacked' // строки игра не берёт
    })
    mod.on('action:pay', (ev, api) => { if (!api.credits.take(ev.cost)) return; api.marks.set('oak_ok', true) })
    mod.on('after:hit', () => ({ cancel: 'поздно' }))
  `)
  const st = { ...empty(), credits: 3 }
  const c = box.run('before:hit', { def: 'oak', power: 4 }, st, noRng)
  assert.ok(c.ok && c.cancel === 'дуб рубят после задания')
  const n = box.run('before:hit', { def: 'birch', power: 4 }, st, noRng)
  assert.ok(n.ok && !n.cancel)
  assert.deepEqual(n.nums, { power: 8 })
  const pay = box.run('action:pay', { cost: 2 }, st, noRng)
  assert.ok(pay.ok)
  assert.equal(pay.state.credits, 1)
  assert.equal(pay.state.marks.oak_ok, true)
  const late = box.run('after:hit', {}, st, noRng)
  assert.ok(!late.ok && late.error.kind === 'bad-result')
  box.dispose()
})

test('нет Date, Math.random и eval; случайность — только api.random() из зерна', async () => {
  const box = await ModSandbox.create('det', `
    mod.on('action:look', (ev, api) => {
      api.marks.set('date', typeof Date)
      api.marks.set('eval', typeof eval)
      api.marks.set('timer', typeof setTimeout)
      api.marks.set('promise', typeof Promise)
      api.marks.set('fetch', typeof fetch)
      api.marks.set('r', api.random())
    })
    mod.on('action:rand', () => Math.random())
    mod.on('action:newdate', () => new Date())
  `)
  const r = box.run('action:look', {}, empty(), seeded(7))
  assert.ok(r.ok)
  assert.deepEqual(r.state.marks, { date: 'undefined', eval: 'undefined', timer: 'undefined', promise: 'undefined', fetch: 'undefined', r: seeded(7)() })
  const rand = box.run('action:rand', {}, empty(), seeded(7))
  assert.ok(!rand.ok && rand.error.kind === 'throw' && /Math\.random запрещено/.test(rand.error.message))
  const d = box.run('action:newdate', {}, empty(), seeded(7))
  assert.ok(!d.ok && d.error.kind === 'throw' && /Date/.test(d.error.message))
  box.dispose()
  // подменить Math.random у себя нельзя: свойство закрыто (в строгом режиме — ошибка, в обычном — без следа)
  await assert.rejects(ModSandbox.create('patch', `'use strict'; Math.random = () => 0.5`), /read-only|not writable/)
  const quiet = await ModSandbox.create('patch2', `Math.random = () => 0.5; mod.on('action:r', () => Math.random())`)
  const q = quiet.run('action:r', {}, empty(), seeded(1))
  assert.ok(!q.ok && /Math\.random запрещено/.test(q.error.message))
  quiet.dispose()
})

test('api.random() — это shelterRng убежища: тот же ряд, что у игры', async () => {
  const box = await ModSandbox.create('rng', `mod.on('action:roll', (ev, api) => { api.data = [api.random(), api.random(), api.random()] })`)
  const a = { rng: 99 } as Shelter
  const r = box.run('action:roll', {}, empty(), shelterRng(a))
  const b = { rng: 99 } as Shelter
  const g = shelterRng(b)
  assert.ok(r.ok)
  assert.deepEqual(r.state.data, [g(), g(), g()])
  assert.equal(a.rng, b.rng) // зерно убежища сдвинулось так же
  box.dispose()
})

test('бесконечный цикл прерывается понятной ошибкой, мод помечается сломанным', async () => {
  const box = await ModSandbox.create('loop', `mod.on('action:spin', () => { for (;;) {} }); mod.on('action:ok', () => {})`)
  const t = performance.now()
  const r = box.run('action:spin', {}, empty(), noRng)
  const ms = performance.now() - t
  assert.ok(!r.ok && r.error.kind === 'time', JSON.stringify(r))
  assert.match(r.error.message, /слишком долго/)
  assert.ok(ms < 100, `прерван за ${ms.toFixed(1)} мс`)
  const again = box.run('action:ok', {}, empty(), noRng)
  assert.ok(!again.ok && again.error.kind === 'broken')
  box.dispose()
  // бесконечный цикл при загрузке мода тоже прерывается
  await assert.rejects(ModSandbox.create('loop2', `while (true) {}`), /слишком долго/)
})

test('превышение памяти и стека — понятная ошибка', async () => {
  const big = await ModSandbox.create('mem', `mod.on('action:eat', () => { const a = new Array(4e6).fill(0); return a.length })`)
  const r = big.run('action:eat', {}, empty(), noRng)
  assert.ok(!r.ok && r.error.kind === 'memory', JSON.stringify(r))
  assert.match(r.error.message, /16 МБ/)
  big.dispose()
  // память набирается понемногу за много вызовов — упирается в потолок памяти wasm мода
  // (предел самого QuickJS в этой сборке видит только одну аллокацию: так 122 МБ проходили при пределе 16)
  const slow = await ModSandbox.create('mem2', `const keep = []; mod.on('action:eat', () => { for (let i = 0; i < 4; i++) keep.push(new Array(1e5).fill(i)) })`)
  let res
  let calls = 0
  while ((res = slow.run('action:eat', {}, empty(), noRng)).ok && calls < 100) calls++
  assert.ok(!res.ok && res.error.kind === 'memory', JSON.stringify(res))
  assert.ok(calls > 0 && calls < 20, `упёрся после ${calls} вызовов`)
  slow.dispose()
  const str = await ModSandbox.create('mem3', `const keep = []; mod.on('action:eat', () => { for (let i = 0; i < 100; i++) keep.push('y'.repeat(1e6) + i) })`)
  const sr = str.run('action:eat', {}, empty(), noRng)
  assert.ok(!sr.ok && sr.error.kind === 'memory', JSON.stringify(sr))
  str.dispose()
  const rec = await ModSandbox.create('stack', `mod.on('action:deep', () => { const f = (n) => f(n + 1) + 1; f(0) })`)
  const s = rec.run('action:deep', {}, empty(), noRng)
  assert.ok(!s.ok && s.error.kind === 'memory', JSON.stringify(s))
  rec.dispose()
  // типизированных массивов нет: их буферы обходили предел памяти
  const ta = await ModSandbox.create('ta', `mod.on('action:x', (ev, api) => { api.marks.set('t', typeof Float64Array + typeof ArrayBuffer) })`)
  const tr = ta.run('action:x', {}, empty(), noRng)
  assert.ok(tr.ok && tr.state.marks.t === 'undefinedundefined')
  ta.dispose()
})

test('наружу — только проверенное состояние; хранилище мода до 16 КБ', async () => {
  const box = await ModSandbox.create('bad', `
    mod.on('action:fat', (ev, api) => { api.data = 'x'.repeat(17000) })
    mod.on('action:float', (ev, api) => { api.storage.add('res_logs', 0.5) })
  `)
  const fat = box.run('action:fat', {}, empty(), noRng)
  assert.ok(!fat.ok && fat.error.kind === 'bad-result' && /16384/.test(fat.error.message))
  const fl = box.run('action:float', {}, empty(), noRng)
  assert.ok(!fl.ok && fl.error.kind === 'throw' && /целое/.test(fl.error.message))
  box.dispose()
})

test('детерминизм: 1000 вызовов с одним зерном дают один итог (и тот же, что в браузере)', async () => {
  const a = await runProbe(12345, 1000)
  const b = await runProbe(12345, 1000)
  const c = await runProbe(54321, 1000)
  assert.equal(a.hash, b.hash)
  assert.deepEqual(a.state, b.state)
  assert.notEqual(a.hash, c.hash)
  assert.equal(a.hash, BROWSER_HASH)
})
