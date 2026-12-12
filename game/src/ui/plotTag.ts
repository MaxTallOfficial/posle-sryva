// Участки в мире (вариант A «В мире, без окна», холст «Новые зоны — интерфейс участков»).
// Над жестяной табличкой — её имя и шаги («3 / 7»), над точками завала — жетоны с инструментом,
// тап по табличке — бумажная бирка на шнурке справа над лентой. Окна по центру нет, мир виден.
// Временный тонкий слой поверх sim/plots.ts; тексты — в T, черновые до копирайтера.
import type { Vector3 } from '@babylonjs/core';
import {
  BUILDING_NAME, ITEM_NAME, MAP_POINTS, NODES, NODE_NAME, PLOTS, checkPlot, entries, gateRemaining, isPlotOpen, plotAt,
  plotProgress, type NodeId, type PlotId, type ResourceId,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { buildingIcon, iconUrl } from '../stations';
import { icon } from './icons';
import { itemArt } from './itemArt';
import './plotTag.css';

const T = {
  ready: 'Можно открыть',
  gate: 'Убрать завал',
  credits: 'Кредиты',
  requires: (name: string, level: number) => `${name}, ур. ${level}`,
  free: 'Без условий',
  open: 'Открыть участок',
  openShort: 'Открыть',
  toGate: 'К завалу',
  toBuild: 'Строить',
  toTrade: 'К торговцу',
  where: 'Где взять?',
  opened: (name: string) => `Участок открыт: ${name}`,
  lockedWhy: 'Открыть пока нельзя: не все условия выполнены',
  inside: 'Что внутри',
};

export interface PlotTagDeps {
  layer: HTMLElement;
  canvas: HTMLCanvasElement;
  save: Opened;
  /** точка мира → px слоя; null — за краем экрана */
  project(p: Vector3): { x: number; y: number } | null;
  signTop(id: PlotId): Vector3 | null;
  gateTop(pointId: string): Vector3 | null;
  /** участок, у таблички которого стоит герой */
  near(): PlotId | null;
  /** подойти к табличке и открыть бирку */
  tapSign(id: PlotId): void;
  /** помощь по первому невыполненному условию */
  goGate(pointId: string): void;
  build(): void;
  trade(): void;
  fetch(res: ResourceId): void;
  opened(id: PlotId): void;
}

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const num = (n: number) => n.toLocaleString('ru-RU');

// ---------- значки ----------
const OK = '<svg class="pt-mark" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7" fill="none" stroke="#231C15" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 12.5l4.5 4.5L19 7" fill="none" stroke="#7CC24E" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const LACK = '<svg class="pt-mark" width="18" height="18" viewBox="0 0 24 24" aria-label="не хватает"><rect x="2" y="9" width="15" height="12" fill="#C9965C" stroke="#231C15" stroke-width="2"/><path d="M2 15h15M9.5 9v12" stroke="#231C15" stroke-width="1.5"/><circle cx="17.5" cy="7" r="5.5" fill="#F3E8CC" stroke="#231C15" stroke-width="2"/><path d="M14.8 7h5.4" stroke="#231C15" stroke-width="2.5" stroke-linecap="round"/></svg>';
const lock = (open: boolean, size = 14) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true"><path d="${open ? 'M8 11V7a4 4 0 0 1 8 0' : 'M8 11V8a4 4 0 0 1 8 0v3'}" fill="none" stroke="#231C15" stroke-width="2.5"/><rect x="5" y="11" width="14" height="10" rx="2" fill="${open ? '#7CC24E' : '#4A3E30'}" stroke="#231C15" stroke-width="2"/><circle cx="12" cy="16" r="1.6" fill="#EADDBD"/></svg>`;
/** трафарет участка — тот же знак, что на жести таблички */
const STENCIL: Record<string, string> = {
  wave: '<path d="M3 9q4.5-4 9 0t9 0M3 16q4.5-4 9 0t9 0" fill="none" stroke="#2F4A3A" stroke-width="3" stroke-linecap="round"/>',
  tree: '<path d="M12 2l6 9H6zM12 7l7 10H5z" fill="#2F4A3A"/><rect x="10.5" y="16" width="3" height="6" fill="#2F4A3A"/>',
  pick: '<path d="M3 9q9-7 18 0" fill="none" stroke="#2F4A3A" stroke-width="3.5" stroke-linecap="round"/><path d="M12 6v16" stroke="#2F4A3A" stroke-width="3.5" stroke-linecap="round"/>',
  peak: '<path d="M2 20L9 6l4 7 3-4 6 11z" fill="#2F4A3A"/>',
};
const STENCIL_OF: Record<string, string> = { pond: 'wave', p1: 'tree', p2: 'tree', mine: 'pick', slope: 'peak' };
const stencil = (id: string, size: number) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${STENCIL[STENCIL_OF[id] ?? 'tree']}</svg>`;
/** у деревьев и кустов миниатюр пока нет — простые цветные силуэты */
const FLORA: Record<string, string> = {
  birch: '<rect x="10.5" y="11" width="3" height="11" fill="#F2EFE6" stroke="#231C15" stroke-width="1.5"/><path d="M11 15h2M11 19h2" stroke="#231C15"/><ellipse cx="12" cy="9" rx="7" ry="7" fill="#9CC25A" stroke="#231C15" stroke-width="1.8"/>',
  pine: '<path d="M12 2l6 9h-3l5 7H4l5-7H6z" fill="#3F7A4A" stroke="#231C15" stroke-width="1.8" stroke-linejoin="round"/><rect x="10.5" y="18" width="3" height="4" fill="#7A5636" stroke="#231C15" stroke-width="1.2"/>',
  bush: '<path d="M4 19a5 5 0 0 1 2-8 6 6 0 0 1 11-1 5 5 0 0 1 3 9z" fill="#7FA94A" stroke="#231C15" stroke-width="1.8" stroke-linejoin="round"/>',
};
const FLORA_OF: Record<string, string> = { birch: 'birch', birch_young: 'birch', fallen_trunk: 'birch', pine: 'pine', bush: 'bush', thicket: 'bush' };
function nodePic(def: string, size: number): string {
  const u = iconUrl(def) ?? (def === 'branch_pile' ? iconUrl('deadwood_a') : undefined) ?? iconUrl(`${def}_a`);
  if (u) return `<img src="${u}" alt="" width="${size}" height="${size}">`;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" aria-hidden="true">${FLORA[FLORA_OF[def] ?? 'bush']}</svg>`;
}
const toolPic = (def: string, size: number) => {
  const t = (NODES[def as NodeId] as { tool?: string } | undefined)?.tool;
  const u = t === 'pickaxe' ? iconUrl('tool_pick_stone') : t === 'axe' ? iconUrl('tool_axe_stone') : undefined;
  return u ? `<img src="${u}" alt="" width="${size}" height="${size}">` : '';
};

