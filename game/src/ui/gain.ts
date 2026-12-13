// Плашки добычи в HUD (Интерфейс 2.0, макет C_s_gather): «+2 доски, на складе 6» и короткие причины («Нужна кирка»).
// Тексты черновые — финальные даст копирайтер (design/Голос игры.md).
import { play } from '../audio';
import './theme.css';
import './gain.css';
import { registry, type ResourceId } from '../sim/index.ts';
import { ITEM_NAME } from '../strings';
import { itemArt } from './itemArt';
import { ui } from './hudIcons';

const ICONS = import.meta.glob<string>('../../../art/export/icons/{res_*,med_*,food_*,tool_*,core_simple,gun_zip_revolver,wpn_pipe,ammo_scrap,bed,bed_planted,note}_128.png', {
  query: '?url', import: 'default', eager: true,
});
const iconUrl = (id: string) => registry().icons[id] ?? ICONS[`../../../art/export/icons/${id}_128.png`] ?? itemArt(id);

// 1, 2–4, 5 и больше. Только то, что дают точки добычи
const WORDS: Partial<Record<ResourceId, [string, string, string]>> = {
  res_logs: ['бревно', 'бревна', 'брёвен'],
  res_planks: ['доска', 'доски', 'досок'],
  res_sticks: ['палка', 'палки', 'палок'],
  res_wire: ['проволока', 'проволоки', 'проволоки'],
  res_stone: ['камень', 'камня', 'камня'],
  res_scrap_iron: ['лом железа', 'лома железа', 'лома железа'],
  res_scrap_copper: ['лом меди', 'лома меди', 'лома меди'],
  res_scrap_lead: ['лом свинца', 'лома свинца', 'лома свинца'],
  seed_potato: ['семя картофеля', 'семени картофеля', 'семян картофеля'],
  seed_carrot: ['семя моркови', 'семени моркови', 'семян моркови'],
  seed_flax: ['семя льна', 'семени льна', 'семян льна'],
  crop_potato: ['картофелина', 'картофелины', 'картофелин'],
  crop_carrot: ['морковь', 'моркови', 'моркови'],
  res_flax: ['лён', 'льна', 'льна'],
  herb_chamomile: ['ромашка', 'ромашки', 'ромашек'],
  med_bandage: ['бинт', 'бинта', 'бинтов'],
  ammo_scrap: ['патрон', 'патрона', 'патронов'],
  core_simple: ['простое ядро', 'простых ядра', 'простых ядер'],
};

function word(id: ResourceId, n: number) {
  const w = WORDS[id];
  if (!w) return (ITEM_NAME[id] ?? id).toLowerCase();
  const d = n % 10, h = n % 100;
  return d === 1 && h !== 11 ? w[0] : d >= 2 && d <= 4 && (h < 12 || h > 14) ? w[1] : w[2];
}

/** «3 лома железа»; у слова без форм — «железо ×3» */
export const counted = (id: ResourceId, n: number) => (WORDS[id] ? `${n} ${word(id, n)}` : `${word(id, n)} ×${n}`);

const LIFE_MS = 3500;
const ROOM = 340; // две плашки рядом, px макета

export interface GainHud {
  /** получено n, всего на складе total; пока плашка видна, число на ней растёт */
  gain(id: ResourceId, n: number, total: number): void;
  /** короткая причина; icon — имя значка из art/export/icons или 'ui:food' (значок HUD, как на плашке сытости) */
  say(text: string, icon?: string, sound?: 'ui_toast' | 'hunger'): void;
}

let current: GainHud | undefined;
/** та же плашка из окна, у которого нет своей ссылки на HUD */
export const sayGain = (text: string, icon?: string): void => current?.say(text, icon);

export function createGainHud(root: HTMLElement): GainHud {
  const group = document.createElement('div');
  group.className = 'jh-gain';
  const line = document.createElement('div');
  line.className = 'jh-gain-row';
  line.setAttribute('role', 'status');
  group.append(line);
  root.append(group);

  const live = new Map<string, { el: HTMLElement; n: number; timer: number }>();
  function drop(key: string) {
    const s = live.get(key);
    if (!s) return;
    clearTimeout(s.timer);
    s.el.remove();
    live.delete(key);
  }
  function show(key: string, icon: string | undefined, n: number, text: (n: number) => string, sub: string) {
    // до кнопки «Играть» HUD скрыт: ждём, иначе сообщение о сохранении погаснет непрочитанным
    if (!root.clientHeight) {
      window.setTimeout(() => show(key, icon, n, text, sub), 300);
      return;
    }
    let s = live.get(key);
    if (!s) {
      // причине освобождаем место: в ряду помещаются две
      if (!n) while (live.size > 1) drop(live.keys().next().value!);
      const el = document.createElement('div');
      el.className = n ? 'j-gain num' : 'j-gain';
      const row = document.createElement('div');
      const url = icon && icon !== 'ui:food' && iconUrl(icon);
      if (icon === 'ui:food') {
        row.innerHTML = ui('food', 28);
        el.classList.add('j-food');
      } else if (url) {
        const img = document.createElement('img');
        img.src = url;
        img.alt = '';
        row.append(img);
      }
      const text = document.createElement('p');
      text.append(document.createElement('b'), document.createElement('span'));
      row.append(text);
      el.append(row);
      line.append(el);
      live.set(key, (s = { el, n: 0, timer: 0 }));
    }
    s.n += n;
    s.el.querySelector('b')!.textContent = text(s.n);
    s.el.querySelector('span')!.textContent = sub;
    const scale = Number(getComputedStyle(root).getPropertyValue('--s')) || 1;
    group.classList.remove('low');
    group.classList.toggle('low', group.clientWidth + 1 < ROOM * scale);
    clearTimeout(s.timer);
    s.timer = window.setTimeout(() => drop(key), LIFE_MS);
  }

  return current = {
    gain: (id, n, total) => show(id, id, n, (sum) => `+${sum} ${word(id, sum)}`, `на складе ${total}`),
    say: (text, icon, sound = 'ui_toast') => {
      void play(sound);
      show('say:' + text, icon, 0, () => text, '');
    },
  };
}
