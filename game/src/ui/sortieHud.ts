// HUD вылазки, Интерфейс 2.0, вариант C «Прибор и одна кнопка»: ui-lab/ui2 C_sortie2_c, _bleed, _hp50, _hp1, _pc.
// Сытость и «Поесть» — ТЗ этапа 2, §1. Показано только то, что есть в CombatView; остальные места макета пустые (см. ТЗ боя), чтобы потом ничего не переезжало.
// Обесцвечивание мира делает healthFx.ts, кольцо и полоски машин — сцена.
import { STICK_ZONE, stickHome } from './stick';
import { play } from '../audio';
import './theme.css';
import './sortieHud.css';
import type { CombatActions, CombatHud, CombatView } from '../sortieScene';
import { AMMO, HEAL_ITEM, KIT_ID, MAX_FOOD, POCKETS, RESOURCES, registry } from '../sim';
import { device } from '../device';
import { ui } from './hudIcons';
import { itemArt } from './itemArt';
import { carried } from './carried';
import { onPrefs, prefs } from './prefs';
import { makeRepairPick } from './repairPick';

const TONIC_ID = 'med_tonic';
const WEAPON_ICONS = import.meta.glob<string>('../../../art/export/icons/{wpn,gun}_*_128.png', { eager: true, query: '?url', import: 'default' });
const weaponIcon = (id: string): string => registry().icons[id] ?? WEAPON_ICONS[`../../../art/export/icons/${id}_128.png`] ?? '';
const healIcon = (id: string): string => registry().icons[id] ?? `${import.meta.env.BASE_URL}ui/${id}.png`;
const nameOf = (id: string): string => (RESOURCES as Record<string, { name: string } | undefined>)[id]?.name ?? id;

/** «Взять мачете», «Взять трубу»; длинное имя — по последнему слову («топор»), иначе не влезает в кнопку. */
function takeLabel(id: string): string {
  const full = nameOf(id).toLowerCase();
  const short = full.length > 9 ? full.split(' ').pop()! : full;
  return `Взять ${short.replace(/а$/, 'у').replace(/я$/, 'ю')}`;
}

// пороги плашки: красная полоса и «почти нет» ниже 30 % (ТЗ боя), «половина» — от 50 %
const LOW = 0.3, HALF = 0.5;
/** ремнабор в кармане подсвечен, когда у оружия в руке осталась меньшая доля прочности */
const KIT_URGE = 0.2;
const STICK_R = 52, STICK_DEAD = 10; // как в ui/stick.ts

const svg = (box: string, body: string, attrs = '') => `<svg viewBox="${box}" aria-hidden="true"${attrs}>${body}</svg>`;
const HEART = svg('0 0 32 32', '<path d="M16 28C8 22 3 17.4 3 11.6A6.4 6.4 0 0 1 16 8a6.4 6.4 0 0 1 13 3.6C29 17.4 24 22 16 28z" fill="#EEF3F8"/><path d="M7 11.4a3.6 3.6 0 0 1 3-3.4" stroke="#8291A5" stroke-width="1.6" fill="none" stroke-linecap="round"/>');
const DROP = svg('0 0 32 32', '<path d="M16 3c4.6 6.4 8 11 8 15.4a8 8 0 0 1-16 0C8 14 11.4 9.4 16 3z" fill="#FF5A5F"/><path d="M12 18.6a4 4 0 0 0 3 3.6" stroke="#FFC2C4" stroke-width="1.6" fill="none" stroke-linecap="round"/>');
const FOOD = svg('0 0 32 32', '<path d="M3 15h26c0 7-5.4 12-13 12S3 22 3 15z" fill="#D9B36C"/><path d="M8 13c0-4 3.6-7 8-7s8 3 8 7z" fill="#9A6234"/><path d="M6 18.4c1.4 3.4 4.4 5.6 8 6" stroke="#F1D9A6" stroke-width="1.6" fill="none" stroke-linecap="round"/>');
const SWAP_CARD = svg('0 0 32 32', '<path d="M3 9h17V4l9 7-9 7v-5H3z" fill="#DCE4EC"/><path d="M29 23H12v5l-9-7 9-7v5h17z" fill="#8291A5"/>');
const SWAP_BTN = svg('0 0 16 16', '<path d="M2 5h10M9.5 2 13 5l-3.5 3M14 11H4M6.5 8 3 11l3.5 3" fill="none" stroke="#EEF3F8" stroke-width="1.6"/>');