interface Row { pic: string; label: string; count: string; done: boolean; mark?: string }

export interface PlotTag {
  open(id: PlotId): void;
  close(): void;
  /** раз в кадр: таблички, жетоны, шнурок */
  update(): void;
  readonly current: PlotId | null;
}

export function createPlotTag(d: PlotTagDeps): PlotTag {
  const root = document.createElement('div');
  root.className = 'pt-layer';
  // жетоны и плашки — под остальным HUD (первым ребёнком), бирка со шнурком — поверх
  const world = document.createElement('div');
  world.className = 'pt-layer';
  world.innerHTML = '<div class="pt-pins"></div>';
  d.layer.prepend(world);
  root.innerHTML = '<svg class="pt-rope" aria-hidden="true"><path class="pt-rope-o"/><path class="pt-rope-i"/></svg><div class="pt-box"><div class="pt-tag" role="dialog" hidden></div><div class="pt-record" role="status" hidden></div></div>';
  d.layer.appendChild(root);
  const pins = world.querySelector<HTMLElement>('.pt-pins')!;
  const tag = root.querySelector<HTMLElement>('.pt-tag')!;
  const record = root.querySelector<HTMLElement>('.pt-record')!;
  const rope = root.querySelector<SVGSVGElement>('.pt-rope')!;
  const ropeO = rope.querySelector<SVGPathElement>('.pt-rope-o')!;
  const ropeI = rope.querySelector<SVGPathElement>('.pt-rope-i')!;
  let current: PlotId | null = null;
  let tagKey = '';
  let recordTimer = 0;
  const plaques = new Map<string, { el: HTMLButtonElement; key: string }>();
  const gates = new Map<string, { el: HTMLElement; key: string }>();

  // ---------- табличка над жестью ----------
  function plaqueHtml(id: PlotId): string {
    const p = PLOTS[id];
    const s = d.save.shelter;
    const pr = plotProgress(s, id);
    const ready = checkPlot(s, id).ok;
    const cells = Array.from({ length: Math.min(pr.all, 10) }, (_, i) => `<i class="${i < Math.round((pr.done / pr.all) * Math.min(pr.all, 10)) ? 'on' : ''}"></i>`).join('');
    const status = ready
      ? `${lock(true)}<span>${T.ready}</span>${OK}`
      : pr.all ? `${lock(false)}<span class="pt-cells">${cells}</span><span>${pr.done} / ${pr.all}</span>` : `${lock(false)}`;
    return `<span class="pt-sten">${stencil(id, 24)}</span><span class="pt-pl-txt"><b>${esc(p.name)}</b><span class="pt-pl-st">${status}</span></span>`;
  }

  // ---------- бирка ----------
  function rows(id: PlotId): { list: Row[]; help: { label: string; act: string; arg?: string } | null } {
    const p = PLOTS[id];
    const s = d.save.shelter;
    const c = checkPlot(s, id);
    const list: Row[] = [];
    let help: { label: string; act: string; arg?: string } | null = null;
    if (p.requires) {
      const b = p.requires.building;
      const u = buildingIcon(b, p.requires.level);
      list.push({ pic: u ? `<img src="${u}" alt="" width="24" height="24">` : '', label: T.requires(BUILDING_NAME[b], p.requires.level), count: '', done: !c.requires });
    }
    if (p.gate.length) {
      const def = MAP_POINTS.find((q) => q.id === p.gate[0])?.def ?? '';
      const left = gateRemaining(s, id);
      list.push({
        pic: nodePic(def, 24), label: T.gate, count: `${p.gate.length - left.length} / ${p.gate.length}`, done: !left.length,
        mark: left.length ? toolPic(def, 18) : undefined,
      });
      if (left.length) help ??= { label: T.toGate, act: 'gate', arg: left[0] };
    }
    if (c.requires) help ??= { label: T.toBuild, act: 'build' };
    for (const [res, n] of entries(p.cost)) {
      const have = s.storage.count(res);
      const u = iconUrl(res) ?? itemArt(res);
      list.push({ pic: u ? `<img src="${u}" alt="" width="24" height="24">` : '', label: ITEM_NAME[res], count: `${num(Math.min(have, n))} / ${num(n)}`, done: have >= n });
      if (have < n) help ??= { label: T.where, act: 'fetch', arg: res };
    }
    if (p.credits) {
      list.push({ pic: icon('coin', 24, false), label: T.credits, count: `${num(Math.min(s.credits, p.credits))} / ${num(p.credits)}`, done: !c.credits });
      if (c.credits) help ??= { label: T.toTrade, act: 'trade' };
    }
    return { list, help };
  }

  function renderTag() {
    if (!current) return;
    const id = current;
    const p = PLOTS[id];
    const c = checkPlot(d.save.shelter, id);
    const { list, help } = rows(id);
    // что внутри: точки участка по видам, крупное — первым
    const kinds = new Map<string, number>();
    for (const q of MAP_POINTS) if (plotAt(q.at)?.id === id) kinds.set(q.def, (kinds.get(q.def) ?? 0) + 1);
    const inside = [...kinds].sort((a, b) => b[1] - a[1]).slice(0, 5)
      .map(([def, n]) => `<span class="pt-in" title="${esc(NODE_NAME[def as NodeId] ?? def)}">${nodePic(def, 22)}<b>${n}</b></span>`).join('');
    const body = list.map((r) => `<li class="${r.done ? 'ok' : ''}">${r.pic}<span class="pt-l">${esc(r.label)}</span><span class="pt-n">${r.count}</span>${r.done ? OK : r.mark ?? LACK}</li>`).join('')
      || `<li class="ok"><span class="pt-l">${T.free}</span>${OK}</li>`;
    const btns = c.ok
      ? `<button type="button" class="j-btn amber pt-go" data-act="open"><b>${T.open}</b><kbd>Enter</kbd></button>`
      : `<button type="button" class="pt-off" aria-disabled="true" aria-label="${T.lockedWhy}">${lock(false, 16)}${T.openShort}</button>`
        + (help ? `<button type="button" class="j-btn amber pt-help" data-act="${help.act}" data-arg="${help.arg ?? ''}"><b>${esc(help.label)}</b><kbd>G</kbd></button>` : '');
    const html = `<div class="pt-paper${list.length > 3 ? ' long' : ''}">
      <i class="pt-eye" aria-hidden="true"></i>
      <header><h3 id="pt-title">${esc(p.name)}</h3><button type="button" class="pt-x" data-act="close" aria-label="Закрыть"><kbd>Esc</kbd>×</button></header>
      <p class="pt-note">${esc(p.note)}</p>
      <div class="pt-inside" aria-label="${T.inside}">${inside}</div>
      <ul class="pt-rows">${body}</ul>
      <div class="pt-btns">${btns}</div>
    </div>`;
    if (html === tagKey) return;
    tagKey = html;
    tag.innerHTML = html;
    tag.setAttribute('aria-labelledby', 'pt-title');
  }

  function doAct(act: string, arg: string) {
    const id = current;
    if (!id) return;
    if (act === 'close') return api.close();
    if (act === 'open') {
      const r = d.save.act({ t: 'open_plot', id });
      if (!r.ok) return renderTag();
      api.close();
      showRecord(id);
      d.opened(id);
      return;
    }
    api.close();
    if (act === 'gate') d.goGate(arg);
    else if (act === 'build') d.build();
    else if (act === 'trade') d.trade();
    else if (act === 'fetch') d.fetch(arg as ResourceId);
  }

  function showRecord(id: PlotId) {
    const kinds = new Set<string>();
    for (const q of MAP_POINTS) if (plotAt(q.at)?.id === id) kinds.add(NODE_NAME[q.def as NodeId] ?? q.def);
    const sub = [...kinds].slice(0, 3).join(', ');
    record.innerHTML = `${OK.replace('width="18" height="18"', 'width="24" height="24"')}<span><b>${esc(T.opened(PLOTS[id].name))}</b><small>${esc(sub)}</small></span>`;
    record.hidden = false;
    clearTimeout(recordTimer);
    recordTimer = window.setTimeout(() => (record.hidden = true), 4500);
  }

  tag.addEventListener('pointerdown', (e) => e.stopPropagation());
  tag.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button[data-act]');
    if (b) doAct(b.dataset.act!, b.dataset.arg ?? '');
  });
  // тап по миру мимо бирки — свернуть её
  d.canvas.addEventListener('pointerdown', () => current && api.close());
  addEventListener('keydown', (e) => {
    if (!current || e.repeat) return;
    if (e.code === 'Escape') api.close();
    else if (e.code === 'Enter' && checkPlot(d.save.shelter, current).ok) doAct('open', '');
    else if (e.code === 'KeyG') {
      const h = rows(current).help;
      if (h) doAct(h.act, h.arg ?? '');
    } else return;
    e.preventDefault();
  });

  // ---------- кадр ----------
  function pin<T extends HTMLElement>(map: Map<string, { el: T; key: string }>, key: string, make: () => T) {
    let v = map.get(key);
    if (!v) {
      v = { el: make(), key: '' };
      map.set(key, v);
      pins.appendChild(v.el);
    }
    return v;
  }
  /** низ жетона не выше этой строки: над ним — верхняя полоса HUD (56 px макета) и сам жетон */
  let minY = 0;
  const place = (el: HTMLElement, at: Vector3 | null, h = 0) => {
    const s = at && d.project(at);
    const ok = !!s && Number.isFinite(s.x) && Number.isFinite(s.y);
    el.hidden = !ok;
    if (ok) {
      const y = Math.max(s.y, minY + h * scale);
      el.classList.toggle('pinned', y > s.y + 1); // прижат к HUD — ножка не тянется к табличке
      el.style.transform = `translate(${s.x}px, ${y}px) scale(var(--s)) translate(-50%, -100%)`;
    }
    return ok ? s : null;
  };
  let scale = 1;

  function update() {
    const s = d.save.shelter;
    scale = parseFloat(getComputedStyle(d.layer).getPropertyValue('--s')) || 1;
    minY = 56 * scale;
    // таблички закрытых участков
    for (const p of Object.values(PLOTS)) {
      if (!p.sign || p.start) continue;
      const id = p.id as PlotId;
      const v = pin(plaques, id, () => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'pt-plaque';
        b.addEventListener('pointerdown', (e) => e.stopPropagation());
        b.addEventListener('click', () => d.tapSign(id));
        return b;
      });
      const open = isPlotOpen(s, id);
      const at = open ? null : d.signTop(id);
      if (!place(v.el, at, 56)) continue;
      const html = plaqueHtml(id);
      if (html !== v.key) {
        v.key = html;
        v.el.innerHTML = html;
        v.el.classList.toggle('ready', checkPlot(s, id).ok);
        v.el.setAttribute('aria-label', `${p.name}: ${checkPlot(s, id).ok ? T.ready.toLowerCase() : 'участок закрыт'}`);
      }
    }
    // жетоны над завалом — у участка, к которому подошёл герой или чья бирка открыта
    const focus = current ?? d.near();
    const want = new Set<string>();
    if (focus && !isPlotOpen(s, focus)) {
      const p = PLOTS[focus];
      const left = gateRemaining(s, focus);
      left.forEach((g, i) => {
        want.add(g);
        const v = pin(gates, g, () => {
          const e = document.createElement('div');
          e.className = 'pt-gate';
          return e;
        });
        const def = MAP_POINTS.find((q) => q.id === g)?.def ?? '';
        const key = `${toolPic(def, 22)}<b>${p.gate.length - left.length + i + 1}/${p.gate.length}</b>`;
        if (key !== v.key) {
          v.key = key;
          v.el.innerHTML = key;
        }
        place(v.el, d.gateTop(g));
      });
    }
    for (const [g, v] of gates) if (!want.has(g)) v.el.hidden = true;
    // бирка и шнурок
    if (current) {
      renderTag();
      const top = d.signTop(current);
      const a = top && d.project(top);
      const eye = tag.querySelector<HTMLElement>('.pt-eye');
      if (a && eye) {
        const r = eye.getBoundingClientRect();
        const lr = root.getBoundingClientRect();
        const bx = r.left + r.width / 2 - lr.left, by = r.top + r.height / 2 - lr.top;
        const sag = Math.min(60, Math.hypot(bx - a.x, by - a.y) * 0.18);
        const dd = `M${a.x} ${a.y}Q${(a.x + bx) / 2} ${Math.max(a.y, by) + sag} ${bx} ${by}`;
        ropeO.setAttribute('d', dd);
        ropeI.setAttribute('d', dd);
        rope.style.display = '';
      } else rope.style.display = 'none';
    } else rope.style.display = 'none';
  }

  const api: PlotTag = {
    open(id) {
      current = id;
      tagKey = '';
      tag.hidden = false;
      record.hidden = true;
      document.body.classList.add('pt-open');
      renderTag();
    },
    close() {
      current = null;
      tag.hidden = true;
      rope.style.display = 'none';
      document.body.classList.remove('pt-open');
    },
    update,
    get current() {
      return current;
    },
  };
  return api;
}
