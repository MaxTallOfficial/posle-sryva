// Аккаунт без пароля: перенос на другое устройство по коду и заслон «Игра открыта на другом устройстве»
// (Интерфейс 9.4). Интерфейс 2.0: макеты C_menu_other, C_menu_other_confirm и C_s_offline.

import { claimCode, linkCode, net, previousShelter, returnShelter } from '../net';
import { ui } from './hudIcons';
import { bindScale } from './winScale';
import './theme.css';
import './menu.css';

const T = {
  title: 'Перенести игру',
  giveHint: 'Открой игру на новом устройстве и введи код. Действует 10 минут, один раз.',
  getCode: 'Получить код',
  takeTitle: 'Другое убежище',
  takeHint: 'Код — в Настройках на другом устройстве',
  takeLabel: 'Код переноса',
  enter: 'Войти',
  askTitle: 'Сменить убежище?',
  askHint: 'Прежнее не пропадёт: это устройство его помнит',
  previous: (name: string) => `Прежнее убежище: ${name}`,
  goBack: 'Вернуться',
  cancel: 'Отмена',
  change: 'Сменить',
  offline: 'Нет связи с сервером. Перенос недоступен.',
  bad: 'Код не подошёл или устарел',
  lostTitle: 'Игра открыта на другом устройстве',
  lostHint: 'Прогресс общий, но игра идёт только на одном устройстве. Её можно забрать сюда.',
  here: 'Продолжить здесь',
  back: 'Назад',
  close: 'Закрыть',
};

export type AccountMode = 'give' | 'take';
let next: { mode: AccountMode; back?: () => void } = { mode: 'give' };
/** С какой стороны переноса открыть окно и куда вернуться стрелкой «назад» (кнопки «Настройки → Аккаунт») */
export function askAccount(mode: AccountMode, back?: () => void): void {
  next = { mode, back };
}

const LEN = 6;
const cells = (label: string, input: boolean) =>
  `<div class="ac-cells" role="group" aria-label="${label}">${'<i></i>'.repeat(LEN)}${
    input ? `<input inputmode="numeric" maxlength="${LEN + 1}" autocomplete="one-time-code" aria-label="${label}">` : ''}</div>`;

function fill(box: HTMLElement, code: string) {
  box.querySelectorAll<HTMLElement>('.ac-cells i').forEach((c, i) => {
    c.textContent = code[i] ?? '';
    c.classList.toggle('at', i === Math.min(code.length, LEN - 1));
  });
}

export function createAccountUi(root: HTMLElement, saveKey: string) {
  // .hp-back — по нему main.ts понимает, что открыто окно и Esc не должен открывать меню
  const pop = document.createElement('div');
  pop.className = 'hp-back uw-layer';
  pop.hidden = true;
  const box = document.createElement('div');
  box.className = 'uw ac';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-modal', 'true');
  pop.append(box);
  bindScale(box);
  pop.addEventListener('pointerdown', (e) => e.stopPropagation());
  root.append(pop);

  let back: (() => void) | undefined;
  let code = '';
  let asking = false;

  const close = () => {
    pop.hidden = true;
  };
  const leave = () => {
    close();
    back?.();
  };

  const head = (title: string) => `<header class="uw-top">
    ${back ? `<button type="button" class="uw-back" data-act="back" aria-label="${T.back}">${ui('back', 20)}</button>` : ''}
    <h1>${title}</h1>
    <button type="button" class="uw-close" data-act="close" aria-label="${T.close}">×</button></header>`;
  const offline = `<div class="ac-main"><p class="ac-off">${T.offline}</p></div>`;

  function give() {
    box.setAttribute('aria-label', T.title);
    box.innerHTML = head(T.title) + (net.online
      ? `<div class="ac-main"><div class="ac-row">${cells(T.takeLabel, false)}<button type="button" class="uw-pb" data-act="get">${T.getCode}</button></div>
          <p class="ac-side" aria-live="polite">${T.giveHint}</p></div>`
      : offline);
  }

  function take(error = '') {
    asking = false;
    box.setAttribute('aria-label', T.takeTitle);
    const prev = previousShelter();
    box.innerHTML = head(T.takeTitle) + (net.online
      ? `<div class="ac-main take"><div class="ac-row">${cells(T.takeLabel, true)}<button type="button" class="uw-pb" data-act="enter">${T.enter}</button>
          <p class="ac-side">${T.takeHint}</p></div>${prev
          ? `<div class="ac-prev"><span></span><button type="button" class="uw-sb" data-act="return">${T.goBack}</button></div>` : ''}<p class="ac-err" aria-live="polite">${error}</p></div>`
      : offline);
    // имя приходит с сервера — только текстом
    const label = box.querySelector('.ac-prev span');
    if (label) label.textContent = T.previous(prev!.name);
    const input = box.querySelector<HTMLInputElement>('input');
    if (!input) return;
    const enter = box.querySelector<HTMLButtonElement>('[data-act=enter]')!;
    const sync = () => {
      code = input.value.replace(/\D/g, '').slice(0, LEN);
      input.value = code;
      fill(box, code);
      enter.disabled = code.length < LEN;
    };
    input.value = code;
    input.addEventListener('input', sync);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && code.length === LEN) ask();
    });
    sync();
  }

  function ask() {
    asking = true;
    box.setAttribute('aria-label', T.askTitle);
    box.innerHTML = `<div class="ac-ask"><h1>${T.askTitle}</h1><p>${T.askHint}</p></div>
      <div class="ac-acts"><button type="button" class="uw-sb" data-act="cancel">${T.cancel}</button><button type="button" class="uw-pb" data-act="move">${T.change}</button></div>`;
  }

  box.addEventListener('click', async (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const act = b.dataset.act;
    if (act === 'close') close();
    else if (act === 'back') leave();
    else if (act === 'enter') ask();
    else if (act === 'cancel') take();
    else if (act === 'get') {
      const c = await linkCode();
      if (c) fill(box, c);
      else box.querySelector<HTMLElement>('.ac-side')!.textContent = T.offline;
    } else if (act === 'return') {
      b.disabled = true;
      const r = await returnShelter(saveKey);
      if (r === 'ok') location.reload();
      else take(r === 'offline' ? T.offline : '');
    } else if (act === 'move') {
      b.disabled = true;
      const r = await claimCode(code, saveKey);
      if (r === 'ok') location.reload();
      else take(r === 'bad' ? T.bad : T.offline);
    }
  });

  // Esc: из подтверждения — к коду, иначе назад (заслон «Игра открыта на другом устройстве» не закрыть)
  addEventListener('keydown', (e) => {
    if (e.code !== 'Escape' || pop.hidden) return;
    if (asking) take();
    else leave();
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);

  function open() {
    const { mode } = next;
    back = next.back;
    next = { mode: 'give' };
    code = '';
    asking = false;
    pop.hidden = false;
    if (mode === 'take') take();
    else give();
  }

  // другое устройство заняло игру: этому писать нельзя, только вернуть её сюда
  net.onLost = () => {
    const lost = document.createElement('div');
    lost.className = 'hp-back uw-layer ac-lost';
    lost.innerHTML = `<div class="uw" role="alertdialog" aria-label="${T.lostTitle}"><div class="ac-center">
      <h1>${T.lostTitle}</h1><p>${T.lostHint}</p><button type="button" class="uw-sb">${T.here}</button></div></div>`;
    bindScale(lost.firstElementChild as HTMLElement);
    lost.addEventListener('pointerdown', (e) => e.stopPropagation());
    lost.querySelector('button')!.addEventListener('click', () => location.reload());
    root.append(lost);
  };

  return { open };
}
