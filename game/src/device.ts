// С какого устройства играют: ПК (мышь и клавиатура) или телефон и планшет (касания).
// Сначала — по экрану (грубый указатель), потом — по тому, чем игрок действительно трогает игру:
// ноутбук с сенсорным экраном переключается сам. От этого зависят стик, подсветка для E и подсказки.

export type Device = 'pc' | 'touch';

let current: Device = matchMedia('(pointer: coarse)').matches ? 'touch' : 'pc';
const subs = new Set<(d: Device) => void>();

function set(d: Device) {
  if (d === current) return;
  current = d;
  apply();
  for (const f of subs) f(d);
}
function apply() {
  document.body.classList.toggle('dev-touch', current === 'touch');
  document.body.classList.toggle('dev-pc', current === 'pc');
}

addEventListener('pointerdown', (e) => set(e.pointerType === 'mouse' ? 'pc' : 'touch'), true);
// мышь сдвинулась заметно — это ПК (мелкие события после касания браузеры шлют как мышь)
let mx = -1, my = -1;
addEventListener('mousemove', (e) => {
  if (mx >= 0 && Math.abs(e.clientX - mx) + Math.abs(e.clientY - my) > 12 && !(e as MouseEvent & { sourceCapabilities?: { firesTouchEvents: boolean } }).sourceCapabilities?.firesTouchEvents) set('pc');
  mx = e.clientX;
  my = e.clientY;
}, true);
addEventListener('keydown', (e) => {
  if (/^(Key[WASDEG]|Arrow)/.test(e.code)) set('pc');
}, true);
if (document.body) apply();
else addEventListener('DOMContentLoaded', apply);

export const device = {
  get kind() {
    return current;
  },
  get touch() {
    return current === 'touch';
  },
  /** вызывается при смене устройства */
  onChange(f: (d: Device) => void) {
    subs.add(f);
    return () => subs.delete(f);
  },
};
