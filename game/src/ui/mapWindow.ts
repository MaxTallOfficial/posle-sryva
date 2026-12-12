// Карта «Окраина», Интерфейс 2.0: ui-lab/ui2 C_map_art_b (ПК — C_map_pc). Местность — картинка
// public/ui/map_outskirts.webp, метки и подписи — по координатам доски. Открыта только Свалка техники.
import { ENEMIES } from '../sim/index.ts';
import { PLACE, art, esc, header, nameOf, sortieShell, type SortieWinDeps } from './sortieKit';

const MT = {
  title: 'Полигон',
  zone: '› Окраина',
  home: 'Убежище',
  threat: 'Угроза низкая',
  threatAria: 'Угроза 1 из 5',
  loot: 'Добыча',
  machines: 'Машины',
  go: 'Собраться',
  closed: 'Пока закрыто',
};

/** x, y — пиксели доски 844×390; картинка на ней — left −52, top 16, 664×374 */
const PLACES: { id: string; name: string; x: number; y: number }[] = [
  { id: 'home', name: MT.home, x: 62, y: 288 },
  { id: 'forest', name: 'Лесополоса', x: 70, y: 148 },
  { id: 'dump', name: PLACE, x: 193, y: 159 },
  { id: 'village', name: 'Заброшенный посёлок', x: 371, y: 222 },
  { id: 'substation', name: 'Старая подстанция', x: 319, y: 92 },
  { id: 'quarry', name: 'Угольный разрез', x: 484, y: 125 },
  { id: 'bunker', name: 'Бункер', x: 180, y: 63 },
];
/** что чаще всего лежит на свалке (sim/loot: остовы) */
const DUMP_LOOT = ['res_scrap_iron', 'res_scrap_copper', 'res_wire'];

const HOME = '<svg width="24" height="24" viewBox="0 0 28 28" aria-hidden="true"><path d="M.7.7h26.6v26.6H.7z" fill="#E8F23C" stroke="#06090D" stroke-width="1.4"/><path d="M5 16l9-8 9 8v8H5z" fill="#0A0E13"/><path d="M12 18h4v6h-4z" fill="#E8F23C"/></svg>';
const SKULL = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.4C4.500 1.4 2.200 3.800 2.200 6.900c0 1.900.9 3.200 2.200 4V14h7.200v-3.100c1.300-.8 2.200-2.1 2.200-4 0-3.100-2.300-5.500-5.800-5.500z" fill="currentColor"/><circle cx="5.900" cy="7.300" r="1.600" fill="#111821"/><circle cx="10.100" cy="7.300" r="1.600" fill="#111821"/></svg>';
const MOWER = '<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><g stroke="#06090D" stroke-width="1.2" stroke-linejoin="round"><path d="M9 15V5h14v10" fill="none" stroke-width="2.6"/><path d="M11 6h10v7H11z" fill="#1A222C"/><path d="M4 15h24l-2 9H6z" fill="#C9D1D9"/><path d="M6 24h20v3H6z" fill="#6B7580"/><circle cx="8" cy="26" r="3.2" fill="#2B3138"/><circle cx="24" cy="26" r="3.2" fill="#2B3138"/></g><circle cx="14" cy="9.6" r="1.4" fill="#FF2E4D"/><circle cx="18" cy="9.6" r="1.4" fill="#FF2E4D"/><path d="M6.500 17h18" stroke="#F4F7FA" stroke-width="1.2"/></svg>';

export interface MapDeps extends SortieWinDeps {
  /** «Собраться»: открыть сборы */
  go(): void;
}

export interface MapWindow {
  open(): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createMapWindow(d: MapDeps): MapWindow {
  let picked = 'dump';
  const shell = sortieShell('so-map', MT.title, () => shell.hide());

  function card(): string {
    const p = PLACES.find((x) => x.id === picked)!;
    if (picked !== 'dump') return `<h2>${esc(p.name)}</h2><p class="mp-closed">${MT.closed}</p>`;
    const loot = DUMP_LOOT.map((id) => `<span>${art(d, id, 44)}<em>${esc(nameOf(id))}</em></span>`).join('');
    return `<h2>${esc(p.name)}</h2>
      <div class="mp-threat"><span>${MT.threat}</span><span class="mp-skulls" role="img" aria-label="${MT.threatAria}">${[0, 1, 2, 3, 4].map((i) => `<i${i ? '' : ' class="on"'}>${SKULL}</i>`).join('')}</span></div>
      <div class="mp-loot"><h3>${MT.loot}</h3><div>${loot}</div></div>
      <div class="mp-foes"><h3>${MT.machines}</h3><div><span>${MOWER}<em>${esc(ENEMIES.mower.name)}</em></span></div></div>
      <button type="button" class="sw-go" data-act="go">${MT.go}</button>`;
  }

  const marker = (p: (typeof PLACES)[number]) =>
    `<button type="button" class="mp-mark" data-place="${p.id}" aria-label="${esc(p.name)}"${p.id === picked ? ' aria-current="true"' : ''}
      style="left:${(((p.x + 52) / 664) * 100).toFixed(2)}%;top:${(((p.y - 16) / 374) * 100).toFixed(2)}%">
      ${p.id === 'home' ? HOME : '<i class="mp-dot"></i>'}<span>${esc(p.name)}</span></button>`;

  function render() {
    shell.box.innerHTML = `
      <div class="mp-area"><div class="mp-world">
        <img src="${import.meta.env.BASE_URL}ui/map_outskirts.webp" alt="" draggable="false">
        ${PLACES.map(marker).join('')}
      </div></div>
      ${header({ title: MT.title, sub: MT.zone, back: true, close: true, credits: d.save.shelter.credits })}
      <aside class="mp-card">${card()}</aside>`;
  }

  shell.box.addEventListener('click', (e) => {
    const el = (e.target as HTMLElement).closest<HTMLElement>('[data-act],[data-place]');
    if (!el) return;
    const { act, place } = el.dataset;
    if (place === 'home' || act === 'back' || act === 'close') shell.hide();
    else if (place) {
      picked = place;
      render();
    } else if (act === 'go') {
      shell.hide();
      d.go();
    }
  });

  return {
    open() {
      picked = 'dump';
      shell.show();
      render();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
  };
}
