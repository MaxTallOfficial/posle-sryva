// Карточка участка (ТЗ 3.7): что внутри и как открыть. Открывается тапом по табличке у ленты или по точке за ней.
// Временный тонкий слой поверх sim/plots.ts — весь интерфейс будет переделан. Тексты — в T, черновые.
import {
  BUILDING_NAME, ITEM_NAME, MAP_POINTS, NODE_NAME, PLOTS, checkPlot, entries, plotAt, type PlotId, type ResourceId,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { iconUrl } from '../stations';

const T = {
  inside: 'Что внутри',
  how: 'Как открыть',
  gate: (left: number, all: number) => `Расчистить проход: осталось ${left} из ${all}`,
  gateDone: 'Проход расчищен',
  credits: (n: number) => `${n.toLocaleString('ru-RU')} кр.`,
  requires: (name: string, level: number) => `${name} уровня ${level}`,
  free: 'Можно открыть сразу',
  open: 'Открыть участок',
  opened: (name: string) => `Участок открыт: ${name}`,
  close: 'Закрыть',
};

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

function pic(id: string) {
  const u = iconUrl(id);
  return u ? `<img src="${u}" alt="" width="28" height="28">` : `<i class="cw-noicon" style="width:28px;height:28px">${esc((ITEM_NAME[id as ResourceId] ?? id).slice(0, 1))}</i>`;
}

export interface PlotWindow {
  open(id: PlotId): void;
  close(): void;
}

export function createPlotWindow(layer: HTMLElement, save: Opened, opts: { opened(id: PlotId): void; say(text: string): void }): PlotWindow {
  const back = document.createElement('div');
  back.className = 'hp-back pl-back';
  back.hidden = true;
  layer.appendChild(back);
  let current: PlotId | null = null;

  function render() {
    if (!current) return;
    const p = PLOTS[current];
    const s = save.shelter;
    const c = checkPlot(s, current);
    // что внутри: точки участка по видам, крупное — первым
    const kinds = new Map<string, number>();
    for (const q of MAP_POINTS) if (plotAt(q.at)?.id === p.id) kinds.set(q.def, (kinds.get(q.def) ?? 0) + 1);
    const inside = [...kinds].sort((a, b) => b[1] - a[1]).map(([def, n]) => `<li>${esc(NODE_NAME[def as keyof typeof NODE_NAME] ?? def)} ×${n}</li>`).join('');
    const rows: string[] = [];
    if (p.requires) rows.push(`<li class="${c.requires ? '' : 'ok'}">${esc(T.requires(BUILDING_NAME[p.requires.building], p.requires.level))}</li>`);
    if (p.gate.length) rows.push(`<li class="${c.gate ? '' : 'ok'}">${esc(c.gate ? T.gate(c.gate, p.gate.length) : T.gateDone)}</li>`);
    if (p.credits) rows.push(`<li class="${c.credits ? '' : 'ok'}"><i></i><span>${T.credits(p.credits)}</span><small>${s.credits.toLocaleString('ru-RU')}</small></li>`);
    for (const [id, n] of entries(p.cost)) {
      const have = s.storage.count(id);
      rows.push(`<li class="${have >= n ? 'ok' : ''}">${pic(id)}<span>${esc(ITEM_NAME[id])} ×${n}</span><small>${have}</small></li>`);
    }
    if (!rows.length) rows.push(`<li class="ok">${T.free}</li>`);
    back.innerHTML = `<div class="hp-pop pl-pop" role="dialog" aria-modal="true" aria-labelledby="pl-title">
      <header><h3 id="pl-title">${esc(p.name)}</h3><button type="button" class="hp-x" data-act="close" aria-label="${T.close}">×</button></header>
      <p class="pl-note">${esc(p.note)}</p>
      <div class="pl-cols">
        <section><h4>${T.inside}</h4><ul class="pl-inside">${inside}</ul></section>
        <section><h4>${T.how}</h4><ul class="pl-how">${rows.join('')}</ul></section>
      </div>
      <footer><button type="button" class="j-btn" data-act="open" ${c.ok ? '' : 'disabled'}>${T.open}</button></footer>
    </div>`;
    fit();
  }

  function fit() {
    const b = back.querySelector<HTMLElement>('.pl-pop');
    if (!b) return;
    b.style.transform = 'none';
    const k = Math.min(1.15, (innerWidth - 16) / b.offsetWidth, (innerHeight - 16) / b.offsetHeight);
    b.style.transform = `scale(${k})`;
  }

  back.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === back) api.close();
  });
  back.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || !current) return;
    if (b.dataset.act === 'close') return api.close();
    if (b.dataset.act === 'open') {
      const id = current;
      const r = save.act({ t: 'open_plot', id });
      if (r.ok) {
        api.close();
        opts.say(T.opened(PLOTS[id].name));
        opts.opened(id);
      } else render();
    }
  });
  addEventListener('resize', () => !back.hidden && fit());

  const api: PlotWindow = {
    open(id) {
      current = id;
      back.hidden = false;
      document.body.classList.add('cw-open');
      render();
    },
    close() {
      back.hidden = true;
      current = null;
      document.body.classList.remove('cw-open');
    },
  };
  return api;
}
