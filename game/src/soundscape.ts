// Фон, музыка и случайные звуки по месту и времени суток (ТЗ звуков, 10–11).
// Окна и радио ловятся отсюда по их же признакам в разметке, чтобы не править сами окна.
import { loop, play } from './audio';
import { placeFade, placeSounds, spotSounds, type Place } from './sound';

/** случайный звук — раз в 20–60 с */
const spotWait = () => 20_000 + Math.random() * 40_000;

/** Звать каждый кадр; до «Играть» звук молчит сам. */
export function createSoundscape(d: { sortie(): boolean; night(): boolean }): () => void {
  let was: Place | null = null;
  let fade = 2, checked = 0, spotAt = 0, open = false, radio = false;
  return () => {
    const now = performance.now();
    if (now - checked < 100) return;
    checked = now;
    const next: Place = { where: d.sortie() ? 'sortie' : 'home', night: d.night() };
    if (!was || was.where !== next.where || was.night !== next.night) {
      fade = placeFade(was, next);
      if (was) {
        const a = placeSounds(was), b = placeSounds(next);
        if (a.amb !== b.amb) loop(a.amb, false, fade);
        if (a.mus !== b.mus) loop(a.mus, false, fade);
        if (was.night !== next.night) void play(next.night ? 'sting_night' : 'sting_dawn');
      }
      was = next;
      spotAt = now + spotWait();
    }
    const { amb, mus } = placeSounds(was);
    loop(amb, true, fade);
    loop(mus, true, fade);
    if (now > spotAt) {
      spotAt = now + spotWait();
      const list = spotSounds(was);
      if (list.length) void play(list[Math.floor(Math.random() * list.length)]!);
    }
    const win = document.body.classList.contains('cw-open');
    if (win !== open) void play((open = win) ? 'ui_open' : 'ui_close');
    const call = !!document.querySelector('.tt-radio:not([hidden])');
    if (call !== radio) void play((radio = call) ? 'radio_on' : 'radio_off');
  };
}
