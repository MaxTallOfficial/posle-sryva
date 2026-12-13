// Окно «Настройки» (ТЗ «Склад и настройки», раздел 2). Интерфейс 2.0: макеты C_settings, _screen, _graphics,
// _controls, _account и C_settings_pc. Слева разделы, справа настройки. Всё применяется сразу (prefs.ts).
import { play } from '../audio';
import { device } from '../device';
import pkg from '../../package.json';
import { DEFAULTS, TEXT_SIZES, fps, prefs, quality, setPrefs, type Prefs } from './prefs';
import { SET_ICONS } from './settingsIcons';
import { askAccount } from './account';
import { PLAYER_NAME_MAX, playerName, type Action, type Shelter } from '../sim/index.ts';
import { bindScale } from './winScale';
import './theme.css';
import './menu.css';

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const SETT = {
  title: 'Настройки',
  back: 'Назад в меню',
  close: 'Закрыть',
  reset: 'Сбросить',
  on: 'Вкл.',
  off: 'Выкл.',
  auto: 'авто',
  mute: (what: string, v: number) => `${what}: ${v}. ${v ? 'Выключить' : 'Включить'}`,
  sec: { sound: 'Звук', screen: 'Экран', graphics: 'Графика', control: 'Управление', account: 'Аккаунт' },
  vol: 'Общая громкость',
  music: 'Музыка',
  sfx: 'Эффекты',
  voice: 'Голоса и радио',
  bg: 'Звук в фоне',
  text: 'Размер текста',
  sample: 'Картофель созрел. Грядки ждут',
  ui: 'Размер интерфейса',
  calm: 'Меньше тряски',
  soft: 'Меньше вспышек',
  quality: 'Качество',
  q: { high: 'Высокое', mid: 'Среднее', low: 'Низкое' },
  lowQuality: 'На низком нет теней: для слабых телефонов.',
  fps: 'Кадров в секунду',
  vibe: 'Вибрация',
  follow: 'Камера за героем',
  name: 'Имя',
  giveLead: 'Продолжить на другом телефоне или компьютере',
  transfer: 'Перенести игру',
  takeLead: 'Уже есть убежище на другом устройстве',
  take: 'Войти по коду',
  transferHint: 'Убежище на этом устройстве заменится',
  version: (v: string) => `Версия ${v}`,
};

type Section = keyof typeof SETT.sec;
const SECTIONS: Section[] = ['sound', 'screen', 'graphics', 'control', 'account'];
const SECTION_KEYS: Record<Section, (keyof Prefs)[]> = {
  sound: ['vol', 'music', 'sfx', 'voice', 'bg'],
  screen: ['text', 'ui', 'calm', 'soft'],
  graphics: ['quality', 'fps'],
  control: ['vibe', 'follow'],
  account: [],
};

const kbd = (k: string) => `<kbd>${k}</kbd>`;

export interface SettingsWindow {
  open(section?: Section): void;
  close(): void;
  readonly isOpen: boolean;
}

/** Сохранение — для строки имени на вкладке «Аккаунт»; без него строки нет */
export interface NameSave {
  readonly shelter: Shelter;
  act(a: Action): unknown;
  save(): void;
}

