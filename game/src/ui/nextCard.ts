// Карточка «что делать дальше»: раскрыта 6 с, потом строка задачи; тап по строке раскрывает снова.
// Когда её не показывать (окно, бой, меню) — решает nextCard.css; 6 с идут, только пока карточка на экране.
import { ui } from './hudIcons';
import type { NextText } from './nextStep';
import './theme.css';
import './nextCard.css';

const FOLD_MS = 6000;
const SHOW = 'Показать';

export function createNextCard(layer: HTMLElement) {
  const root = document.createElement('div');
  root.className = 'nx';
  root.hidden = true;
  root.innerHTML = `<button type="button" class="nx-main" aria-expanded="false">${ui('goal', 20)}<span class="nx-text" aria-live="polite"><b></b><span></span></span><i class="nx-count"></i></button><button type="button" class="nx-show">${SHOW}</button>`;
  root.addEventListener('pointerdown', (e) => e.stopPropagation());
  layer.append(root);
  const [main, go] = root.querySelectorAll('button');
  const title = root.querySelector('b')!;
  const where = root.querySelector<HTMLElement>('.nx-text > span')!;
  const count = root.querySelector<HTMLElement>('.nx-count')!;

  let key = '';
  let left = 0;
  let show: (() => void) | null = null;

  const open = (on: boolean) => {
    left = on ? FOLD_MS : 0;
    root.classList.toggle('open', on);
    main.setAttribute('aria-expanded', String(on));
  };
  main.onclick = (e) => {
    open(true);
    // после касания фокус не держим: пробел — это «камера к герою», а не нажатие карточки
    if (e.detail) main.blur();
  };
  go.onclick = (e) => {
    open(false);
    if (e.detail) go.blur();
    show?.();
  };

  return {
    /** где на экране раскрытая карточка; null — свёрнута или не видна */
    openBox: () => (root.classList.contains('open') && root.offsetWidth ? root.getBoundingClientRect() : null),
    /** dt — сколько мс прошло с прошлого вызова; onShow null — показывать нечего, кнопки нет */
    update(next: NextText | null, onShow: (() => void) | null, dt: number) {
      root.hidden = !next;
      if (!next) return;
      show = onShow;
      if (next.key !== key) {
        key = next.key;
        open(true);
      } else if (left > 0 && root.offsetWidth) {
        left -= dt;
        if (left <= 0) open(false);
      }
      if (title.textContent !== next.title) title.textContent = next.title;
      // раскрытая карточка держит счёт во второй строке: рядом с кнопкой заголовку тесно
      const line = [next.where, next.count].filter(Boolean).join(' · ');
      if (where.textContent !== line) where.textContent = line;
      if (count.textContent !== next.count) count.textContent = next.count;
      go.hidden = !onShow;
    },
  };
}
