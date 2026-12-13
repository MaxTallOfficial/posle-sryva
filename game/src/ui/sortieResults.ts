// «Итоги» и «Герой пал», Интерфейс 2.0: ui-lab/ui2 C_s_results, C_s_fallen.
// Вход — SortieDeps.onResult: что легло на склад, погиб ли, ушёл ли через меню.
import type { Yield } from '../sim/index.ts';
import { ui } from './hudIcons';
import {
  PLACE, art, cells, esc, header, nameOf, sortieShell, stacks, watchRows, wornDown, type SortieWinDeps,
} from './sortieKit';
import { goVisit } from './workerKit';

const RT = {
  title: 'Итоги',
  loot: 'Добыча уже на складе',
  none: 'Пусто',
  again: 'Собраться снова',
  home: 'В убежище',
  post: 'Поставить работника',
  fallen: 'Герой пал',
  body: 'Рюкзак остался на месте гибели',
  emptyBag: 'Рюкзак был пуст',
  /** два предложения: на ПК каждое своей строкой */
  back: (place: string) => [`Вернись за ним: Полигон → ${place}.`, 'Погибнешь снова — пропадёт'],
  wear: 'Прочность снизилась',
  kept: 'Оружие и броня на тебе',
  own: 'Свалка теперь своя. Здесь можно ставить работников',
};

export interface SortieResult { items: Yield; dead: boolean; quit?: boolean }

export interface ResultsDeps extends SortieWinDeps {
  /** «Собраться снова»; нет — кнопки нет */
  again?(): void;
  /** «Поставить работника» после зачистки: открыть мирную поездку на Свалку; нет — кнопки нет */
  visit?(): void;
  place?: string;
}

export interface SortieResults {
  /** by — кто добил («Добила косилка»); quit — ушёл через меню, показывать нечего */
  show(r: SortieResult, by?: string): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createSortieResults(d: ResultsDeps): SortieResults {
  const shell = sortieShell('so-results', RT.title, () => shell.hide());
  const place = d.place ?? PLACE;
  // после зачистки главная кнопка — поставить работника, «В убежище» уходит во вторые
  const home = () => (own && d.visit
    ? `<button type="button" class="sw-go" data-act="visit">${RT.post}</button><button type="button" class="sw-no" data-act="close">${RT.home}</button>`
    : `<button type="button" class="sw-go" data-act="close">${RT.home}</button>`);
  // строка про зачистку — один раз, в итогах той вылазки, где флаг появился
  let was = !!d.save.shelter.cleared.junkyard;
  let own = '';

  function results(items: Yield): string {
    const list = stacks(items);
    return `${header({ title: RT.title, sub: place, credits: d.save.shelter.credits })}
      <div class="so-body so-cols">
        <section class="so-panel">
          <h2 class="so-title">${RT.loot}</h2>
          ${list.length ? `<div class="so-rows"><div class="so-grid so-loot-got">${cells(d, list, 10, 64, 48)}</div></div>` : `<p class="so-none">${RT.none}</p>`}
          ${own}
        </section>
        <section class="so-side so-free">
          ${d.again ? `<button type="button" class="sw-no" data-act="again">${RT.again}</button>` : ''}
          ${home()}
        </section>
      </div>`;
  }

  function fallen(by?: string): string {
    const list = stacks(d.save.shelter.body ?? {});
    const worn = wornDown(d.save.shelter).map((w) => {
      const text = w.from === undefined ? `${w.left} из ${w.max}` : `${w.from} → ${w.left}`;
      const say = w.from === undefined ? `Прочность: ${w.left} из ${w.max}` : `Прочность: было ${w.from}, стало ${w.left}`;
      return `<li>${art(d, w.id, 40)}<span>${esc(nameOf(w.id))}</span><b class="m" aria-label="${say}">${text}</b></li>`;
    }).join('');
    return `${header({ title: RT.fallen, sub: by })}
      <div class="so-body so-cols">
        <section class="so-panel">
          <h2 class="so-title">${ui('bag', 22)}${list.length ? RT.body : RT.emptyBag}</h2>
          ${list.length ? `<div class="so-rows"><div class="so-grid so-body-bag">${cells(d, list, 8, 64, 48)}</div></div><p class="so-foot">${RT.back(place).map((t) => `<span>${esc(t)}</span>`).join(' ')}</p>` : ''}
        </section>
        <section class="so-panel so-side">
          ${worn ? `<h2>${RT.wear}</h2><ul class="so-wear">${worn}</ul>` : ''}
          <p class="so-kept">${RT.kept}</p>
          ${own}
          ${home()}
        </section>
      </div>`;
  }

  shell.box.addEventListener('click', (e) => {
    const act = (e.target as HTMLElement).closest<HTMLElement>('[data-act]')?.dataset.act;
    if (act === 'close') shell.hide();
    else if (act === 'visit' && d.visit) goVisit(d.save, () => {
      shell.hide();
      d.visit!();
    });
    else if (act === 'again') {
      shell.hide();
      d.again?.();
    }
  });

  return {
    show(r, by) {
      if (r.quit && !r.dead) return;
      const cleared = !!d.save.shelter.cleared.junkyard;
      own = cleared && !was ? `<p class="so-own" role="status">${RT.own}</p>` : '';
      was = cleared;
      shell.box.classList.toggle('so-fallen', r.dead);
      shell.box.setAttribute('aria-label', r.dead ? RT.fallen : RT.title);
      shell.box.innerHTML = r.dead ? fallen(by) : results(r.items);
      watchRows(shell.box);
      shell.show();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
  };
}
