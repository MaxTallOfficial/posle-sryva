// Лента стройки (режим «Строить»): каталог построек, потом «Поставить / Отмена» для новой.
// Временный слой: интерфейс будет переделан целиком, правила — в sim/craft.ts и stations.ts.
// Интерфейс и уведомления 6.1 («нижняя панель меняется на ленту категорий и кнопки Готово и Отмена»). Тексты черновые.
import { BUILDINGS, entries, type BuildingId } from '../sim/index.ts';
import type { BedScene } from '../bedScene';
import { buildingIcon, iconUrl, type Stations } from '../stations';
import { itemArt } from './itemArt';
import { BUILDING_NAME, BUILDING_NOTE, ITEM_NAME, REASON, duration } from '../strings';

const ORDER: BuildingId[] = ['storage', 'sawmill', 'smelter', 'loom', 'kitchen', 'stonecutter', 'assembly_rig', 'forge', 'wardrobe'];
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

export interface BuildBar {
  show(on: boolean): void;
  refresh(): void;
}

export function createBuildBar(
  layer: HTMLElement, st: Stations, opts: { done(): void; rotate(): void; beds(): BedScene | null; credits(): number },
): BuildBar {
  const root = document.createElement('div');
  root.className = 'bb';
  root.hidden = true;
  root.addEventListener('pointerdown', (e) => e.stopPropagation());
  layer.append(root);
  let key = '';
  let say = '';

  function render() {
    if (root.hidden) return;
    const now = st.now();
    const p = st.placing;
    const beds = opts.beds();
    const bp = beds?.placing ?? null;
    const sel = beds?.selected ?? null;
    const offer = beds?.offer() ?? null;
    const busy = st.base.construction;
    const k = JSON.stringify([p, bp, sel, offer, opts.credits(), st.storage.snapshot(), Object.keys(st.base.buildings), busy, st.base.tutorial, say, busy ? Math.ceil((busy.endsAt - now) / 60000) : 0]);
    if (k === key) return;
    key = k;
    if (bp && offer) {
      root.innerHTML = `<div class="bb-place">
        <img src="${iconUrl('bed') ?? ''}" alt="" width="40" height="40">
        <p><b>Грядка</b><span>${bp.fits ? `Цена: ${offer.price} кр. и одна копка лопатой` : 'Здесь не вскопать: клетка занята'}</span>${say ? `<em>${esc(say)}</em>` : ''}</p>
        <button type="button" class="j-btn dark" data-act="bcancel"><b>Отмена</b><kbd>Esc</kbd></button>
        <button type="button" class="j-btn ${bp.fits ? 'amber' : 'off'}" data-act="bok"><b>Вскопать</b><kbd>Enter</kbd></button>
      </div>`;
      return;
    }
    if (p) {
      root.innerHTML = `<div class="bb-place">
        ${buildingIcon(p.id, 1) ? `<img src="${buildingIcon(p.id, 1)}" alt="" width="40" height="40">` : ''}
        <p><b>${esc(BUILDING_NAME[p.id])}</b><span>${p.loading ? 'Привозим материалы…' : p.fits ? 'Тащи на свободное место' : `${esc(REASON.no_room)}: клетки заняты или нет подхода спереди`}</span>${say ? `<em>${esc(say)}</em>` : ''}</p>
        <button type="button" class="j-btn dark" data-act="rot"><b>↻</b><kbd>R</kbd></button>
        <button type="button" class="j-btn dark" data-act="cancel"><b>Отмена</b><kbd>Esc</kbd></button>
        <button type="button" class="j-btn ${p.fits ? 'amber' : 'off'}" data-act="ok"><b>Поставить</b><kbd>Enter</kbd></button>
      </div>`;
      return;
    }
    const cards = ORDER.map((id) => {
      const has = st.has(id);
      const def = BUILDINGS[id][0];
      const c = st.check(id);
      let why = '';
      if (has) why = st.base.construction?.building === id ? 'строится' : 'уже есть';
      else if (!c.ok && c.reason !== 'max_level') {
        why = c.reason === 'no_resources' ? REASON.no_resources : REASON[c.reason];
        if (c.reason === 'requires' && def.requires) why += `: ${BUILDING_NAME[def.requires.building].toLowerCase()}`;
      }
      const cost = entries(def.cost).map(([res, n]) => {
        const ok = st.storage.count(res) >= n;
        const u = iconUrl(res) ?? itemArt(res);
        return `<span class="${ok ? '' : 'lack'}" title="${esc(ITEM_NAME[res])}">${u ? `<img src="${u}" alt="" width="18" height="18">` : ''}${n}</span>`;
      }).join('');
      const can = !has && c.ok;
      const art = buildingIcon(id, 1);
      return `<button type="button" class="bb-card${can ? '' : ' off'}${has ? ' has' : ''}" data-id="${id}" ${can ? '' : 'aria-disabled="true"'}>
        ${art ? `<img src="${art}" alt="" width="44" height="44">` : '<span style="width:44px"></span>'}
        <span class="bb-col"><b>${esc(BUILDING_NAME[id])}</b><small>${esc(BUILDING_NOTE[id])}</small>
        <span class="bb-cost">${cost}</span>
        <small class="bb-why">${why ? esc(why) : st.base.tutorial && def.tutorial ? 'сразу' : esc(duration(def.ms))}</small></span>
      </button>`;
    }).join('');
    const bedCard = offer ? `<button type="button" class="bb-card${offer.why ? ' off' : ''}" data-bed="1" ${offer.why ? 'aria-disabled="true"' : ''}>
        <img src="${iconUrl('bed') ?? ''}" alt="" width="44" height="44">
        <span class="bb-col"><b>Грядка</b><small>картофель и морковь, где угодно</small>
        <span class="bb-cost"><span class="${opts.credits() >= offer.price ? '' : 'lack'}" title="Кредиты">${offer.price} кр.</span></span>
        <small class="bb-why">${offer.why ? esc(offer.why) : 'одна копка лопатой'}</small></span>
      </button>` : '';
    const sell = sel ? `<button type="button" class="j-btn dark" data-act="sell"><b>Продать грядку: +${sel.price} кр.</b></button>` : '';
    root.innerHTML = `<div class="bb-strip">${bedCard}${cards}</div>
      <div class="bb-side">${sell}${busy ? `<small>Строится: ${esc(BUILDING_NAME[busy.building].toLowerCase())}, ${esc(duration(busy.endsAt - now))}</small>` : ''}
      <button type="button" class="j-btn amber" data-act="done"><b>Готово</b><kbd>G</kbd></button></div>`;
  }

  async function act(t: HTMLElement) {
    say = '';
    const beds = opts.beds();
    if (t.dataset.bed && !t.getAttribute('aria-disabled')) {
      st.cancelPlace();
      if (!beds?.place()) say = 'Нет свободного места рядом';
    } else if (t.dataset.act === 'bok') {
      const r = beds?.confirmPlace();
      if (r && !r.ok) say = r.why;
    } else if (t.dataset.act === 'bcancel') beds?.cancelPlace();
    else if (t.dataset.act === 'sell') {
      const sel = beds?.selected;
      if (sel) beds!.sell(sel.id);
    } else if (t.dataset.id && !t.getAttribute('aria-disabled')) {
      beds?.cancelPlace();
      if (!(await st.place(t.dataset.id as BuildingId))) say = 'Нет свободного места рядом';
    } else if (t.dataset.act === 'ok') {
      const r = st.confirmPlace();
      if (!r.ok) say = r.reason === 'no_resources' ? 'Не хватает ресурсов' : REASON[r.reason];
    } else if (t.dataset.act === 'cancel') st.cancelPlace();
    else if (t.dataset.act === 'rot') opts.rotate();
    else if (t.dataset.act === 'done') opts.done();
    key = '';
    render();
  }

  root.addEventListener('click', (e) => {
    const t = (e.target as HTMLElement).closest<HTMLElement>('[data-id],[data-act],[data-bed]');
    if (t) void act(t);
  });
  window.addEventListener('keydown', (e) => {
    const bedPlacing = !!opts.beds()?.placing;
    if (root.hidden || (!st.placing && !bedPlacing)) return;
    if (e.code === 'Enter') {
      const ok = document.createElement('i');
      ok.dataset.act = bedPlacing ? 'bok' : 'ok';
      void act(ok);
    }
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      st.cancelPlace();
      opts.beds()?.cancelPlace();
      key = '';
      render();
    }
  }, true);
  window.setInterval(render, 250);

  return {
    show(on) {
      root.hidden = !on;
      document.body.classList.toggle('bb-open', on);
      if (!on) {
        st.cancelPlace();
        opts.beds()?.cancelPlace();
      }
      key = '';
      render();
    },
    refresh() {
      key = '';
      render();
    },
  };
}
