// Полоска «Что посадить»: ui-lab/ui2 C_s_beds. Культуры — из реестра (CROPS), семена — со склада.
// Семена одной культуры — без полоски, сажаем сразу. Культуры без семян стоят после доступных, серыми.
import { CROPS, ITEM_NAME, TUTORIAL_GROW_MS, type CropId, type ResourceId } from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { duration } from '../strings';
import { silhouette } from './itemArt';
import { bindScale } from './winScale';
import './theme.css';
import './seedPicker.css';

// тексты — из макета
const ST = {
  title: 'Что посадить',
  close: 'Закрыть',
  plant: (name: string) => `Посадить: ${name}`,
  grows: (time: string, n: number) => `Растёт ${time} · урожай: ${n}`,
  seeds: (n: number) => `Семян: ${n}`,
  none: 'Нет семян',
  where: 'Где взять?',
};

export interface SeedPickerDeps {
  save: Opened;
  icon(id: string): string | undefined;
  /** посадить выбранное: подойти к грядке и сделать {t:'plant'} */
  plant(id: string, crop: CropId): void;
  /** «Где взять?» у культуры без семян; нет — кнопки нет */
  where?(seed: ResourceId): void;
  /** куда вставить полоску; по умолчанию body */
  layer?: HTMLElement;
}

export interface SeedPicker {
  /** показать полоску для грядки; семена только одной культуры — сразу plant() */
  open(plotId: string): void;
  close(): void;
  readonly isOpen: boolean;
}

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

const CLOSE = '<svg width="16" height="16" viewBox="0 0 32 32" aria-hidden="true"><path d="M7 9.4L9.4 7 16 13.6 22.6 7 25 9.4 18.4 16l6.6 6.6-2.4 2.4-6.6-6.6L9.4 25 7 22.6l6.6-6.6z" fill="#DCE4EC"/></svg>';

export function createSeedPicker(d: SeedPickerDeps): SeedPicker {
  const back = document.createElement('div');
  back.className = 'sp-back';
  back.hidden = true;
  (d.layer ?? document.body).append(back);
  bindScale(back);
  let bed = '';

  const owned = (crop: CropId) => d.save.shelter.storage.count(CROPS[crop].seed);
  /** культура зовётся по урожаю: «Картофель», «Ромашка» */
  const yieldId = (crop: CropId) => Object.keys(CROPS[crop].yield)[0] as ResourceId;

  function card(crop: CropId): string {
    const c = CROPS[crop];
    const id = yieldId(crop);
    const name = esc(ITEM_NAME[id] ?? id);
    const n = owned(crop);
    const src = d.icon(id);
    const pic = src ? `<img src="${esc(src)}" alt="">` : silhouette(id, 56);
    const time = duration(d.save.shelter.base.tutorial ? TUTORIAL_GROW_MS : c.ms);
    const gives = Object.values(c.yield).reduce<number>((a, b) => a + (b ?? 0), 0);
    const text = `<span class="sp-text"><b>${name}</b><span>${esc(ST.grows(time, gives))}</span><span>${esc(n ? ST.seeds(n) : ST.none)}</span></span>`;
    if (n) return `<button type="button" class="sp-card" data-crop="${esc(crop)}" aria-label="${esc(ST.plant(ITEM_NAME[id] ?? id))}">${pic}${text}</button>`;
    const where = d.where ? `<button type="button" class="sp-where" data-where="${esc(c.seed)}">${ST.where}</button>` : '';
    return `<div class="sp-card none">${pic}${text}${where}</div>`;
  }

  function open(plotId: string) {
    const all = Object.keys(CROPS) as CropId[];
    const have = all.filter((c) => owned(c) > 0);
    if (have.length === 1) {
      close();
      d.plant(plotId, have[0]);
      return;
    }
    bed = plotId;
    const list = [...have, ...all.filter((c) => !have.includes(c))];
    back.innerHTML = `<div class="sp"><section class="sp-strip" role="dialog" aria-label="${ST.title}" style="--n:${list.length}">
      <header class="sp-head"><h2>${ST.title}</h2><button type="button" class="sp-close" aria-label="${ST.close}">${CLOSE}</button></header>
      <div class="sp-row">${list.map(card).join('')}</div>
    </section></div>`;
    back.hidden = false;
  }

  function close() {
    back.hidden = true;
    back.innerHTML = '';
  }

  // касания полоски не должны доходить до камеры и героя
  back.addEventListener('pointerdown', (e) => e.stopPropagation());
  back.addEventListener('click', (e) => {
    const t = e.target as HTMLElement;
    const pick = t.closest<HTMLElement>('[data-crop]');
    const where = t.closest<HTMLElement>('[data-where]');
    if (pick) {
      close();
      d.plant(bed, pick.dataset.crop as CropId);
    } else if (where) {
      close();
      d.where?.(where.dataset.where as ResourceId);
    } else if (t.closest('.sp-close') || !t.closest('.sp-strip')) close();
  });
  // мышью полоса листается колесом: прокрутка спрятана
  back.addEventListener('wheel', (e) => {
    e.preventDefault();
    e.stopPropagation();
    const row = back.querySelector('.sp-row');
    if (row) row.scrollLeft += e.deltaX || e.deltaY;
  }, { passive: false });
  window.addEventListener('keydown', (e) => {
    if (back.hidden || e.code !== 'Escape') return;
    e.stopImmediatePropagation();
    e.preventDefault();
    close();
  }, true);

  return {
    open,
    close,
    get isOpen() {
      return !back.hidden;
    },
  };
}