const PAUSE = svg('0 0 32 32', '<path d="M9 7h5v18H9zM18 7h5v18h-5z" fill="#DCE4EC"/>');

const POCKET = `<button type="button" class="sh-pocket"><img alt="" hidden><span class="sh-drop" aria-hidden="true" hidden>${DROP}</span></button>`;

const MARKUP = `
<div class="sh-bl" aria-hidden="true" hidden></div>
<button type="button" class="sh-pause" aria-label="Меню вылазки">${PAUSE}</button>
<button type="button" class="sh-bag" aria-label="Рюкзак">${ui('bag', 22)}<span class="sh-bag-t"><span>Рюкзак</span><span class="sh-bag-n" hidden></span></span><kbd class="m">Tab</kbd></button>
<button type="button" class="sh-eat" hidden><img alt=""><span><span>Поесть</span><small></small></span><kbd>V</kbd></button>
<div class="sh-stick" aria-hidden="true"><i></i></div>
<div class="sh-food" role="img"><span class="sh-bar"></span>${FOOD}<span>Еда</span></div>
<div class="sh-hp" role="img"><span class="sh-bar"></span>${HEART}<span>Жизнь</span></div>
<div class="sh-state" role="status" hidden></div>
<div class="sh-buffs" hidden></div>
<button type="button" class="sh-swap">${SWAP_BTN}<img alt=""><span></span></button>
<div class="sh-pockets" role="group" aria-label="Карманы">${POCKET.repeat(POCKETS)}</div>
<button type="button" class="sh-attack"><img alt=""><span class="m"></span></button>
<button type="button" class="sh-crouch" aria-pressed="false">Пригнуться<kbd>C</kbd></button>
<button type="button" class="sh-card"><span class="sh-key" aria-hidden="true">Q</span><img class="now" alt=""><span class="mid"><span class="m num"></span><span class="hint">${SWAP_CARD}</span></span><img class="next" alt=""></button>
<div class="sh-modal" hidden>
<div class="sh-menu" role="dialog" aria-label="Меню вылазки"><h2>Меню вылазки</h2><button type="button" class="sh-yes sh-go">Продолжить</button><button type="button" class="sh-no sh-quit">Уйти</button></div>
<div class="sh-ask" role="alertdialog" aria-label="Уйти с вылазки?" hidden><h2>Уйти с вылазки?</h2><p>Найденное останется на&nbsp;теле у&nbsp;места.<br>Потраченные патроны и&nbsp;лекарства не&nbsp;вернутся, износ&nbsp;останется</p><div><button type="button" class="sh-no sh-leave">Уйти</button><button type="button" class="sh-yes sh-stay">Остаться</button></div></div>
</div>`;

/** Кнопка боя: срабатывает по нажатию (click у второго пальца, пока первый на стике, не приходит); click — для клавиатуры. */
function press(el: HTMLElement, fn: () => void): void {
  el.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    e.preventDefault(); // без фокуса: пробел остаётся ударом, а не повтором кнопки
    fn();
  });
  el.addEventListener('click', (e) => { if (e.detail === 0) fn(); });
}

