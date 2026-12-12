// Счёт в панели целей словами: разметку карточки строит tutorialScene, здесь только подпись под названием цели
import { STEPS, currentStep } from '../sim/tutorial';
import type { Shelter } from '../sim/index.ts';

const GOALS = {
  gathered: (have: string, need: string) => `Собрано ${have} из ${need}`,
  count: (have: string, need: string) => `${have} из ${need}`,
};

const GATHER = new Set(STEPS.flatMap((s) => s.goals.filter((g) => g.target?.kind === 'node').map((g) => g.text)));
const words = (text: string, have: string, need: string) => (GATHER.has(text) ? GOALS.gathered : GOALS.count)(have, need);

function wordGoals(card: Element) {
  for (const li of card.querySelectorAll('li')) {
    const b = li.querySelector('b')!;
    const m = /^(\d+) \/ (\d+)$/.exec(b.textContent ?? '');
    if (!m) continue;
    b.textContent = words(li.querySelector('span')!.textContent ?? '', m[1], m[2]);
  }
}

/** Карточку перерисовывают только по закрытии всего шага: счёт и галочки открытой карточки обновляем отсюда. */
export function watchGoals(shelter: () => Shelter): void {
  setInterval(() => {
    const card = document.querySelector('.tt-card:not([hidden])');
    const step = card && currentStep(shelter());
    if (!step) return;
    for (const li of card.querySelectorAll('li')) {
      const text = li.querySelector('span')!.textContent ?? '';
      const goal = step.goals.find((g) => g.text === text);
      if (!goal) continue;
      const have = Math.min(goal.have(shelter()), goal.need);
      const done = have >= goal.need;
      const value = done ? '✓' : words(text, String(have), String(goal.need));
      const b = li.querySelector('b')!;
      li.classList.toggle('ok', done);
      if (b.textContent !== value) b.textContent = value;
    }
  }, 250);
}

new MutationObserver((list) => {
  for (const { target } of list) if (target instanceof Element && target.classList.contains('tt-card')) wordGoals(target);
}).observe(document.body, { childList: true, subtree: true });
