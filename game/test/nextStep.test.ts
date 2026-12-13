// «Что делать дальше»: у каждой цели обучения и каждого поручения есть что сказать и где это.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { STEPS, TASKS, makeShelter } from '../src/sim/index.ts'
import { GOAL_TEXT, TASK_WHERE, nextStep } from '../src/ui/nextStep.ts'

test('у каждой цели обучения есть дело и место', () => {
  for (const step of STEPS) {
    assert.equal(GOAL_TEXT[step.id]?.length, step.goals.length, step.id)
    const s = makeShelter(1)
    s.progress.step = STEPS.indexOf(step)
    const n = nextStep(s)!
    assert.ok(n.title && n.where, `${step.id}: ${n.title} / ${n.where}`)
  }
})

test('после обучения — первое невыполненное поручение, без поручений карточки нет', () => {
  for (const [tpl, def] of Object.entries(TASKS)) assert.ok(TASK_WHERE[def.deed], tpl)
  const s = makeShelter(1)
  s.progress.step = STEPS.length
  assert.equal(nextStep(s), null)
  s.tasks.slots.push({ tpl: 't_chop', need: 3, done: 3, at: 1 }, { tpl: 't_stone', need: 20, done: 5, at: 2 })
  const n = nextStep(s)!
  assert.equal(n.title, TASKS.t_stone.title)
  assert.equal(n.count, '5 из 20')
})
