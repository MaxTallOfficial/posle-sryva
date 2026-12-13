// Главное меню (design/Сценарии — правила.md, «Главное меню»; макеты ui-lab/ui2 C_menu_*): после загрузки вместо «Играть».
// Кнопка #play лежит в index.html, запуск игры по-прежнему в main.ts — сюда она только переезжает.
// Подключается в index.html после main.ts: порядок стилей не меняется, а выполняется раньше входа на сервер (boot).
import pkg from '../../package.json';
import { modsFromUrl } from '../mods';
import { net } from '../net';
import { SAVE_KEY } from '../saveStore';
import { askAccount, createAccountUi } from './account';
import { SETT, createSettings } from './settings';
import { bindScale } from './winScale';
import './theme.css';
import './menu.css';

// тексты из макетов — черновые, вычитывает копирайтер (design/Голос игры.md)
const T = {
  title: 'После<br>Срыва',
  play: 'Играть',
  resume: 'Продолжить',
  other: 'Другое убежище',
  have: 'У меня есть убежище',
  retry: 'Повторить',
  offline: 'Нет связи',
};

const svg = (size: number, body: string) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;
const ICON_GEAR = svg(22, '<path d="M19.07 9.81L22.45 10.21L22.45 13.79L19.07 14.19L18.55 15.45L20.66 18.12L18.12 20.66L15.45 18.55L14.19 19.07L13.79 22.45L10.21 22.45L9.81 19.07L8.55 18.55L5.88 20.66L3.34 18.12L5.45 15.45L4.93 14.19L1.55 13.79L1.55 10.21L4.93 9.81L5.45 8.55L3.34 5.88L5.88 3.34L8.55 5.45L9.81 4.93L10.21 1.55L13.79 1.55L14.19 4.93L15.45 5.45L18.12 3.34L20.66 5.88L18.55 8.55zM12 8.6a3.4 3.4 0 1 0 0 6.8a3.4 3.4 0 1 0 0-6.8z" fill="currentColor" fill-rule="evenodd"/>');
const ICON_PLAY = svg(18, '<path d="M7 4.5v15l12.5-7.5z" fill="currentColor"/>');
const ICON_RETRY = svg(18, '<path d="M19 12.5A7 7 0 1 1 15.6 6" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="square"/><path d="M13.2 2.6l7 1.6-3.4 6.2z" fill="currentColor"/>');
const ICON_NOSIG = svg(20, '<path d="M3 15h3.6v5H3zM8.6 11h3.6v9H8.6zM14.2 7h3.6v13h-3.6z" fill="#EEF3F8" opacity=".7"/><path d="M3.5 4.5l17 15" stroke="#0A0E13" stroke-width="5.2"/><path d="M3.5 4.5l17 15" stroke="#FF5A5F" stroke-width="2.6" stroke-linecap="square"/>');

const start = document.getElementById('start')!;
const play = document.getElementById('play') as HTMLButtonElement;