export function createSettings(root: HTMLElement, d: { back(): void; transfer(): void; save?: NameSave }): SettingsWindow {
  const layer = document.createElement('div');
  layer.className = 'uw-layer st-layer';
  layer.hidden = true;
  const box = document.createElement('div');
  box.className = 'uw st';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', SETT.title);
  layer.append(box);
  root.append(layer);
  bindScale(box);
  layer.addEventListener('pointerdown', (e) => e.stopPropagation());

  let sec: Section = 'sound';
  /** громкость до «без звука» — чтобы тап по числу вернул её */
  const before: Partial<Record<keyof Prefs, number>> = {};

  const toggle = (k: keyof Prefs, label: string) => {
    const on = !!prefs[k];
    return `<div class="st-row"><span class="st-lab">${label}</span>
      <button type="button" class="st-sw${on ? ' on' : ''}" role="switch" aria-checked="${on}" aria-label="${label}" data-sw="${k}"><i></i></button></div>`;
  };
  const slider = (k: keyof Prefs, label: string, min: number, max: number, unit = '', mute = false) => {
    const v = prefs[k] as number;
    const val = mute
      ? `<button type="button" class="st-val${v ? '' : ' off'}" data-mute="${k}" aria-label="${SETT.mute(label, v)}"><b>${v}</b></button>`
      : `<span class="st-val"><b>${v}</b>${unit}</span>`;
    return `<div class="st-row"><span class="st-lab fix">${label}</span>
      <input type="range" class="st-range" min="${min}" max="${max}" step="5" value="${v}" data-range="${k}" aria-label="${label}" style="--p:${((v - min) / (max - min)) * 100}%">${val}</div>`;
  };
  const segs = <T extends string | number>(k: keyof Prefs, label: string, opts: { v: T; t: string }[], cur: T, wide = false) =>
    `<div class="st-row wrap"><span class="st-lab">${label}</span><span class="st-seg${wide ? ' wide' : ''}" role="radiogroup" aria-label="${label}">${opts
      .map((o) => `<button type="button" role="radio" aria-checked="${o.v === cur}" data-seg="${k}" data-v="${o.v}">${o.t}</button>`)
      .join('')}</span></div>`;

  function body(): string {
    switch (sec) {
      case 'sound':
        return slider('vol', SETT.vol, 0, 100, '', true) + slider('music', SETT.music, 0, 100, '', true) +
          slider('sfx', SETT.sfx, 0, 100, '', true) + slider('voice', SETT.voice, 0, 100, '', true) + toggle('bg', SETT.bg);
      case 'screen':
        return segs('text', SETT.text, TEXT_SIZES.map((v) => ({ v, t: `${v}&nbsp;%` })), prefs.text) +
          `<p class="st-note">${SETT.sample}</p>` +
          slider('ui', SETT.ui, 80, 120, '&nbsp;%') + toggle('calm', SETT.calm) + toggle('soft', SETT.soft);
      case 'graphics':
        return segs('quality', SETT.quality, (['high', 'mid', 'low'] as const).map((v) => ({ v, t: SETT.q[v] })), quality(), true) +
          `<p class="st-note">${SETT.lowQuality}</p>` +
          segs('fps', SETT.fps, ([30, 60] as const).map((v) => ({ v, t: String(v) })), fps(), true);
      case 'control':
        return (device.touch ? toggle('vibe', SETT.vibe) : '') + toggle('follow', SETT.follow);
      case 'account':
        return (d.save ? `<label class="st-row st-name"><span class="st-lab">${SETT.name}</span>
          <input class="st-input" data-name="player" maxlength="${PLAYER_NAME_MAX}" autocomplete="off" enterkeyhint="done"></label>` : '') +
          `<p class="st-lead">${SETT.giveLead}</p>
          <button type="button" class="uw-lb" data-act="give">${SETT.transfer}</button>
          <p class="st-lead next">${SETT.takeLead}</p>
          <button type="button" class="uw-gb" data-act="take">${SETT.take}</button>
          <p class="st-hint">${SETT.transferHint}</p>
          <p class="st-ver">${SETT.version(pkg.version)}</p>`;
    }
  }

  function render() {
    const focused = (document.activeElement as HTMLElement | null)?.dataset;
    const refocus = focused && box.contains(document.activeElement) ? Object.entries(focused).map(([k, v]) => `[data-${k.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase())}="${v}"]`).join('') : '';
    const canReset = SECTION_KEYS[sec].some((k) => prefs[k] !== DEFAULTS[k]);
    box.innerHTML = `
      <header class="uw-top">
        <button type="button" class="uw-back" data-act="back" aria-label="${SETT.back}">←</button>
        <h1>${SETT.title}</h1>
        <button type="button" class="uw-close" data-act="close" aria-label="${SETT.close}">×</button>
      </header>
      <nav class="st-secs" role="tablist">${SECTIONS.map((s) => `<button type="button" role="tab" aria-selected="${s === sec}" data-sec="${s}">${SET_ICONS[s]}<span>${SETT.sec[s]}</span></button>`).join('')}</nav>
      <div class="st-body" role="tabpanel">${body()}${SECTION_KEYS[sec].length
        ? `<button type="button" class="st-reset" data-act="reset" ${canReset ? '' : 'disabled'}><span>${SETT.reset}</span>${kbd('R')}</button>`
        : ''}</div>
      <div class="st-keys">${kbd('Esc')}<span>${SETT.back}</span></div>`;
    const input = box.querySelector<HTMLInputElement>('.st-input');
    if (input) input.value = playerName(d.save!.shelter);
    if (refocus) box.querySelector<HTMLElement>(refocus)?.focus();
  }

  box.addEventListener('input', (e) => {
    const t = e.target as HTMLInputElement;
    const k = t.dataset.range as keyof Prefs | undefined;
    if (!k) return;
    const v = Number(t.value);
    void play('ui_slider');
    t.style.setProperty('--p', `${((v - Number(t.min)) / (Number(t.max) - Number(t.min))) * 100}%`);
    const val = t.nextElementSibling?.querySelector('b');
    if (val) val.textContent = String(v);
    setPrefs({ [k]: v } as Partial<Prefs>);
  });
  /** Имя из поля — в сохранение; пустое поле вернёт «Выживший» */
  function commitName() {
    const input = box.querySelector<HTMLInputElement>('.st-input');
    if (!input || !d.save || input.value === playerName(d.save.shelter)) return;
    d.save.act({ t: 'player_name', name: input.value });
    d.save.save();
    input.value = playerName(d.save.shelter);
  }
  box.addEventListener('change', (e) => {
    const t = e.target as HTMLElement;
    if (t.dataset.range) render();
    else if (t.classList.contains('st-input')) commitName();
  });
  // набор имени не должен двигать героя
  box.addEventListener('keydown', (e) => {
    const t = e.target as HTMLElement;
    if (!t.classList.contains('st-input')) return;
    e.stopPropagation();
    if (e.code === 'Enter') t.blur();
  });
  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const ds = b.dataset;
    if (ds.sec) {
      if (ds.sec !== sec) void play('ui_tab');
      sec = ds.sec as Section;
    }
    else if (ds.sw) setPrefs({ [ds.sw]: !prefs[ds.sw as keyof Prefs] } as Partial<Prefs>);
    else if (ds.seg) {
      const k = ds.seg as keyof Prefs;
      setPrefs({ [k]: typeof DEFAULTS[k] === 'number' || k === 'fps' ? Number(ds.v) : ds.v } as Partial<Prefs>);
    } else if (ds.mute) {
      const k = ds.mute as keyof Prefs;
      const v = prefs[k] as number;
      if (v) before[k] = v;
      setPrefs({ [k]: v ? 0 : before[k] || (DEFAULTS[k] as number) } as Partial<Prefs>);
    } else if (ds.act === 'back') return back();
    else if (ds.act === 'close') return close();
    else if (ds.act === 'reset') reset();
    else if (ds.act === 'give' || ds.act === 'take') {
      close();
      askAccount(ds.act, () => open('account'));
      return d.transfer();
    }
    render();
  });

  function reset() {
    const patch: Partial<Prefs> = {};
    for (const k of SECTION_KEYS[sec]) (patch as Record<string, unknown>)[k] = DEFAULTS[k];
    setPrefs(patch);
  }
  function back() {
    close();
    d.back();
  }

  addEventListener('keydown', (e) => {
    if (layer.hidden) return;
    const typing = (e.target as HTMLElement).matches?.('input:not([type=range])');
    if (e.code === 'Escape') back();
    else if (typing) return;
    else if (e.code === 'KeyQ' || e.code === 'KeyE') {
      const i = SECTIONS.indexOf(sec) + (e.code === 'KeyE' ? 1 : -1);
      sec = SECTIONS[(i + SECTIONS.length) % SECTIONS.length];
      void play('ui_tab');
      render();
    } else if (e.code === 'KeyR' && SECTION_KEYS[sec].length) {
      reset();
      render();
    } else if (e.code === 'ArrowDown' || e.code === 'ArrowUp') {
      const items = [...box.querySelectorAll<HTMLElement>('.st-body button, .st-body input')];
      const i = items.indexOf(document.activeElement as HTMLElement);
      items[Math.max(0, Math.min(items.length - 1, i + (e.code === 'ArrowDown' ? 1 : -1)))]?.focus();
    } else return;
    e.preventDefault();
    e.stopImmediatePropagation();
  }, true);

  function open(s?: Section) {
    if (s) sec = s;
    layer.hidden = false;
    document.body.classList.add('mn-open');
    render();
  }
  function close() {
    commitName();
    layer.hidden = true;
    document.body.classList.remove('mn-open');
  }
  return {
    open,
    close,
    get isOpen() {
      return !layer.hidden;
    },
  };
}
