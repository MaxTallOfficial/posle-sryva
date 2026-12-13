// Сытость в убежище (design/ТЗ — голод в убежище.md, §5): плашка ниже 50, «Поесть» (V), уведомление при переходе
// через 30, подсказка на шаге 2 обучения. foodMeter — та же полоса в «Сборах» и окне героя.
import { play } from '../audio';
import { MAX_FOOD, hasFlag } from '../sim/index.ts';
import type { Opened } from '../saveStore';
import type { GainHud } from './gain';
import { ui } from './hudIcons';
import { HUNGER_LOW, HUNGER_SHOW, hungerCross, nextMeal } from './hungerRule';
import './theme.css';
import './hunger.css';

export const HT = {
  eat: 'Поесть',
  eatItem: 'Съесть',
  hungry: 'Вы голодны',
  warn: 'Вы проголодались: руки работают медленнее',
  food: 'Сытость',
};

export const foodLabel = (food: number) => `${HT.food} ${Math.ceil(food)} из ${MAX_FOOD}`;

/** значок еды и сегментная полоса; ниже 30 — красная */
export function foodMeter(food: number, size = 28): string {
  const p = food > 0 ? Math.max(4, Math.round((food / MAX_FOOD) * 100)) : 0;
  return `<span class="fm${food < HUNGER_LOW ? ' low' : ''}" style="--p:${p}%">${ui('food', size)}<i class="fm-bar"></i></span>`;
}

/** Плашка на дворе. Лежит в .hh: окна, стройка, гости и вылазка прячут её вместе с ним. */
export function createHunger(layer: HTMLElement, save: Opened, gain: GainHud): { update(): void } {
  const plate = document.createElement('button');
  plate.type = 'button';
  plate.className = 'hg';
  plate.hidden = true;
  layer.querySelector('.hh')!.append(plate);
  let armed = save.shelter.food >= HUNGER_LOW;
  let drawn = '';

  const eat = () => {
    // звук еды даёт само действие (sound.ts)
    if (nextMeal(save.shelter)) save.act({ t: 'home_eat' });
    else void play('ui_deny');
  };
  plate.onclick = (e) => {
    eat();
    if (e.detail) plate.blur(); // пробел — «камера к герою», а не повтор кнопки
  };
  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyV' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    // не видна (сыт, окно, стройка, гости, вылазка — там V своя) — клавиша не наша
    if (!plate.getClientRects().length || document.body.classList.contains('mn-open')) return;
    if (document.querySelector('.hp-back:not([hidden])') || (e.target as HTMLElement | null)?.closest?.('input, textarea')) return;
    eat();
  });

  return {
    update() {
      const s = save.shelter;
      const cross = hungerCross(armed, s.food);
      armed = cross.armed;
      if (cross.notify) gain.say(HT.warn, 'ui:food', 'hunger');
      const show = s.food < HUNGER_SHOW;
      // «первый раз»: банки из ящика получены, идёт обучение — зовём нажать
      const hint = show && s.base.tutorial && hasFlag(s, 'toolbox') && !!nextMeal(s);
      const key = show ? `${Math.ceil(s.food)}|${s.food < HUNGER_LOW}|${hint}` : '';
      if (key === drawn) return;
      drawn = key;
      plate.hidden = !show;
      if (!show) return;
      plate.classList.toggle('hint', hint);
      plate.innerHTML = `${foodMeter(s.food)}<span>${HT.eat}</span><kbd>V</kbd>`;
      plate.setAttribute('aria-label', `${HT.eat}. ${foodLabel(s.food)}`);
    },
  };
}