export function makeSortieHud(actions: CombatActions): CombatHud {
  const root = document.createElement('div');
  root.className = 'sh';
  root.hidden = true;
  root.innerHTML = MARKUP;
  document.body.append(root);

  const $ = <T extends Element = HTMLElement>(sel: string) => root.querySelector(sel) as unknown as T;
  const veil = $('.sh-bl'), stick = $('.sh-stick'), knob = $('.sh-stick i');
  const hpBox = $('.sh-hp'), bar = $('.sh-hp .sh-bar'), state = $('.sh-state');
  const foodBox = $('.sh-food'), foodBar = $('.sh-food .sh-bar'), eat = $<HTMLButtonElement>('.sh-eat'), buffs = $('.sh-buffs');
  press(eat, () => actions.onEat());
  const swap = $<HTMLButtonElement>('.sh-swap'), card = $<HTMLButtonElement>('.sh-card'), attack = $('.sh-attack');
  const pockets = [...root.querySelectorAll<HTMLButtonElement>('.sh-pocket')];
  pockets.forEach((btn, i) => {
    btn.dataset.k = String(i + 3); // клавиши 3–6 слушает сцена
    btn.setAttribute('aria-keyshortcuts', btn.dataset.k);
    press(btn, () => actions.onPocket(i));
  });
  const crouch = $('.sh-crouch');
  const pick = makeRepairPick(root, (slot) => actions.onKit(slot));

  press(attack, () => actions.onAttack());
  // держат кнопку — удары подряд (ТЗ «кнопка действия» 3.6); отпускание ловим по всему окну: палец мог уехать
  let swinger = -1;
  attack.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    swinger = e.pointerId;
    actions.onAttackHold(true);
  });
  const letGo = (e: PointerEvent) => {
    if (e.pointerId !== swinger) return;
    swinger = -1;
    actions.onAttackHold(false);
  };
  addEventListener('pointerup', letGo, true);
  addEventListener('pointercancel', letGo, true);
  root.addEventListener('contextmenu', (e) => e.preventDefault()); // долгое касание не открывает меню браузера
  press(swap, () => actions.onSwitch());
  press(card, () => actions.onSwitch());
  press(crouch, () => actions.onCrouch());
  carried.use = (id) => actions.onUse(id);
  const bagBtn = $('.sh-bag');
  press(bagBtn, () => {
    pick.close();
    actions.onBag();
  });
  addEventListener('keydown', (e) => {
    if (e.code !== 'Tab' || e.repeat || root.hidden || !$('.sh-modal').hidden || document.body.classList.contains('cw-open')) return;
    e.preventDefault();
    actions.onBag();
  });

  // ---------- меню вылазки и подтверждение ухода (C_s_pause, C_s_pause_abandon). Бой под ним идёт дальше ----------
  const modal = $('.sh-modal'), menu = $('.sh-menu'), ask = $('.sh-ask');
  const open = (what: 'menu' | 'ask' | null) => {
    modal.hidden = !what;
    menu.hidden = what !== 'menu';
    ask.hidden = what !== 'ask';
  };
  press($('.sh-pause'), () => {
    pick.close();
    open('menu');
  });
  // в окне — обычный click: действие после отпускания пальца, чтобы касание не провалилось в HUD убежища
  $('.sh-go').addEventListener('click', () => open(null));
  $('.sh-quit').addEventListener('click', () => open('ask'));
  $('.sh-stay').addEventListener('click', () => open('menu'));
  $('.sh-leave').addEventListener('click', () => { void play('ui_confirm'); open(null); actions.onLeave(); });
  // Esc при открытом окне закрывает его; при закрытом клавиша, как и раньше, уходит сцене
  addEventListener('keydown', (e) => {
    if (e.code !== 'Escape' || e.repeat || root.hidden || (modal.hidden && document.body.classList.contains('cw-open'))) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (pick.isOpen) return pick.close(); // сначала закрывается «Что чинить?», меню вылазки не открывается
    open(modal.hidden ? 'menu' : ask.hidden ? null : 'menu');
  }, true);

  // ---------- размер и устройство ----------
  let scale = 1;
  const layout = () => {
    const pc = !device.touch;
    const [w, h] = pc ? [1280, 720] : [844, 390];
    // не меньше 1: кнопки не мельче 44 px и поля не меньше 24 px даже в маленьком окне
    scale = Math.max(1, Math.min(1.6, innerWidth / w, innerHeight / h) * (prefs.ui / 100));
    root.style.setProperty('--s', scale.toFixed(4));
    root.classList.toggle('pc', pc);
  };
  addEventListener('resize', layout);
  device.onChange(layout);
  onPrefs(layout);
  layout();

  // ---------- стик под пальцем (только картинка; движение ведёт ui/stick.ts) ----------
  let finger = -1, x0 = 0, y0 = 0, cx = 0, cy = 0, live = false;
  const rest = () => {
    finger = -1;
    live = false;
    stick.style.cssText = knob.style.cssText = '';
  };
  addEventListener('pointerdown', (e) => {
    if (root.hidden || finger >= 0 || e.pointerType === 'mouse' || !(e.target instanceof HTMLCanvasElement)) return;
    const home = stickHome();
    if (!home || Math.hypot(e.clientX - home.x, e.clientY - home.y) > STICK_ZONE) return;
    cx = home.x;
    cy = home.y;
    finger = e.pointerId;
    x0 = e.clientX;
    y0 = e.clientY;
  }, true);
  addEventListener('pointermove', (e) => {
    if (e.pointerId !== finger) return;
    if (!live && Math.hypot(e.clientX - x0, e.clientY - y0) < STICK_DEAD) return;
    live = true;
    const dx = e.clientX - cx, dy = e.clientY - cy;
    const d = Math.hypot(dx, dy);
    const k = d > STICK_R ? STICK_R / d : 1;
    knob.style.cssText = `left:${28 + (dx * k) / scale}px;top:${28 + (dy * k) / scale}px`;
  }, true);
  const lift = (e: PointerEvent) => { if (e.pointerId === finger) rest(); };
  addEventListener('pointerup', lift, true);
  addEventListener('pointercancel', lift, true);

  // ---------- состояние ----------
  const seen: Record<string, string> = {};
  /** менять DOM, только когда значение другое: set зовётся каждый кадр */
  const on = (key: string, value: string | number | boolean, apply: () => void) => {
    const v = String(value);
    if (seen[key] === v) return;
    seen[key] = v;
    apply();
  };

  const setHealth = (view: CombatView) => {
    const share = view.maxHp > 0 ? view.hp / view.maxHp : 0;
    const low = share < LOW;
    const hp = Math.ceil(view.hp);
    on('hp', `${hp}/${view.maxHp}`, () => {
      bar.style.setProperty('--p', `${hp > 0 ? Math.max(4, Math.round(share * 100)) : 0}%`);
      hpBox.setAttribute('aria-label', `Здоровье ${hp} из ${view.maxHp}`);
    });
    on('low', low, () => hpBox.classList.toggle('low', low));
    on('veil', low || view.bleeding, () => (veil.hidden = !(low || view.bleeding)));
    const banner = low ? 'low' : view.bleeding ? 'bleed' : share <= HALF ? 'half' : '';
    on('banner', banner, () => {
      if (banner) void play('ui_warn');
      state.hidden = !banner;
      state.classList.toggle('warn', banner === 'half');
      state.innerHTML = !banner ? '' : banner === 'bleed' ? `${DROP}Кровотечение` : `${HEART}${banner === 'low' ? 'Здоровья почти нет' : 'Здоровья половина'}`;
    });
  };

  const itemIcon = (id: string): string => registry().icons[id] ?? itemArt(id) ?? '';

  const setFood = (view: CombatView) => {
    const food = Math.ceil(view.food);
    on('food', food, () => {
      foodBar.style.setProperty('--p', `${food > 0 ? Math.max(4, Math.round((food / MAX_FOOD) * 100)) : 0}%`);
      foodBox.classList.toggle('low', food <= 0);
      foodBox.setAttribute('aria-label', `Сытость ${food} из ${MAX_FOOD}`);
    });
    on('eat', view.eat ? `${view.eat.id}|${view.eat.count}` : '', () => {
      eat.hidden = !view.eat;
      if (!view.eat) return;
      eat.querySelector('img')!.src = itemIcon(view.eat.id);
      eat.querySelector('small')!.textContent = `${view.eat.count} шт.`;
      eat.setAttribute('aria-label', `Поесть: ${nameOf(view.eat.id)}, ${view.eat.count} шт.`);
    });
    // эффект: значок вещи, которая его даёт, слово и остаток; минуты вверх («3 мин»)
    const list = view.buffs.map((b) => [b.id, Math.ceil(b.left / 60)] as const);
    on('buffs', list.join(), () => {
      buffs.hidden = !list.length;
      buffs.innerHTML = list.map(([id, min]) => {
        const item = Object.values(RESOURCES).find((r) => r.use?.buff === id);
        const name = item?.name ?? id;
        return `<div role="img" aria-label="${name}, ещё ${min} мин"><img src="${item ? itemIcon(item.id) : ''}" alt=""><span><span>${name}</span><small>ещё ${min} мин</small></span></div>`;
      }).join('');
    });
  };

  // карманы: места постоянные (view.slots), кончившаяся вещь гаснет на месте
  const setPockets = (view: CombatView) => {
    const low = view.maxHp > 0 && view.hp / view.maxHp < LOW;
    const tonicMin = Math.ceil((view.buffs.find((b) => b.id === 'hunger_slow')?.left ?? 0) / 60);
    pockets.forEach((btn, i) => {
      const id = view.slots[i] ?? null;
      const n = id ? view.pockets[id] ?? 0 : 0;
      const bleed = n > 0 && id === HEAL_ITEM.bandage && view.bleeding;
      const w = view.weapon;
      const worn = !!w && w.max > 0 && w.durability / w.max < KIT_URGE;
      const urge = n > 0 && ((id === HEAL_ITEM.medkit && low) || (id === KIT_ID && worn));
      const min = id === TONIC_ID ? tonicMin : 0; // остаток словами — в плашке эффекта под полосами
      on(`pocket${i}`, `${id}|${n}|${bleed}|${urge}|${min}`, () => {
        btn.disabled = !id || id === AMMO || n <= 0;
        btn.classList.toggle('still', !id || id === AMMO); // нажимать нечего: пустой карман и патроны
        btn.classList.toggle('off', n <= 0);
        btn.classList.toggle('on', min > 0);
        btn.classList.toggle('urge', urge);
        if (id) btn.dataset.n = String(n);
        else delete btn.dataset.n;
        btn.querySelector<HTMLElement>('.sh-drop')!.hidden = !bleed;
        const img = btn.querySelector('img')!;
        const src = !id ? '' : id === HEAL_ITEM.bandage || id === HEAL_ITEM.medkit ? healIcon(id) : itemIcon(id);
        img.hidden = !src;
        if (src && img.getAttribute('src') !== src) img.src = src;
        const note = `${bleed ? ' Кровотечение — перевяжись' : ''}${min > 0 ? ` Действует, ещё ${min} мин` : ''}`;
        btn.setAttribute('aria-label', `Карман ${i + 1}: ${id ? `${nameOf(id)}, ${n} шт.` : 'пусто'}${note}`);
      });
    });
  };

  // остатки всех карманов отдаёт сцена (pockets); пока поля нет — только то, что HUD знает точно
  const setCarried = (view: CombatView) => {
    carried.items = (view as CombatView & { pockets?: Record<string, number> }).pockets
      ?? { ...view.heals, [TONIC_ID]: view.tonics, ...(view.eat ? { [view.eat.id]: view.eat.count } : {}) };
  };

  const setWeapon = (view: CombatView) => {
    const id = view.weapon?.id ?? '';
    const other = view.weapon2 ?? '';
    // как в макете «2/24»: в обойме / в запасе. view.ammo — все патроны, вместе с теми, что в обойме
    const loaded = view.mag && view.ammo !== null ? Math.min(view.mag.left, view.ammo) : null;
    const spare = loaded === null ? null : view.ammo! - loaded;
    on('weapon', `${id}|${other}|${loaded}|${spare}`, () => {
      const ammo = loaded === null ? '' : `${loaded}<small>/${spare}</small>`;
      const name = id ? nameOf(id).toLowerCase() : '';
      const rounds = ammo ? `, в обойме ${loaded}, в запасе ${spare}` : '';
      const set = (img: HTMLImageElement, item: string) => {
        const src = item ? weaponIcon(item) : '';
        img.hidden = !src;
        if (src && img.getAttribute('src') !== src) img.src = src;
      };
      attack.setAttribute('aria-label', `Атака: ${name}${rounds}`);
      set(attack.querySelector('img')!, id);
      attack.querySelector('span')!.innerHTML = ammo;

      swap.hidden = !other;
      if (other) {
        set(swap.querySelector('img')!, other);
        swap.querySelector('span')!.textContent = takeLabel(other);
        swap.setAttribute('aria-label', `Сменить на ${takeLabel(other).slice('Взять '.length)}`);
      }

      set(card.querySelector<HTMLImageElement>('.now')!, id);
      set(card.querySelector<HTMLImageElement>('.next')!, other);
      card.querySelector('.num')!.innerHTML = ammo;
      card.querySelector<HTMLElement>('.hint')!.hidden = !other;
      card.querySelector<HTMLElement>('.sh-key')!.hidden = !other;
      card.disabled = !other;
      card.setAttribute('aria-label', `${nameOf(id)}${rounds}${other ? `. Нажми — сменить на ${takeLabel(other).slice('Взять '.length)}` : ''}`);
    });
  };

  return {
    repair(i) {
      pick.toggle(i);
    },
    set(view) {
      setHealth(view);
      setWeapon(view);
      pick.set(view.pockets[KIT_ID] ? view.worn : []);
      setFood(view);
      setPockets(view);
      setCarried(view);
      // занято/всего мест — когда сцена их отдаёт; слово «Рюкзак» на кнопке всегда
      const bag = (view as CombatView & { bag?: [used: number, size: number] }).bag;
      on('bag', bag?.join('/') ?? '', () => {
        const n = bagBtn.querySelector<HTMLElement>('.sh-bag-n')!;
        n.hidden = !bag;
        n.textContent = bag ? `${bag[0]} из ${bag[1]}` : '';
        bagBtn.setAttribute('aria-label', bag ? `Рюкзак: занято ${bag[0]} мест из ${bag[1]}` : 'Рюкзак');
      });
      on('crouch', view.crouch, () => crouch.setAttribute('aria-pressed', String(view.crouch)));
    },
    show(visible) {
      root.hidden = !visible;
      rest();
      open(null);
      pick.close();
      if (visible) layout();
    },
  };
}
