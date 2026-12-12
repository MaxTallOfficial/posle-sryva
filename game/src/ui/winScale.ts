// Масштаб окна 2.0 на весь экран: макет телефона 844×390, ПК 1280×720 — та же формула, что у «Склада».
import { device } from '../device';
import { onPrefs, prefs } from './prefs';

export function bindScale(el: HTMLElement): void {
  const fit = () => {
    const [w, h] = device.touch ? [844, 390] : [1280, 720];
    // не меньше 1: цели не мельче 44 px и поля не меньше 24 px даже в маленьком окне
    const s = Math.max(1, Math.min(1.6, innerWidth / w, innerHeight / h) * (prefs.ui / 100));
    el.style.setProperty('--s', s.toFixed(4));
    el.classList.toggle('pc', !device.touch);
  };
  onPrefs(fit);
  device.onChange(fit);
  addEventListener('resize', fit);
}