/** мир с модами живёт без сервера и в своём сохранении (mods.ts) */
const mods = modsFromUrl(location.search);
/** первый запуск — ни входа, ни убежища на устройстве; смотрим сразу, пока сервер не выдал аккаунт */
const fresh = (() => {
  try {
    if (mods.length) return !localStorage.getItem(`world.${mods.join('+')}.${SAVE_KEY}`);
    return !localStorage.getItem('account') && !localStorage.getItem(SAVE_KEY);
  } catch {
    return true;
  }
})();
// в разработке игра идёт и без сервера; состояние «Нет связи» там смотрят адресом ?offline
const isOffline = () => (import.meta.env.DEV ? new URLSearchParams(location.search).has('offline') : !mods.length && !net.online);
/** сборка выложена без сервера игры (статика): вместо /api отвечает сам сайт — «нет такого» или страницей */
async function noServer(): Promise<boolean> {
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}api/time`, { signal: AbortSignal.timeout(4000) });
    return r.status === 404 || (r.ok && !r.headers.get('content-type')?.includes('json'));
  } catch {
    return false;
  }
}

const root = document.createElement('div');
root.className = 'mm-root';
const art = `${import.meta.env.BASE_URL}ui/menu_bg_`;
root.innerHTML = `
  <picture><source media="(pointer: coarse)" srcset="${art}phone.webp"><img class="mm-bg" src="${art}pc.webp" alt=""></picture>
  <div class="uw-layer mm-layer">
    <div class="mm-dim"></div>
    <div class="uw mm">
      <h1 class="mm-title">${T.title}</h1>
      <button type="button" class="mm-set">${ICON_GEAR}<span>${SETT.title}</span><kbd>Esc</kbd></button>
      <p class="mm-ver">${SETT.version(pkg.version)}</p>
      <p class="mm-off" role="status" hidden>${ICON_NOSIG}${T.offline}</p>
      <div class="mm-acts">${mods.length ? '' : `<button type="button" class="uw-sb mm-other">${fresh ? T.have : T.other}</button>`}
        <button type="button" class="uw-sb mm-retry" hidden>${ICON_RETRY}${T.retry}</button></div>
    </div>
  </div>`;
const $ = <E extends HTMLElement>(s: string) => root.querySelector<E>(s)!;
const retry = $<HTMLButtonElement>('.mm-retry');
play.className = 'uw-pb mm-play';
play.innerHTML = `${ICON_PLAY}<span>${fresh ? T.play : T.resume}</span><kbd>Enter</kbd>`;
play.hidden = false;
$('.mm-acts').append(play);
start.append(root);
bindScale($('.mm'));
root.addEventListener('pointerdown', (e) => e.stopPropagation());

function show(): void {
  if (start.classList.contains('hidden')) return; // /?shot — сразу в игру
  // свои экземпляры окон: у main.ts «назад» из настроек ведёт в меню «≡», а окна лежат под заставкой
  const lost = net.onLost;
  const account = createAccountUi(root, SAVE_KEY);
  net.onLost = lost; // заслон «Игра открыта на другом устройстве» остаётся за игрой
  const settings = createSettings(root, { back: () => {}, transfer: () => account.open() });

  const other = root.querySelector<HTMLButtonElement>('.mm-other');
  // cut — сервер есть, но до него не достучаться (плашка и «Повторить»); без сервера вовсе играем молча
  const link = (cut: boolean, none = false) => {
    $('.mm-dim').classList.toggle('off', cut);
    $('.mm-off').hidden = !cut;
    retry.hidden = !cut;
    if (other) other.hidden = cut || none;
  };
  link(false);
  if (isOffline()) {
    if (import.meta.env.DEV) link(true);
    else void noServer().then((none) => link(!none, none));
  }
  play.hidden = false; // без связи играть можно: прогресс копится на устройстве (net.ts), вход не запираем

  $('.mm-set').addEventListener('click', () => settings.open());
  other?.addEventListener('click', () => {
    askAccount('take', () => {});
    account.open();
  });
  retry.addEventListener('click', () => location.reload());

  // пока меню на экране, клавиши игры молчат; Esc — настройки, Enter — главная кнопка
  const keys = (e: KeyboardEvent) => {
    const t = e.target as HTMLElement;
    if (start.classList.contains('hidden') || t.matches?.('input')) return;
    e.stopPropagation();
    if (settings.isOpen || root.querySelector('.hp-back:not([hidden])')) return;
    if (e.code === 'Escape') settings.open();
    else if (e.code === 'Enter' && !e.repeat && !t.closest?.('button')) play.click();
    else return;
    e.preventDefault();
  };
  addEventListener('keydown', keys, true);
  play.addEventListener('click', () => {
    removeEventListener('keydown', keys, true);
    root.remove();
  });
  start.classList.add('menu');
}

const ready = () => document.body.classList.contains('ready');
if (ready()) show();
else {
  new MutationObserver((_, o) => {
    if (!ready()) return;
    o.disconnect();
    show();
  }).observe(document.body, { attributes: true, attributeFilter: ['class'] });
}
