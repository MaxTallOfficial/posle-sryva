// Меню → «Управление»: клавиши ПК и жесты телефона. Временное окно до нового интерфейса.

//   — неразрывный пробел после коротких предлогов (гайд «Голос игры», § 5).
const PC: [string, string][] = [
  ['Клик по вещи', 'Подойти и взаимодействовать'],
  ['E', 'Взаимодействовать с ближайшей вещью'],
  ['Клик по земле', 'Идти'],
  ['WASD, стрелки', 'Идти'],
  ['Перетаскивание', 'Двигать камеру'],
  ['Пробел', 'Вернуть камеру к герою'],
  ['Двойной клик', 'Вернуть камеру к герою'],
  ['G', 'Войти в стройку'],
  ['R', 'Повернуть постройку'],
  ['Долгий клик', 'Перенести постройку'],
  ['Esc', 'Закрыть окно, выйти из стройки'],
];
const CRAFT: [string, string][] = [
  ['1–9', 'Выбрать рецепт'],
  ['Enter', 'Сделать'],
  ['Q, E', 'Листать вкладки'],
  ['R', 'Улучшить'],
];
const TOUCH: [string, string][] = [
  ['Тап по вещи', 'Подойти и взаимодействовать'],
  ['Тап по земле', 'Идти'],
  ['Перетаскивание', 'Двигать камеру'],
  ['Двойной тап', 'Вернуть камеру к герою'],
  ['Долгий тап', 'Перенести постройку'],
];

const rows = (list: [string, string][]) =>
  `<ul>${list.map(([k, v]) => `<li><kbd>${k}</kbd><span>${v}</span></li>`).join('')}</ul>`;

export function createHelp(root: HTMLElement) {
  const box = document.createElement('div');
  box.className = 'hp-card';
  box.hidden = true;
  const touch = !matchMedia('(pointer: fine)').matches;
  box.innerHTML = `<div class="hp-in">
    <h3>Управление</h3>
    ${touch ? rows(TOUCH) : rows(PC)}
    ${touch ? '' : `<p class="hp-sub">В&nbsp;окне постройки</p>${rows(CRAFT)}`}
    <p class="hp-sub">${touch ? 'На ПК' : 'На телефоне'}</p>
    ${touch ? rows(PC) : rows(TOUCH)}
    <button type="button" class="j-btn dark"><b>Понятно</b></button>
  </div>`;
  box.addEventListener('pointerdown', (e) => e.stopPropagation());
  box.querySelector('button')!.onclick = () => (box.hidden = true);
  window.addEventListener('keydown', (e) => {
    if (e.code === 'Escape' && !box.hidden) box.hidden = true;
  });
  root.append(box);
  return {
    toggle() {
      box.hidden = !box.hidden;
    },
    get open() {
      return !box.hidden;
    },
  };
}
