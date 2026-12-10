// Окно «Настройки» (ТЗ «Склад и настройки», раздел 2; макет A2): размытый слой поверх мира, без металла и рамок.
// Слева разделы, справа настройки. Всё применяется сразу и хранится на устройстве (prefs.ts).
import { device } from '../device';
import pkg from '../../package.json';
import { DEFAULTS, TEXT_SIZES, fps, prefs, quality, setPrefs, type Prefs } from './prefs';
import { SET_ICONS } from './settingsIcons';
import './menu.css';

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const SETT = {
  title: 'Настройки',
  back: 'Назад в меню',
  reset: 'Сбросить',
  on: 'Вкл',
  off: 'Выкл',
  auto: 'авто',
  mute: (what: string, v: number) => `${what}: ${v}. Нажать — ${v ? 'без звука' : 'вернуть'}`,
  sec: { sound: 'Звук', screen: 'Экран', graphics: 'Графика', control: 'Управление', account: 'Аккаунт' },
  vol: 'Общая громкость',
  music: 'Музыка',
  sfx: 'Эффекты',
  voice: 'Голоса и радио',
  bg: 'Звук в фоне',
  text: 'Размер текста',
  sample: 'Так будет выглядеть текст',
  ui: 'Размер интерфейса',
  calm: 'Меньше тряски',
  soft: 'Меньше вспышек',
  quality: 'Качество',
  q: { high: 'Высокое', mid: 'Среднее', low: 'Низкое' },
  fps: 'Частота кадров',
  vibe: 'Вибрация',
  follow: 'Камера за героем',
  transfer: 'Перенести на другое устройство',
  transferHint: 'Код для входа с телефона или компьютера',
  version: (v: string) => `Версия ${v}`,
  keys: { item: 'пункт', value: 'значение', sections: 'разделы', back: 'назад в меню' },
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

const CHEVRON = '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const CHECK = '<svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const kbd = (k: string) => `<kbd>${k}</kbd>`;

export interface SettingsWindow {
  open(section?: Section): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createSettings(root: HTMLElement, d: { back(): void; transfer(): void }): SettingsWindow {
  const layer = document.createElement('div');
  layer.className = 'mn-layer st-layer';
  layer.hidden = true;
  const box = document.createElement('div');
  box.className = 'st';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', SETT.title);
  layer.append(box);
  root.append(layer);
  layer.addEventListener('pointerdown', (e) => e.stopPropagation());

  let sec: Section = 'sound';
  /** громкость до «без звука» — чтобы тап по числу вернул её */
  const before: Partial<Record<keyof Prefs, number>> = {};

  const toggle = (k: keyof Prefs, label: string) => {
    const on = !!prefs[k];
    return `<div class="st-row"><span class="st-lab">${label}</span>
      <span class="st-swrap"><button type="button" class="st-sw${on ? ' on' : ''}" role="switch" aria-checked="${on}" aria-label="${label}" data-sw="${k}"><i>${on ? CHECK : ''}</i></button>
      <span>${on ? SETT.on : SETT.off}</span></span></div>`;
  };
  const slider = (k: keyof Prefs, label: string, min: number, max: number, unit = '', mute = false) => {
    const v = prefs[k] as number;
    const val = mute
      ? `<button type="button" class="st-val st-mute" data-mute="${k}" aria-label="${SETT.mute(label, v)}">${v ? SET_ICONS.spk : SET_ICONS.mute}<b>${v}</b></button>`
      : `<span class="st-val"><b>${v}</b>${unit}</span>`;
    return `<div class="st-row"><span class="st-lab">${label}</span>
      <input type="range" class="st-range" min="${min}" max="${max}" step="5" value="${v}" data-range="${k}" aria-label="${label}" style="--p:${((v - min) / (max - min)) * 100}%">${val}</div>`;
  };
  const segs = <T extends string | number>(k: keyof Prefs, label: string, opts: { v: T; t: string; auto?: boolean }[], cur: T, unit = '') =>
    `<div class="st-row"><span class="st-lab">${label}</span><span class="st-segwrap"><span class="st-seg" role="radiogroup" aria-label="${label}">${opts
      .map((o) => `<button type="button" role="radio" aria-checked="${o.v === cur}" data-seg="${k}" data-v="${o.v}">${o.v === cur ? CHECK : ''}${o.t}${o.auto ? `<small>${SETT.auto}</small>` : ''}</button>`)
      .join('')}</span>${unit ? `<span class="st-unit">${unit}</span>` : ''}</span></div>`;

  function body(): string {
    switch (sec) {
      case 'sound':
        return slider('vol', SETT.vol, 0, 100, '', true) + slider('music', SETT.music, 0, 100, '', true) +
          slider('sfx', SETT.sfx, 0, 100, '', true) + slider('voice', SETT.voice, 0, 100, '', true) + toggle('bg', SETT.bg);
      case 'screen':
        return segs('text', SETT.text, TEXT_SIZES.map((v) => ({ v, t: String(v) })), prefs.text, '%') +
          `<p class="st-sample">${SETT.sample}</p>` +
          slider('ui', SETT.ui, 80, 120, '&nbsp;%') + toggle('calm', SETT.calm) + toggle('soft', SETT.soft);
      case 'graphics': {
        const autoQ = device.touch ? 'mid' : 'high';
        const autoF = device.touch ? 30 : 60;
        return segs('quality', SETT.quality, (['high', 'mid', 'low'] as const).map((v) => ({ v, t: SETT.q[v], auto: v === autoQ })), quality()) +
          segs('fps', SETT.fps, ([30, 60] as const).map((v) => ({ v, t: String(v), auto: v === autoF })), fps());
      }
      case 'control':
        return (device.touch ? toggle('vibe', SETT.vibe) : '') + toggle('follow', SETT.follow);
      case 'account':
        return `<div class="st-row st-acc"><button type="button" class="st-link" data-act="transfer">${SET_ICONS.account}<span><b>${SETT.transfer}</b><small>${SETT.transferHint}</small></span>${CHEVRON}</button></div>
          <p class="st-ver">${SETT.version(pkg.version)}</p>`;
    }
  }

  function render() {
    const focused = (document.activeElement as HTMLElement | null)?.dataset;
    const refocus = focused && box.contains(document.activeElement) ? Object.entries(focused).map(([k, v]) => `[data-${k.replace(/[A-Z]/g, (c) => '-' + c.toLowerCase())}="${v}"]`).join('') : '';
    const canReset = SECTION_KEYS[sec].some((k) => prefs[k] !== DEFAULTS[k]);
    box.innerHTML = `
      <header class="st-top">
        <button type="button" class="st-back" data-act="back" aria-label="${SETT.back}">${SET_ICONS.back}</button>
        <b>${SETT.title}</b>
        ${SECTION_KEYS[sec].length ? `<button type="button" class="st-reset" data-act="reset" ${canReset ? '' : 'disabled'}>${SET_ICONS.reset}<span>${SETT.reset}</span>${kbd('R')}</button>` : ''}
      </header>
      <nav class="st-secs" role="tablist">${SECTIONS.map((s) => `<button type="button" role="tab" aria-selected="${s === sec}" data-sec="${s}">${SET_ICONS[s]}<span>${SETT.sec[s]}</span>${s === sec ? CHEVRON : ''}</button>`).join('')}</nav>
      <div class="st-body" role="tabpanel">${body()}</div>
      <footer class="st-keys">${kbd('↑')}${kbd('↓')}<span>${SETT.keys.item}</span>${kbd('←')}${kbd('→')}<span>${SETT.keys.value}</span>${kbd('Q')}${kbd('E')}<span>${SETT.keys.sections}</span>${kbd('Esc')}<span>${SETT.keys.back}</span></footer>`;
    if (refocus) box.querySelector<HTMLElement>(refocus)?.focus();
  }

  box.addEventListener('input', (e) => {
    const t = e.target as HTMLInputElement;
    const k = t.dataset.range as keyof Prefs | undefined;
    if (!k) return;
    const v = Number(t.value);
    t.style.setProperty('--p', `${((v - Number(t.min)) / (Number(t.max) - Number(t.min))) * 100}%`);
    const val = t.nextElementSibling?.querySelector('b');
    if (val) val.textContent = String(v);
    setPrefs({ [k]: v } as Partial<Prefs>);
  });
  box.addEventListener('change', (e) => {
    if ((e.target as HTMLElement).dataset.range) render();
  });
  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const ds = b.dataset;
    if (ds.sec) sec = ds.sec as Section;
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
    else if (ds.act === 'reset') reset();
    else if (ds.act === 'transfer') {
      close();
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
