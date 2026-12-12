// Меню (кнопка ☰): размытый слой поверх мира (макет A2), из него — настройки и окно «Управление»
// с клавишами ПК и жестами телефона: тот же экран на весь размер, что у настроек (Интерфейс 2.0).

import { device } from '../device';
import { RESOURCES } from '../sim';
import { bindScale } from './winScale';
import './theme.css';
import './menu.css';

//   — неразрывный пробел после коротких предлогов (гайд «Голос игры», § 5).
type Row = [keys: string[], what: string];
interface Group { title: string; rows: Row[] }

const MOVE: Group = {
  title: 'Ходьба и камера',
  rows: [
    [['W', 'A', 'S', 'D'], 'Идти'],
    [['←', '↑', '↓', '→'], 'Идти'],
    [['Клик по земле'], 'Идти'],
    [['Перетаскивание'], 'Двигать камеру'],
    [['Колесо мыши'], 'Приблизить или отдалить'],
    [['Пробел'], 'Вернуть камеру к герою'],
    [['Двойной клик'], 'Вернуть камеру к герою'],
  ],
};
const ACT: Group = {
  title: 'Действия',
  rows: [
    [['Клик по вещи'], 'Подойти и взаимодействовать'],
    [['E'], 'Взаимодействовать с ближайшей вещью'],
    [['I'], 'Открыть или закрыть склад'],
    [['Клик при работе'], 'Поставить в очередь, до 3 вещей'],
    [['Esc'], 'Закрыть окно'],
  ],
};
const BUILD: Group = {
  title: 'Стройка',
  rows: [
    [['G'], 'Войти в стройку'],
    [['R'], 'Повернуть постройку'],
    [['Долгий клик'], 'Перенести постройку'],
    [['Esc'], 'Выйти из стройки'],
  ],
};
const CRAFT: Group = {
  title: 'Окно постройки',
  rows: [
    [['1–9'], 'Выбрать рецепт'],
    [['Enter'], 'Сделать'],
    [['Q', 'E'], 'Листать вкладки'],
    [['R'], 'Улучшить'],
  ],
};
/** клавиши — из ui/stashWindow.ts */
const STASH: Group = {
  title: 'Окно ящика',
  rows: [
    [['F'], 'Взять всё из ящика'],
    [['R'], 'Положить всё в ящик'],
    [['Shift + клик'], 'Переложить всю стопку'],
    [['Ctrl + клик'], 'Переложить половину'],
  ],
};
/** клавиши — из sortieScene.ts и ui/sortieHud.ts; названия действий — как на кнопках вылазки */
const SORTIE: Group = {
  title: 'Вылазка',
  rows: [
    [['Пробел', 'J'], 'Атаковать'],
    [['Клик'], 'Атаковать в сторону курсора'],
    [['Q'], 'Сменить оружие'],
    [['3'], 'Бинт'],
    [['4'], 'Аптечка'],
    [['5'], RESOURCES.med_tonic.name],
    [['C'], 'Пригнуться'],
    [['V'], 'Поесть'],
    [['R'], 'Починить снаряжение'],
    [['Tab'], 'Открыть или закрыть рюкзак'],
    [['Esc'], 'Меню вылазки'],
  ],
};
const T_MOVE: Group = {
  title: 'Ходьба и камера',
  rows: [
    [['Палец слева'], 'Вести героя'],
    [['Тап по земле'], 'Идти'],
    [['Палец справа'], 'Двигать камеру'],
    [['Два пальца'], 'Приблизить или отдалить'],
    [['Двойной тап'], 'Вернуть камеру к герою'],
  ],
};
const T_ACT: Group = {
  title: 'Действия',
  rows: [
    [['Тап по вещи'], 'Подойти и взаимодействовать'],
    [['Тап при работе'], 'Поставить в очередь, до 3 вещей'],
    [['Повторный тап'], 'Убрать вещь из очереди'],
  ],
};
const T_BUILD: Group = {
  title: 'Стройка',
  rows: [
    [['«Строить»'], 'Войти в стройку'],
    [['Долгий тап'], 'Перенести постройку'],
    [['Кнопка ↻'], 'Повернуть постройку'],
  ],
};

