// Кнопка действия (телефон) и бирка «[E] Глагол» (ПК) — design/ТЗ — кнопка действия.md §3.3–3.4.
// Каждый кадр читает action.current(); по касанию press(), по отпусканию и pointercancel — release().
// Один компонент на двор, гостей и вылазку: в бою с атакой — 64 px над ней, иначе 84 px на её месте.
import { action, type ActionView } from '../action';
import { device } from '../device';
import { prefs } from './prefs';
import { actionIcon } from './actionIcons';
import './theme.css';
import './actionButton.css';

export interface ActionSource {
  current(): ActionView | null;
  press(): void;
  release(): void;
}

/** цель вне action.ts (клады в гостях): берётся, только когда своей цели у action нет */
let side: ActionSource | null = null;
export function sideAction(source: ActionSource): void {
  side = source;
}

const MARKUP = `
<div class="ab-dock">
  <span class="ab-cap" aria-hidden="true"></span>
  <button type="button" class="ab-btn"><svg class="ab-ring" viewBox="0 0 94 94" aria-hidden="true"><circle class="track" cx="47" cy="47" r="44.5"/><circle class="fill" cx="47" cy="47" r="44.5" pathLength="100"/></svg><span class="ab-icon"></span><span class="ab-verb"></span></button>
</div>
<div class="ab-tag"><span class="ab-key"><svg class="ab-ring" viewBox="0 0 34 34" aria-hidden="true"><circle class="track" cx="17" cy="17" r="15"/><circle class="fill" cx="17" cy="17" r="15" pathLength="100"/></svg><kbd>E</kbd></span><span class="ab-word"></span></div>`;

let made = false;

export function createActionButton(): void {
  if (made) return;
  made = true;
  const root = document.createElement('div');
  root.className = 'ab';
  root.innerHTML = MARKUP;
  document.body.append(root);
  const $ = <T extends Element = HTMLElement>(sel: string) => root.querySelector(sel) as unknown as T;
  const btn = $<HTMLButtonElement>('.ab-btn'), icon = $('.ab-icon'), verb = $('.ab-verb'), cap = $('.ab-cap'), tag = $('.ab-tag'), word = $('.ab-word');

  // ---------- касание: в стик и камеру не проходит; отпускание ловим по всему окну — кнопка может успеть пропасть ----------
  let source: ActionSource = action;
  let held: { id: number; from: ActionSource } | null = null;
  btn.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.button !== 0 || held) return;
    e.preventDefault();
    held = { id: e.pointerId, from: source };
    btn.classList.add('held');
    source.press();
  });
  const lift = (e: PointerEvent) => {
    if (!held || e.pointerId !== held.id) return;
    held.from.release();
    held = null;
    btn.classList.remove('held');
  };
  addEventListener('pointerup', lift, true);
  addEventListener('pointercancel', lift, true);
  // с клавиатуры (фокус и Enter): нажал и отпустил сразу
  btn.addEventListener('click', (e) => {
    if (e.detail !== 0) return;
    source.press();
    source.release();
  });
  btn.addEventListener('contextmenu', (e) => e.preventDefault());

  const seen: Record<string, string> = {};
  const on = (key: string, value: string | number | boolean, apply: () => void) => {
    const v = String(value);
    if (seen[key] === v) return;
    seen[key] = v;
    apply();
  };

  const frame = () => {
    requestAnimationFrame(frame);
    let view = action.current();
    source = action;
    if (!view && side) {
      view = side.current();
      source = side;
    }
    const pc = !device.touch;
    on('pc', pc, () => root.classList.toggle('pc', pc));
    // на ПК кнопки нет — бирка над целью; цель за краем экрана — без бирки
    const shown = !!view && (!pc || !!view.at);
    on('on', shown, () => root.classList.toggle('on', shown));
    // «Забрать всё» над кнопкой лишняя, когда готовое одно и оно же под кнопкой (hud.css)
    const take = !pc && view?.kind === 'take';
    on('take', take, () => document.body.classList.toggle('ab-take', take));
    if (!view) return;
    const combat = !!document.querySelector('.sh:not([hidden])');
    on('combat', combat, () => root.classList.toggle('combat', combat));
    // масштаб тот же, что у HUD под кнопкой (hud.ts и sortieHud.ts), чтобы она стояла в один ряд с его кнопками
    const k = Math.min(1.6, innerWidth / 844, innerHeight / 390), ui = prefs.ui / 100;
    const s = combat ? Math.max(1, k * ui) : Math.max(1, k) * ui;
    on('s', s.toFixed(4), () => root.style.setProperty('--s', s.toFixed(4)));
    const { kind, verb: text } = view;
    on('kind', `${kind}|${text}`, () => {
      icon.innerHTML = actionIcon(kind);
      verb.textContent = cap.textContent = word.textContent = text;
      btn.classList.toggle('long', text.includes(' '));
      btn.setAttribute('aria-label', text);
    });
    const p = Math.round(Math.min(1, Math.max(0, view.progress)) * 100);
    on('ring', `${p}|${!!view.holdSec}`, () => {
      root.classList.toggle('ring', p > 0 || !!view.holdSec);
      root.style.setProperty('--p', String(p));
    });
    if (pc && view.at) {
      const x = Math.round(Math.min(innerWidth - 80, Math.max(80, view.at.x))), y = Math.round(Math.max(96, view.at.y));
      on('at', `${x},${y}`, () => (tag.style.translate = `${x}px ${y}px`));
    }
  };
  requestAnimationFrame(frame);
}
