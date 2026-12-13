// Станок сборки, «Работники» и карточка работника, Интерфейс 2.0: ui-lab/ui2 C_s_rig*, C_s_workers*, C_s_worker_card*.
// Правила — ТЗ этапа 2, §3; числа и отказы — sim/workers.ts.
import { play } from '../audio';
import {
  BUILDING_NAME, ITEM_NAME, MASTER_QUEUE, WORKERS, entries, itemLinks,
  type Links, type ResourceId, type Shelter, type Worker, type WorkerRole,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { serverNow } from '../net';
import { device } from '../device';
import { itemArt, silhouette } from './itemArt';
import { ui } from './hudIcons';
import { header, num, sortieShell } from './sortieKit';
import { upgradeButton } from './upgradeButton';
import { bindScale } from './winScale';
import {
  LOCK_SVG, MOVE_SVG, ROLES, ROLE_NOTE, WHY, accusative, chargeText, charged, dry, farAway, goVisit, isGatherer, lackText, pileNow, placeName,
  postIcon, roleHint, roleIcon, roleLock, status, timeLeft, workshopOf, yieldText,
} from './workerKit';
import { aimCraft } from './craft';
import './workers.css';

export interface WorkersDeps {
  save: Opened;
  /** «Где взять?»: окно уже закрыто */
  where(id: ResourceId, links: Links): void;
  changed(): void;
  say(text: string): void;
  /** «Улучшить» станок: окно уже закрыто */
  upgrade(): void;
  /** «Показать» поставленного или мастера во дворе; '' — карточка закрылась, камера назад к герою */
  show(id: string): void;
  /** «Поставить» и «Переставить»: расстановка во дворе или на Свалке */
  place(id: string): void;
  /** «Поехать»: открыть сцену мирной поездки (visit_start уже отправлен); нет — кнопка выключена */
  visit?(): void;
}

export interface WorkersWindow {
  openRig(role?: WorkerRole): void;
  openList(): void;
  openCard(id: string): void;
  close(): void;
  readonly isOpen: boolean;
}

const BUILDER = 'builder';
type Tab = 'gather' | 'master';

export function createWorkersWindow(d: WorkersDeps): WorkersWindow {
  const s = (): Shelter => d.save.shelter;
  const now = () => serverNow();
  let view: 'rig' | 'list' | 'card' = 'list';
  let role: WorkerRole = ROLES[0];
  let tab: Tab = 'gather';
  let picked = '';
  let scrap = false;
  let note = '';
  let shown = '';
  let timer = 0;

  const win = sortieShell('wk', 'Работники', () => back());
  // карточка — панель справа поверх двора
  const veil = document.createElement('div');
  veil.className = 'wk-cardback';
  veil.hidden = true;
  const card = document.createElement('div');
  card.className = 'sw wk wk-card';
  card.setAttribute('role', 'dialog');
  veil.append(card);
  document.body.append(veil);
  // закрываем тапом мимо, только если нажатие началось здесь: на телефоне после открывшего карточку тапа приходит click
  let pressed = false;
  /** после «Забрать» и «Зарядить» на том же месте встаёт другая кнопка: второй тап двойного не считается */
  let quiet = 0;
  veil.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    pressed = e.target === veil;
  });
  bindScale(card);

  const pic = (id: ResourceId) => {
    const u = itemArt(id);
    return u ? `<img src="${u}" alt="">` : silhouette(id, 22);
  };
  const builderShown = () => !s().base.tutorial;
  const inTab = (t: Tab) => s().staff.filter((w) => isGatherer(w) === (t === 'gather'));
  const worker = () => s().staff.find((w) => w.id === picked);

  // ---------- станок ----------
  function roleTile(r: WorkerRole): string {
    const lock = roleLock(s(), r);
    const making = s().assembly?.role === r;
    const sub = making ? `<span class="wk-making">${s().assembly!.endsAt > now() ? 'Собирается' : 'Готов'}</span>`
      : lock ? `<span class="wk-lock">${LOCK_SVG}<span>${lock}</span></span>`
      : `<span class="wk-sub">${ROLE_NOTE[r]}</span>`;
    return `<button type="button" class="wk-role${lock && !making ? ' locked' : ''}" data-role="${r}" aria-pressed="${r === role}">
      <img src="${roleIcon(r)}" alt=""><span><b>${WORKERS[r].name}</b>${sub}</span></button>`;
  }

  function rigPanel(): string {
    const def = WORKERS[role];
    const a = s().assembly;
    const head = `<h2>${def.name}</h2><p class="wk-hint">${roleHint(role)}</p>`;
    const button = (act: string, label: string, off = false, cls = '') =>
      `<button type="button" class="sw-go${cls}" data-act="${act}"${off ? ' disabled' : ''}>${label}</button>`;

    if (a?.role === role) {
      const left = a.endsAt - now();
      const figure = `<div class="wk-figure"><img src="${roleIcon(role)}" alt="Робот-${def.name.toLowerCase()}"></div>`;
      if (left <= 0) return `${head}${figure}<div class="wk-foot">${button('take', 'Забрать')}</div>`;
      const done = Math.max(0, Math.min(1, 1 - left / (def.sec * 1000)));
      return `${head}${figure}
        <div class="wk-left"><span>Осталось</span><b>${timeLeft(left)}</b></div>
        <div class="wk-progress" role="progressbar" aria-valuenow="${Math.round(done * 100)}" aria-valuemin="0" aria-valuemax="100"><i style="width:${(done * 100).toFixed(1)}%"></i></div>
        <div class="wk-foot">${button('assemble', 'Станок занят', true)}</div>`;
    }

    let lack: ResourceId | null = null;
    const rows = entries(def.cost).map(([id, want]) => {
      const have = s().storage.count(id);
      const short = have < want;
      if (short) lack ??= id;
      const name = ITEM_NAME[id].replace(/ I$/, '');
      const cells = `<span class="wk-what">${pic(id)}${name}</span><span>${num(want)}</span><b>${num(have)}</b>`;
      return short
        ? `<button type="button" class="wk-row lack" data-act="where" data-res="${id}" aria-label="${name}: нужно ${want}, есть ${have}. Где взять?">${cells}</button>`
        : `<div class="wk-row">${cells}</div>`;
    }).join('');
    const why = note || roleLock(s(), role) || (a ? '' : lack ? lackText(lack) : '');
    const off = !!a || !!roleLock(s(), role) || !!lack;
    return `${head}
      <div class="wk-tablehead"><span>Материалы</span><span>Нужно</span><span>Есть</span></div>
      <div class="wk-rows" data-scroll="rows">${rows}</div>
      <p class="wk-time">Сборка: ${timeLeft(def.sec * 1000)}</p>
      <div class="wk-foot">${why && !a ? `<span class="wk-why" role="status">${why}</span>` : ''}${button('assemble', a ? 'Станок занят' : 'Собрать', off, why && !a ? ' narrow' : '')}</div>`;
  }

  function rigHtml(): string {
    const level = s().base.buildings.assembly_rig?.level ?? 0;
    const keys = device.touch ? '' : `<footer class="wk-keys"><span><kbd>Esc</kbd> Назад</span><span><kbd>←↑↓→</kbd> Выбрать</span><span><kbd>Enter</kbd> ${s().assembly && s().assembly!.endsAt <= now() ? 'Забрать' : 'Собрать'}</span></footer>`;
    return `${header({ title: BUILDING_NAME.assembly_rig, sub: `ур. ${level}`, back: true, close: true, credits: s().credits, extra: upgradeButton(s(), 'assembly_rig') })}
      <div class="wk-main rig">
        <div class="wk-roles" data-scroll="roles">${ROLES.map(roleTile).join('')}</div>
        <aside class="wk-side">${rigPanel()}</aside>
      </div>${keys}`;
  }

  // ---------- список ----------
  function rowHtml(w: Worker): string {
    const st = status(s(), w, now());
    return `<button type="button" class="wk-item" data-id="${w.id}" aria-pressed="${w.id === picked}">
      <img src="${roleIcon(w.role)}" alt=""><span class="wk-who"><b>${WORKERS[w.role].name} · ур. ${w.level}</b>
      ${w.at === 'reserve' ? '' : `<span class="wk-sub">${placeName(w)}</span>`}</span>
      <span class="wk-state${st.warn ? ' warn' : ''}">${st.text}</span></button>`;
  }

  const builderState = () => {
    const c = s().base.construction;
    return c ? `Строит: ${BUILDING_NAME[c.building].toLowerCase()}` : 'Свободен';
  };
  const builderRow = () => `<button type="button" class="wk-item" data-id="${BUILDER}" aria-pressed="${picked === BUILDER}">
    <img src="${postIcon}" alt=""><span class="wk-who"><b>Строитель</b><span class="wk-sub">Убежище</span></span><span class="wk-state">${builderState()}</span></button>`;

  const fact = (name: string, value: string, cls = '') => `<div class="wk-fact"><span>${name}</span><b${cls ? ` class="${cls}"` : ''}>${value}</b></div>`;

  const chargeFact = (w: Worker) => fact('Заряд', chargeText(w, now()), charged(w, now()) ? '' : 'warn');
  const batFact = () => {
    const bats = s().storage.count('bat_lead');
    return fact('Батареи на складе', num(bats), bats ? '' : 'none');
  };
  const queueFact = (w: Worker) => {
    const shop = workshopOf(w);
    return shop ? fact('Очередь', `${s().base.buildings[shop]?.queue.length ?? 0} из ${MASTER_QUEUE}`) : '';
  };
  const chargeButton = () => `<button type="button" class="sw-go" data-act="charge"${s().storage.count('bat_lead') ? '' : ' disabled'}>Зарядить</button>`;
  const visitButton = () => `<button type="button" class="sw-go" data-act="visit"${d.visit ? '' : ' disabled'}>Поехать</button>`;
  const pileFact = (w: Worker) => fact('Добыто', yieldText(pileNow(s(), w, now())));
  const noBattery = () => s().storage.count('bat_lead') ? ''
    : '<div class="wk-nobat"><span role="status">Нет батарей</span><button type="button" data-act="where" data-res="bat_lead">Где взять?</button></div>';

  function listPanel(): string {
    if (picked === BUILDER) return `<h2>Строитель</h2><p class="wk-hint">Убежище</p>${fact('Стройка', builderState())}`;
    const w = worker();
    if (!w) return '';
    const shop = workshopOf(w);
    let facts: string;
    const master = !isGatherer(w);
    if (master) {
      facts = (w.at === 'reserve' ? `<p class="wk-about">${roleHint(w.role)}</p>` : '')
        // батарей нет — об этом строка «Нет батарей» под кнопкой, факт «0» её дублирует
        + chargeFact(w) + queueFact(w) + (s().storage.count('bat_lead') ? batFact() : '');
    } else if (w.at === 'reserve') facts = `<p class="wk-about">${roleHint(w.role)}</p>`;
    else facts = chargeFact(w) + pileFact(w) + batFact();
    // мастер из резерва встаёт сам, когда мастерская свободна: кнопки «Поставить» у него нет
    const main = master
      ? chargeButton() + (shop ? '<button type="button" class="wk-line" data-act="show">Показать</button>' : '')
      : w.at === 'reserve' ? '<button type="button" class="sw-go" data-act="place">Поставить</button>'
      : '<button type="button" class="sw-go" data-act="show">Показать</button>';
    const top = `<h2>${WORKERS[w.role].name}</h2><p class="wk-hint">ур. ${w.level} · ${placeName(w)}</p>
      <div class="wk-facts" data-scroll="facts">${facts}${note ? `<p class="wk-why" role="status">${note}</p>` : ''}</div>`;
    // издалека работника Свалки не разобрать и не зарядить: только проведать
    if (farAway(s(), w)) return `${top}<div class="wk-main-btn">${visitButton()}</div>`;
    return `${top}
      <p class="wk-need">Для улучшения нужны детали 2-го уровня</p>
      <div class="wk-pair">
        <button type="button" class="wk-up" disabled aria-label="Улучшить: нужны детали 2-го уровня">${LOCK_SVG}Улучшить</button>
        <button type="button" class="wk-danger" data-act="scrap">Разобрать</button>
      </div>
      <div class="wk-main-btn">${main}</div>${master ? noBattery() : ''}`;
  }

  function listHtml(): string {
    const list = inTab(tab);
    const builder = tab === 'master' && builderShown();
    const ids = [...list.map((w) => w.id), ...(builder ? [BUILDER] : [])];
    if (!ids.includes(picked)) {
      picked = ids[0] ?? '';
      scrap = false;
    }
    const tabs = (['gather', 'master'] as Tab[]).map((t) =>
      `<button type="button" role="tab" data-tab="${t}" aria-selected="${t === tab}">${t === 'gather' ? 'Добытчики' : 'Мастера'}</button>`).join('');
    const empty = tab === 'gather' ? 'Пока никого. Собери работника на станке' : 'Мастеров пока нет';
    const keys = device.touch ? '' : '<footer class="wk-keys"><span><kbd>Esc</kbd> Назад</span><span><kbd>Q</kbd> <kbd>E</kbd> Вкладки</span></footer>';
    const w = worker();
    const ask = scrap && w ? `<div class="wk-veil" data-act="keep"><div class="wk-dialog" role="dialog" aria-label="Разобрать ${accusative(w.role)}?">
        <b>Разобрать ${accusative(w.role)}?</b><p>Вернётся половина деталей каждого вида, минимум одна. Ядро и материалы не вернутся.</p>
        <div><button type="button" class="sw-go" data-act="keep">Оставить</button><button type="button" class="wk-danger" data-act="doscrap">Разобрать</button></div>
      </div></div>` : '';
    return `${header({ title: 'Работники', back: true, close: true, credits: s().credits })}
      <nav class="wk-tabs" role="tablist">${tabs}</nav>
      <div class="wk-main list">
        <div class="wk-list" data-scroll="list">${list.map(rowHtml).join('')}${builder ? builderRow() : ''}${ids.length ? '' : `<p class="wk-empty">${empty}</p>`}</div>
        ${ids.length ? `<aside class="wk-side">${listPanel()}</aside>` : ''}
      </div>${keys}${ask}`;
  }

  // ---------- карточка во дворе ----------
  function cardHtml(w: Worker): string {
    const top = `<div class="wk-cardtop"><span><b>${WORKERS[w.role].name}</b><small>ур. ${w.level}</small></span>
      <button type="button" class="sw-ico" data-act="close" aria-label="Закрыть">${ui('close', 16)}</button></div>`;
    // мастер не добывает и не переставляется: у него заряд и очередь мастерской
    const master = !isGatherer(w);
    // в списке о пустом кольце говорит строка слева, в карточке — отдельный факт
    const facts = chargeFact(w) + (master ? queueFact(w) : (dry(s(), w) ? fact('Рядом', 'пусто', 'warn') : '') + pileFact(w)) + batFact();
    if (farAway(s(), w)) return `${top}${facts}<div class="wk-main-btn">${visitButton()}</div>`;
    return `${top}${facts}
      <div class="wk-main-btn">${chargeButton()}</div>
      ${noBattery()}
      ${note ? `<p class="wk-why" role="status">${note}</p>` : ''}
      ${master ? '' : `<div class="wk-pair"><button type="button" class="wk-line" data-act="collect">Забрать</button><button type="button" class="wk-line" data-act="place">${MOVE_SVG}Переставить</button></div>`}`;
  }

  // ---------- отрисовка ----------
  function render(force = false) {
    const box = view === 'card' ? card : win.box;
    if (view === 'card' ? veil.hidden : !win.isOpen) return;
    const w = worker();
    if (view === 'card' && !w) return close();
    const html = view === 'card' ? cardHtml(w!) : view === 'rig' ? rigHtml() : listHtml();
    if (!force && html === shown) return;
    shown = html;
    const scroll = new Map([...box.querySelectorAll<HTMLElement>('[data-scroll]')].map((el) => [el.dataset.scroll!, el.scrollTop]));
    const focus = box.contains(document.activeElement) ? keyOf(document.activeElement as HTMLElement) : '';
    box.innerHTML = html;
    if (view !== 'card') box.setAttribute('aria-label', view === 'rig' ? BUILDING_NAME.assembly_rig : 'Работники');
    for (const el of box.querySelectorAll<HTMLElement>('[data-scroll]')) el.scrollTop = scroll.get(el.dataset.scroll!) ?? 0;
    if (focus) [...box.querySelectorAll<HTMLElement>('button')].find((b) => keyOf(b) === focus)?.focus({ preventScroll: true });
  }
  const keyOf = (el: HTMLElement) => [el.dataset.act, el.dataset.role, el.dataset.id, el.dataset.tab].join('|');

  function show(next: typeof view) {
    pressed = false;
    if (next !== 'card') {
      veil.hidden = true;
      win.show();
    } else {
      win.hide();
      veil.hidden = false;
      document.body.classList.add('cw-open');
    }
    view = next;
    scrap = false;
    note = '';
    shown = '';
    clearInterval(timer);
    timer = window.setInterval(() => render(), 500);
    render(true);
  }

  function close() {
    clearInterval(timer);
    win.hide();
    if (!veil.hidden) {
      veil.hidden = true;
      document.body.classList.remove('cw-open');
      d.show('');
    }
  }

  function back() {
    if (scrap) {
      scrap = false;
      render(true);
    } else close();
  }

  function act(el: HTMLElement) {
    const what = el.dataset.act;
    note = '';
    if (what === 'close' || what === 'back') return close();
    if (what === 'upgrade') {
      close();
      return d.upgrade();
    }
    if (what === 'where') {
      const id = el.dataset.res as ResourceId;
      close();
      aimCraft(id);
      d.where(id, itemLinks(id));
      return aimCraft(null);
    }
    if (what === 'show' || what === 'place') {
      const id = picked;
      close();
      return what === 'show' ? d.show(id) : d.place(id);
    }
    if (what === 'visit') {
      close();
      return goVisit(d.save, () => d.visit!());
    }
    if (what === 'scrap') scrap = true;
    else if (what === 'keep') scrap = false;
    else if (what === 'assemble') {
      const r = d.save.act({ t: 'assemble', role });
      if (r.t === 'assemble' && !r.ok) note = WHY[r.reason];
      d.changed();
    } else if (what === 'take') {
      quiet = performance.now() + 500;
      const r = d.save.act({ t: 'assembled' });
      if (r.t === 'assembled' && r.ok) d.say(`${WORKERS[role].name}: ${WORKERS[role].workshop && s().staff.some((w) => w.role === role && workshopOf(w)) ? 'в мастерской' : 'в резерве'}`);
      d.changed();
    } else if (what === 'doscrap') {
      void play('ui_confirm');
      scrap = false;
      d.save.act({ t: 'scrap_worker', id: picked });
      d.changed();
    } else if (what === 'charge') {
      quiet = performance.now() + 500;
      const r = d.save.act({ t: 'charge_worker', id: picked });
      if (r.t === 'charge_worker' && !r.ok) note = WHY[r.reason];
      else if (r.t === 'charge_worker' && r.ok && r.taken && Object.keys(r.taken).length) d.say(`На склад: ${yieldText(r.taken)}`);
      d.changed();
    } else if (what === 'collect') {
      const r = d.save.act({ t: 'collect_worker', id: picked });
      if (r.t === 'collect_worker' && Object.keys(r.taken).length) d.say(`На склад: ${yieldText(r.taken)}`);
      d.changed();
    }
    render(true);
  }

  function click(e: Event) {
    const t = e.target as HTMLElement;
    if (t === veil) return pressed ? close() : undefined;
    // подложка вопроса закрывает его только тапом мимо самого вопроса
    if (t.closest('.wk-dialog') && !t.closest('button')) return;
    const el = t.closest<HTMLElement>('button, .wk-veil');
    if (!el || (el as HTMLButtonElement).disabled || performance.now() < quiet) return;
    const { act: what, role: r, id, tab: tb } = el.dataset;
    if (what) return act(el);
    note = '';
    if (r) role = r as WorkerRole;
    else if (id) picked = id;
    else if (tb) {
      if (tb !== tab) void play('ui_tab');
      tab = tb as Tab;
    }
    render(true);
  }
  win.box.addEventListener('click', click);
  veil.addEventListener('click', click);

  // пока окно открыто, клавиши двора молчат
  addEventListener('keydown', (e) => {
    const cardOpen = !veil.hidden;
    if (!win.isOpen && !cardOpen) return;
    e.stopImmediatePropagation();
    if (e.code === 'Escape') {
      e.preventDefault();
      return back();
    }
    const root = cardOpen ? card : win.box;
    const press = (sel: string) => root.querySelector<HTMLButtonElement>(sel)?.click();
    if (view === 'list' && !scrap && (e.code === 'KeyQ' || e.code === 'KeyE')) press(`[data-tab="${tab === 'gather' ? 'master' : 'gather'}"]`);
    else if (view === 'rig' && e.code.startsWith('Arrow')) {
      const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -2, ArrowDown: 2 }[e.code as 'ArrowLeft'];
      const next = ROLES[ROLES.indexOf(role) + step];
      if (next) press(`[data-role="${next}"]`);
    } else if (view === 'rig' && e.code === 'Enter') press('[data-act="assemble"], [data-act="take"]');
    else return;
    e.preventDefault();
  }, true);

  device.onChange(() => render(true));

  return {
    openRig(r) {
      role = r ?? s().assembly?.role ?? ROLES[0];
      show('rig');
    },
    openList() {
      tab = 'gather';
      picked = '';
      show('list');
    },
    openCard(id) {
      picked = id;
      show('card');
    },
    close,
    get isOpen() {
      return win.isOpen || !veil.hidden;
    },
  };
}