const group = (g: Group) => `<section class="hp-group"><h2>${g.title}</h2><ul>${g.rows
  .map(([keys, what]) => `<li><span class="hp-keys">${keys.map((k) => `<kbd${k.length > 3 ? ' class="w"' : ''}>${k}</kbd>`).join('')}</span><span>${what}</span></li>`)
  .join('')}</ul></section>`;

// значки пунктов — из макета C_home_menu
const svg = (body: string, size = 24) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
const ICON_GEAR = svg('<circle cx="12" cy="12" r="6.5" fill="none" stroke="#8FB4FF" stroke-width="3.5"/><path d="M12 1.5v4M12 18.5v4M1.5 12h4M18.5 12h4M4.6 4.6l2.8 2.8M16.6 16.6l2.8 2.8M19.4 4.6l-2.8 2.8M7.4 16.6l-2.8 2.8" stroke="#8FB4FF" stroke-width="2.6"/>');
const ICON_PAD = svg('<path d="M7 6h10a6 6 0 0 1 5 9.3c-1.2 2.1-3.7 2.5-5.3.7L15 14H9l-1.7 2c-1.6 1.8-4.1 1.4-5.3-.7A6 6 0 0 1 7 6z" fill="#FFC24D"/><path d="M7 8.5v4M5 10.5h4" stroke="#0A0E13" stroke-width="1.6"/><circle cx="16" cy="9.5" r="1.3" fill="#0A0E13"/><circle cx="18.3" cy="11.8" r="1.3" fill="#0A0E13"/>');
const ICON_FULL = svg('<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" fill="none" stroke="#DCE4EC" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>');
const ICON_X = svg('<path d="M5.25 7.05L7.05 5.25 12 10.2l4.95-4.95 1.8 1.8L13.8 12l4.95 4.95-1.8 1.8L12 13.8l-4.95 4.95-1.8-1.8L10.2 12z" fill="#DCE4EC"/>', 20);
const kbd = (k: string) => `<kbd>${k}</kbd>`;

// тексты меню черновые — вычитывает копирайтер
const MN = { back: 'Назад в меню', x: 'Закрыть', close: 'Закрыть меню', settings: 'Настройки', keys: 'Управление', full: 'Во весь экран', pick: 'выбрать', open: 'открыть', shut: 'закрыть' };

