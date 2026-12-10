// Аккаунт без пароля (временный слой до нового интерфейса): перенос на другое устройство по коду
// и заслон «Игра открыта на другом устройстве» (Интерфейс 9.4).

import { claimCode, linkCode, net } from '../net';

const T = {
  title: 'На другое устройство',
  give: 'Код для другого устройства',
  giveHint: 'Открой игру на новом устройстве и введи код. Действует 10 минут, один раз.',
  getCode: 'Получить код',
  take: 'Код с другого устройства',
  takeHint: 'Введи код со старого устройства. Убежище здесь заменится тем, что там.',
  move: 'Перенести',
  offline: 'Нет связи с сервером. Перенос недоступен.',
  bad: 'Код не подошёл или устарел',
  lostTitle: 'Игра открыта на другом устройстве',
  lostHint: 'Прогресс общий, но игра идёт только на одном устройстве. Её можно забрать сюда.',
  here: 'Продолжить здесь',
  close: 'Закрыть',
};

export function createAccountUi(root: HTMLElement, saveKey: string) {
  const pop = document.createElement('div');
  pop.className = 'hp-back';
  pop.hidden = true;
  pop.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === pop) pop.hidden = true;
  });
  root.append(pop);
  // Esc закрывает окно переноса (кроме заслона «Игра открыта на другом устройстве» — его не закрыть)
  addEventListener('keydown', (e) => {
    if (e.code === 'Escape' && !pop.hidden && pop.querySelector('.hp-x')) {
      pop.hidden = true;
      e.stopImmediatePropagation();
    }
  }, true);

  function open() {
    const on = net.online;
    pop.innerHTML = `<div class="hp-pop ac-pop" role="dialog" aria-modal="true" aria-labelledby="ac-title">
      <header><h3 id="ac-title">${T.title}</h3><button type="button" class="hp-x" aria-label="${T.close}">×</button></header>
      ${on ? `<div class="ac-cols">
        <section><h4>${T.give}</h4><p>${T.giveHint}</p>
          <div class="ac-code" aria-live="polite"></div>
          <button type="button" class="j-btn dark" data-act="get"><b>${T.getCode}</b></button></section>
        <section><h4>${T.take}</h4><p>${T.takeHint}</p>
          <input class="ac-in" inputmode="numeric" maxlength="7" autocomplete="one-time-code" placeholder="000000" aria-label="${T.take}">
          <p class="ac-err" aria-live="polite"></p>
          <button type="button" class="j-btn dark" data-act="move"><b>${T.move}</b></button></section>
      </div>` : `<p class="ac-off">${T.offline}</p>`}
    </div>`;
    pop.hidden = false;
    pop.querySelector<HTMLElement>('.hp-x')!.onclick = () => (pop.hidden = true);
    pop.querySelector<HTMLElement>('[data-act=get]')?.addEventListener('click', async () => {
      const c = await linkCode();
      const el = pop.querySelector<HTMLElement>('.ac-code')!;
      el.textContent = c ? `${c.slice(0, 3)} ${c.slice(3)}` : T.offline;
    });
    pop.querySelector<HTMLElement>('[data-act=move]')?.addEventListener('click', async () => {
      const v = pop.querySelector<HTMLInputElement>('.ac-in')!.value;
      const r = await claimCode(v, saveKey);
      if (r === 'ok') location.reload();
      else pop.querySelector<HTMLElement>('.ac-err')!.textContent = r === 'bad' ? T.bad : T.offline;
    });
  }

  // другое устройство заняло игру: этому писать нельзя, только вернуть её сюда
  net.onLost = () => {
    const lost = document.createElement('div');
    lost.className = 'hp-back ac-lost';
    lost.innerHTML = `<div class="hp-pop ac-pop"><h3>${T.lostTitle}</h3><p>${T.lostHint}</p>
      <button type="button" class="j-btn dark"><b>${T.here}</b></button></div>`;
    lost.addEventListener('pointerdown', (e) => e.stopPropagation());
    lost.querySelector('button')!.addEventListener('click', () => location.reload());
    root.append(lost);
  };

  return { open };
}
