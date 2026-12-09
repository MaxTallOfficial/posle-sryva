// Меню (кнопка ☰): выпадающий список, из него — окно «Управление» с клавишами ПК и жестами телефона.
// Временный слой до нового интерфейса. Окно масштабируется под экран целиком — без прокрутки.

import { device } from '../device';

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

const group = (g: Group) => `<section class="hp-group"><h4>${g.title}</h4><ul>${g.rows
  .map(([keys, what]) => `<li><span class="hp-keys">${keys.map((k) => `<kbd${k.length > 3 ? ' class="w"' : ''}>${k}</kbd>`).join('')}</span><span>${what}</span></li>`)
  .join('')}</ul></section>`;

const ICON_KEYS = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="6" width="19" height="12" rx="2" fill="#EADDBD" stroke="#231C15" stroke-width="2"/><path d="M6 10h1.5M10 10h1.5M14 10h1.5M18 10h.5M7 14h10" stroke="#231C15" stroke-width="2" stroke-linecap="round"/></svg>';
const ICON_DEVICES = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="13" height="10" rx="1.5" fill="#EADDBD" stroke="#231C15" stroke-width="2"/><path d="M5 19h7" stroke="#231C15" stroke-width="2" stroke-linecap="round"/><rect x="15.5" y="9" width="6.5" height="11" rx="1.5" fill="#FFB547" stroke="#231C15" stroke-width="2"/></svg>';
const ICON_FULL = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" fill="none" stroke="#231C15" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';

export function createMenu(root: HTMLElement, anchor: () => HTMLElement | null, extra: { transfer?: () => void } = {}) {
  // ---------- выпадающее меню ----------
  const menu = document.createElement('div');
  menu.className = 'mn-drop';
  menu.hidden = true;
  const canFull = !!document.documentElement.requestFullscreen;
  menu.innerHTML = `
    <button type="button" data-act="keys">${ICON_KEYS}<span>Управление</span></button>
    ${canFull ? `<button type="button" data-act="full">${ICON_FULL}<span>Во&nbsp;весь экран</span></button>` : ''}
    ${extra.transfer ? `<button type="button" data-act="transfer">${ICON_DEVICES}<span>На&nbsp;другое устройство</span></button>` : ''}`;
  menu.addEventListener('pointerdown', (e) => e.stopPropagation());

  // ---------- окно «Управление»: только то, чем играют сейчас (device.ts) ----------
  const pop = document.createElement('div');
  pop.className = 'hp-back';
  pop.hidden = true;
  function render() {
    const touch = device.touch;
    const cols = touch ? [[T_MOVE], [T_ACT], [T_BUILD]] : [[MOVE], [ACT, CRAFT], [BUILD]];
    pop.innerHTML = `<div class="hp-pop" role="dialog" aria-modal="true" aria-labelledby="hp-title">
      <header><h3 id="hp-title">Управление</h3><span class="hp-dev">${touch ? 'Телефон и планшет' : 'Компьютер'}</span><button type="button" class="hp-x" aria-label="Закрыть">×</button></header>
      <div class="hp-cols">${cols.map((c) => `<div class="hp-col">${c.map(group).join('')}</div>`).join('')}</div>
    </div>`;
    pop.querySelector<HTMLElement>('.hp-x')!.onclick = closePop;
  }
  render();
  device.onChange(() => {
    render();
    if (!pop.hidden) fit();
  });
  const box = () => pop.querySelector<HTMLElement>('.hp-pop')!;
  pop.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === pop) closePop();
  });

  /** окно целиком на экране: уменьшаем, пока не влезет */
  function fit() {
    const b = box();
    b.style.transform = 'none';
    const w = b.offsetWidth, h = b.offsetHeight;
    const k = Math.min(1.25, (innerWidth - 16) / w, (innerHeight - 16) / h);
    b.style.transform = `scale(${k})`;
  }
  function openPop() {
    menu.hidden = true;
    pop.hidden = false;
    fit();
  }
  function closePop() {
    pop.hidden = true;
  }
  addEventListener('resize', () => !pop.hidden && fit());

  function place() {
    const a = anchor();
    if (!a) return;
    const r = a.getBoundingClientRect(), rr = root.getBoundingClientRect();
    menu.style.left = `${r.left - rr.left}px`;
    menu.style.top = `${r.bottom - rr.top + 6}px`;
  }
  menu.addEventListener('click', (e) => {
    const act = (e.target as HTMLElement).closest('button')?.dataset.act;
    if (act === 'keys') openPop();
    if (act === 'transfer') {
      menu.hidden = true;
      extra.transfer?.();
    }
    if (act === 'full') {
      menu.hidden = true;
      if (document.fullscreenElement) void document.exitFullscreen();
      else void document.documentElement.requestFullscreen().catch(() => {});
    }
  });
  // клик мимо меню — закрыть
  addEventListener('pointerdown', (e) => {
    if (!anchor()?.contains(e.target as Node)) menu.hidden = true;
  });
  addEventListener('keydown', (e) => {
    if (e.code !== 'Escape') return;
    if (!pop.hidden) closePop();
    else menu.hidden = true;
  });

  root.append(menu, pop);
  return {
    toggle() {
      if (!pop.hidden) return closePop();
      menu.hidden = !menu.hidden;
      if (!menu.hidden) place();
    },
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
