// Страница-проба sandbox.html (только для dev-сервера): считает ту же пробу, что тесты в Node.
import { ModSandbox } from './index.ts'
import { BIRCH_MOD, runProbe } from './probe.ts'

const out = document.getElementById('out')!
const lines: string[] = []
const say = (s: string) => { lines.push(s); out.textContent = lines.join('\n') }

async function main() {
  const t0 = performance.now()
  const first = await ModSandbox.create('birch10', BIRCH_MOD)
  say(`первая песочница (загрузка и компиляция wasm): ${(performance.now() - t0).toFixed(1)} мс`)
  first.dispose()
  const a = await runProbe(12345, 1000)
  const b = await runProbe(12345, 1000)
  say(`отпечаток: ${a.hash} (повтор: ${b.hash})`)
  say(`отмен: ${a.cancels}; итог: ${JSON.stringify(a.state)}`)
  say(`создание песочницы: ${b.createMs.toFixed(2)} мс; вызов крючка: ${b.callUs.toFixed(1)} мкс`)
  const loop = await ModSandbox.create('loop', `mod.on('action:spin', () => { for (;;) {} })`)
  const t1 = performance.now()
  const r = loop.run('action:spin', {}, { storage: {}, credits: 0, marks: {}, data: null }, () => 0)
  say(`бесконечный цикл: ${r.ok ? 'НЕ прерван' : r.error.message} за ${(performance.now() - t1).toFixed(1)} мс`)
  ;(window as unknown as { probe: unknown }).probe = { hash: a.hash, cancels: a.cancels, state: a.state, createMs: b.createMs, callUs: b.callUs }
}
main().catch((e) => say('ошибка: ' + (e as Error).stack))