/** Меню «≡» (макет A2): размытый слой поверх мира, пункты — значок и текст без рамок; на ПК по центру, Esc открывает и закрывает */
export function createMenu(root: HTMLElement, _anchor: () => HTMLElement | null, extra: { settings?: () => void } = {}) {
  const menu = document.createElement('div');
  menu.className = 'mn-layer mn';
  menu.hidden = true;
  const canFull = !!document.documentElement.requestFullscreen;
  const items = [
    extra.settings ? `<button type="button" data-act="settings">${ICON_GEAR}<span>${MN.settings}</span></button>` : '',
    `<button type="button" data-act="keys">${ICON_PAD}<span>${MN.keys}</span></button>`,
    canFull ? `<button type="button" data-act="full">${ICON_FULL}<span>${MN.full}</span></button>` : '',
  ].filter(Boolean);
  menu.innerHTML = `
    <button type="button" class="mn-x" data-act="close" aria-label="${MN.close}">${ICON_X}${kbd('Esc')}</button>
    <nav class="mn-list">${items.join('')}</nav>
    <footer class="mn-keys">${kbd('↑')}${kbd('↓')}<span>${MN.pick}</span>${kbd('Enter')}<span>${MN.open}</span>${kbd('Esc')}<span>${MN.shut}</span></footer>`;
  menu.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === menu) hideMenu();
  });
  const showMenu = () => {
    menu.hidden = false;
    document.body.classList.add('mn-open');
    // на ПК фокус на первом пункте: стрелки и Enter сразу работают
    if (!device.touch) menu.querySelector<HTMLElement>('.mn-list button')?.focus();
  };
  const hideMenu = () => {
    menu.hidden = true;
    document.body.classList.remove('mn-open');
  };

  // ---------- окно «Управление»: только то, чем играют сейчас (device.ts) ----------
  // .hp-back — по нему main.ts понимает, что открыто окно
  const pop = document.createElement('div');
  pop.className = 'hp-back uw-layer';
  pop.hidden = true;
  const box = document.createElement('div');
  box.className = 'uw';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-modal', 'true');
  box.setAttribute('aria-label', MN.keys);
  pop.append(box);
  bindScale(box);
  function render() {
    const cols = device.touch ? [[T_MOVE], [T_ACT], [T_BUILD]] : [[MOVE, STASH], [ACT, CRAFT], [BUILD, SORTIE]];
    box.innerHTML = `<header class="uw-top">
        <button type="button" class="uw-back" data-act="back" aria-label="${MN.back}">←</button>
        <h1>${MN.keys}</h1>
        <button type="button" class="uw-close" data-act="close" aria-label="${MN.x}">×</button>
      </header>
      <div class="hp-cols">${cols.map((c) => `<div class="hp-col">${c.map(group).join('')}</div>`).join('')}</div>`;
  }
  render();
  device.onChange(render);
  pop.addEventListener('pointerdown', (e) => e.stopPropagation());
  box.addEventListener('click', (e) => {
    const act = (e.target as HTMLElement).closest('button')?.dataset.act;
    if (act === 'close') closePop();
    if (act === 'back') {
      closePop();
      showMenu();
    }
  });
  function openPop() {
    hideMenu();
    pop.hidden = false;
  }
  function closePop() {
    pop.hidden = true;
  }

  menu.addEventListener('click', (e) => {
    const act = (e.target as HTMLElement).closest('button')?.dataset.act;
    if (act === 'close') hideMenu();
    if (act === 'keys') openPop();
    if (act === 'settings') {
      hideMenu();
      extra.settings?.();
    }
    if (act === 'full') {
      hideMenu();
      if (document.fullscreenElement) void document.exitFullscreen();
      else void document.documentElement.requestFullscreen().catch(() => {});
    }
  });
  addEventListener('keydown', (e) => {
    // закрывший Esc дальше не идёт, иначе main.ts тут же откроет меню снова
    if (e.code === 'Escape' && !(pop.hidden && menu.hidden)) e.stopImmediatePropagation();
    if (!pop.hidden && e.code === 'Escape') return closePop();
    if (menu.hidden) return;
    if (e.code === 'Escape') hideMenu();
    else if (e.code === 'ArrowDown' || e.code === 'ArrowUp') {
      const list = [...menu.querySelectorAll<HTMLElement>('.mn-list button')];
      const i = list.indexOf(document.activeElement as HTMLElement);
      list[(i + (e.code === 'ArrowDown' ? 1 : -1) + list.length) % list.length]?.focus();
      e.preventDefault();
    }
  });

  root.append(menu, pop);
  return {
    toggle() {
      if (!pop.hidden) return closePop();
      if (menu.hidden) showMenu();
      else hideMenu();
    },
    show: showMenu,
    /** открыто меню или окно — Esc и клавиши игры не трогаем */
    get open() {
      return !menu.hidden || !pop.hidden;
    },
  };
}

/** Подсказка при первом входе с этого устройства: главное управление и где остальное */
export function startHint(root: HTMLElement) {
  const key = 'hint.' + device.kind;
  try {
    if (localStorage.getItem(key)) return;
    localStorage.setItem(key, '1');
  } catch {
    /* без хранилища — покажем каждый раз */
  }
  const text = device.touch
    ? 'Палец на левой половине — идти, тап по вещи — действие. Все жесты — в меню ☰'
    : 'WASD — идти, клик по вещи — действие, E — ближайшая вещь. Все клавиши — в меню ☰';
  const el = document.createElement('div');
  el.className = 'hp-hint';
  el.textContent = text;
  root.append(el);
  const go = () => el.remove();
  setTimeout(() => el.classList.add('out'), 8000);
  setTimeout(go, 8600);
  el.addEventListener('pointerdown', go);
}
