// Окно «Друзья», Интерфейс 2.0 (макет ui-lab/ui2 C_s_friends): список соседей слева, карточка выбранного справа.
// Кто есть и сколько у кого кладов — даёт visitScene.ts, тексты — VT оттуда же.
import { esc, header, sortieShell } from './sortieKit';
import './workers.css';
import './friends.css';

export interface FriendRow {
  id: string;
  name: string;
  note: string;
  /** невыкопанные клады сегодня; -1 — в гости пока нельзя, только радио */
  left: number;
}
export interface FriendsTexts {
  friends: string;
  visit: string;
  todayClads(n: number): string;
  radioOnly: string;
  noPeople: string;
}

/** цвета кружков с буквой — по порядку соседей */
const AVATAR = ['--ui-tier-1', '--ui-tier-2', '--ui-tier-3', '--ui-tier-4', '--ui-coin'];

export function createFriendsWindow(layer: HTMLElement, t: FriendsTexts, o: { rows(): FriendRow[]; visit(id: string): void; credits(): number }) {
  const shell = sortieShell('fw', t.friends, () => api.close());
  const { box } = shell;
  layer.append(box.parentElement!);
  let picked: string | null = null;

  const status = (r: FriendRow) => (r.left < 0 ? t.radioOnly : t.todayClads(r.left));
  const avatar = (r: FriendRow, i: number) => `<span class="fw-av" aria-hidden="true" style="background:var(${AVATAR[i % AVATAR.length]})">${esc(r.name.slice(0, 1))}</span>`;

  function render() {
    const rows = o.rows();
    const at = Math.max(0, rows.findIndex((r) => r.id === picked));
    const cur = rows[at];
    const list = rows.map((r, i) => `<button type="button" class="fw-row" data-nb="${r.id}" aria-pressed="${r === cur}">${avatar(r, i)}<span><b>${esc(r.name)}</b><small class="${r.left > 0 ? 'on' : ''}">${esc(status(r))}</small></span></button>`).join('');
    const foot = !cur ? '' : cur.left < 0 ? `<p>${t.radioOnly}</p>`
      : `<button type="button" class="sw-go" data-go="${cur.id}"${cur.left ? '' : ' disabled'}>${cur.left ? t.visit : t.todayClads(0)}<kbd>Enter</kbd></button>`;
    const focused = (document.activeElement as HTMLElement | null)?.dataset.nb;
    box.innerHTML = `${header({ title: t.friends, back: true, close: true, credits: o.credits() })}
      <div class="fw-body">
        <div class="fw-list">${list || `<p>${t.noPeople}</p>`}</div>
        ${cur ? `<article class="fw-card" aria-label="${esc(cur.name)}">
          <div class="fw-head">${avatar(cur, at)}<span><h2>${esc(cur.name)}</h2><p>${esc(cur.note.split('.')[0])}</p></span></div>
          <span class="fw-gap"></span>${foot}
        </article>` : ''}
      </div>`;
    if (focused) box.querySelector<HTMLElement>(`[data-nb="${focused}"]`)?.focus();
  }

  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const { act, nb, go } = b.dataset;
    if (act) return api.close();
    if (go) return o.visit(go);
    if (nb) {
      picked = nb;
      render();
    }
  });

  const api = {
    open() {
      const rows = o.rows();
      // сначала тот, у кого есть клады, потом тот, к кому вообще можно
      if (!rows.some((r) => r.id === picked)) picked = (rows.find((r) => r.left > 0) ?? rows.find((r) => r.left >= 0) ?? rows[0])?.id ?? null;
      render();
      shell.show();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
    get picked() {
      return picked;
    },
  };
  return api;
}
