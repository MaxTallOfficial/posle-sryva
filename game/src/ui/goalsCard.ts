// Счёт в панели целей словами: разметку карточки строит tutorialScene, здесь только подпись под названием цели
import { STEPS } from '../sim/tutorial';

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

new MutationObserver((list) => {
  for (const { target } of list) if (target instanceof Element && target.classList.contains('tt-card')) wordGoals(target);
}).observe(document.body, { childList: true, subtree: true });
