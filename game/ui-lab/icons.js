// Значки «После Срыва» — сетка 32×32.
// Строение как у моделей игры: общий внешний контур вокруг всей вещи (слой .sil),
// три тона (светлое, тёмное, акцент) и тонкие внутренние линии на стыках (.ln).
// Классы цвета описаны в lab.css (раздел «Значки»).

export const ICONS = {
  // ——— навигация ———
  crate: `<rect class="w" x="4" y="9" width="24" height="18" rx="2"/><rect class="wl" x="4" y="9" width="24" height="5.5" rx="2"/><path class="ln" d="M4 14.5h24M11.5 14.5V27M20.5 14.5V27M11.5 27l9-12.5"/><rect class="a" x="14" y="10.5" width="4" height="3" rx="1"/>`,
  bell: `<circle class="a" cx="16" cy="26.3" r="2.8"/><path class="l" d="M16 4.5c-1.4 0-2.4 1-2.4 2.2C10 7.8 8.5 11 8.5 15v4.5L5.5 24h21l-3-4.5V15c0-4-1.5-7.2-5.1-8.3 0-1.2-1-2.2-2.4-2.2z"/><path class="ln" d="M9.5 20.5h13"/>`,
  menu: `<rect class="l" x="5" y="6.5" width="22" height="4.5" rx="2.2"/><rect class="l" x="5" y="13.8" width="22" height="4.5" rx="2.2"/><rect class="l" x="5" y="21" width="22" height="4.5" rx="2.2"/>`,
  workers: `<path class="ln" d="M16 9V5.5"/><circle class="a" cx="16" cy="4.6" r="2.1"/><rect class="d" x="3" y="14" width="3.5" height="7.5" rx="1.4"/><rect class="d" x="25.5" y="14" width="3.5" height="7.5" rx="1.4"/><rect class="l" x="5.5" y="9" width="21" height="17.5" rx="6"/><rect class="gl" x="9" y="13" width="14" height="9.5" rx="2.6"/><circle class="a" cx="13" cy="17.7" r="1.8"/><circle class="a" cx="19" cy="17.7" r="1.8"/>`,
  build: `<g transform="rotate(-38 16 16)"><rect class="w" x="13.8" y="11" width="4.6" height="18.5" rx="1.6"/><rect class="l" x="6.5" y="4.3" width="19" height="7.8" rx="2"/><rect class="m" x="6.5" y="4.3" width="5.5" height="7.8" rx="1.8"/></g>`,
  tasks: `<rect class="l" x="6.5" y="5" width="19" height="23.5" rx="2.6"/><rect class="a" x="11.5" y="2.8" width="9" height="5.2" rx="1.6"/><path class="ln" d="M10.5 12.5h11M10.5 17h11M10.5 21.5h7"/>`,
  friends: `<circle class="m" cx="21.5" cy="9.5" r="4.6"/><path class="m" d="M14 23.5c0-4.6 3.3-7.6 7.5-7.6s7.5 3 7.5 7.6v1H14z"/><circle class="l" cx="12" cy="12" r="5.2"/><path class="l" d="M3.5 27.5c0-5.1 3.8-8.6 8.5-8.6s8.5 3.5 8.5 8.6v.8h-17z"/>`,
  polygon: `<circle class="l" cx="16" cy="16" r="12.5"/><circle class="ln" cx="16" cy="16" r="8.4"/><circle class="ln" cx="16" cy="16" r="4.4"/><circle class="r" cx="16" cy="16" r="2.1"/><circle class="a" cx="5.2" cy="16" r="2.8"/>`,
  'polygon-key': `<circle class="ks" cx="16" cy="16" r="11.5"/><circle class="ks2" cx="16" cy="16" r="6.6"/><circle class="k" cx="16" cy="16" r="2.3"/><path class="k" d="M3 16a3.3 3.3 0 1 1 6.6 0 3.3 3.3 0 1 1-6.6 0z"/>`,
  hero: `<path class="m" d="M5 30c0-6.5 4.5-10 11-10s11 3.5 11 10z"/><circle class="skin" cx="16" cy="12.5" r="6.5"/><path class="d" d="M9.4 11.5c0-4.6 2.9-7.3 6.6-7.3s6.6 2.7 6.6 7.3c-2-1.4-4-2-6.6-2s-4.6.6-6.6 2z"/>`,
  credits: `<circle class="st" cx="16" cy="16" r="12"/><circle class="ln" cx="16" cy="16" r="8.6"/><path class="as" d="M10.8 19.4a5.2 5.2 0 0 1 10.4 0"/><path class="ln" d="M9 21.5h14"/>`,
  gear: `<g class="m"><rect x="13.7" y="2.8" width="4.6" height="26.4" rx="1.4"/><rect x="13.7" y="2.8" width="4.6" height="26.4" rx="1.4" transform="rotate(45 16 16)"/><rect x="13.7" y="2.8" width="4.6" height="26.4" rx="1.4" transform="rotate(90 16 16)"/><rect x="13.7" y="2.8" width="4.6" height="26.4" rx="1.4" transform="rotate(135 16 16)"/></g><circle class="m" cx="16" cy="16" r="9.3"/><circle class="gl" cx="16" cy="16" r="3.8"/>`,
  close: `<path class="ls4" d="M8.5 8.5l15 15M23.5 8.5l-15 15"/>`,
  chevron: `<path class="ls" d="M12.5 8l8 8-8 8"/>`,
  'chevron-down': `<path class="ls" d="M8 12.5l8 8 8-8"/>`,
  pause: `<rect class="l" x="8" y="6" width="5.6" height="20" rx="1.6"/><rect class="l" x="18.4" y="6" width="5.6" height="20" rx="1.6"/>`,
  plus: `<path class="ls4" d="M16 7v18M7 16h18"/>`,
  magnifier: `<path class="w" d="M20.2 21.6l2.3-2.3 6.8 6.8-2.3 2.3z"/><circle class="l" cx="13.5" cy="13.5" r="10"/><circle class="gl" cx="13.5" cy="13.5" r="6.8"/><path class="as" d="M11.2 11.4a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1.2.9-1.2 1.8"/><circle class="a" cx="13.5" cy="18.2" r="1.2"/>`,
  search: `<circle class="l" cx="13.5" cy="13.5" r="10"/><circle class="gl" cx="13.5" cy="13.5" r="6.8"/><path class="w" d="M20.2 21.6l2.3-2.3 6.8 6.8-2.3 2.3z"/>`,

  // ——— сырьё и материалы ———
  log: `<rect class="w" x="3.5" y="10.5" width="22" height="11" rx="5.5"/><circle class="wl" cx="24.5" cy="16" r="5.6"/><circle class="ln" cx="24.5" cy="16" r="2.6"/><path class="ln" d="M8 13.6h8M10 18.6h8.5"/>`,
  planks: `<rect class="w" x="3.5" y="19.5" width="25" height="6" rx="1.2"/><rect class="wl" x="3.5" y="13.3" width="25" height="6.2" rx="1.2"/><rect class="w" x="3.5" y="7" width="25" height="6.3" rx="1.2"/><path class="ln" d="M9 10.2h4.5M18 16.4h6M7 22.5h5"/>`,
  stone: `<path class="m" d="M5 23.5l3-10 7-5 9 2 4 9-3 6.5H8z"/><path class="l" d="M8 13.5l7-5 9 2-5 5-8 1z"/><path class="ln" d="M11 16.5l8-1 5-5M19 15.5l2 10.5"/>`,
  iron: `<path class="st" d="M9 11h14l4 8.2H5z"/><path class="sd" d="M5 19.2h22l-2 6H7z"/><path class="ln" d="M5 19.2h22"/>`,
  copper: `<path class="cul" d="M9 11h14l4 8.2H5z"/><path class="cud" d="M5 19.2h22l-2 6H7z"/><path class="ln" d="M5 19.2h22"/>`,
  wire: `<circle class="cu" cx="16" cy="16" r="11.5"/><circle class="ln" cx="16" cy="16" r="8.2"/><circle class="ln" cx="16" cy="16" r="6.2"/><circle class="d" cx="16" cy="16" r="3.8"/>`,
  coal: `<path class="d" d="M4.5 22.5l2-7 6-3.2 5 2 2 6-3 4.2h-9z"/><path class="d" d="M15.5 24.5l3-8.5 6.2-2 3.3 5-1 6.3-5.4 1z"/><path class="lnl" d="M9 16.2l3-1.2M20.5 17.2l3-1.2"/>`,
  battery: `<rect class="d" x="12.8" y="2.8" width="6.4" height="4.4" rx="1.2"/><rect class="l" x="8.5" y="6" width="15" height="22.5" rx="3.6"/><rect class="a" x="11.5" y="14.5" width="9" height="11" rx="1.6"/><path class="ln" d="M11.5 14.5h9"/>`,
  'battery-x': `<rect class="d" x="12.8" y="2.8" width="6.4" height="4.4" rx="1.2"/><rect class="m" x="8.5" y="6" width="15" height="22.5" rx="3.6"/><rect class="gl" x="11.5" y="9" width="9" height="16.5" rx="1.6"/><path class="ls" d="M5.5 26.5l21-21"/>`,
  core: `<path class="d" d="M16 3.5l10.8 6.2v12.6L16 28.5 5.2 22.3V9.7z"/><path class="m" d="M16 3.5l10.8 6.2L16 15.9 5.2 9.7z"/><circle class="i" cx="16" cy="17.3" r="5.2"/><circle class="l" cx="14.5" cy="15.8" r="1.6"/>`,
  board: `<rect class="pcb" x="3.5" y="7" width="25" height="18" rx="2.2"/><path class="aus" d="M6.5 11h4M6.5 15h4M6.5 19h4M21.5 11h4M21.5 15h4M21.5 19h4M14 22v3M18 22v3"/><rect class="gl" x="11.5" y="10.5" width="9" height="9.5" rx="1.2"/>`,
  frame: `<path class="tube" d="M6.5 25.5v-19h19v19zM6.5 25.5l19-19"/><circle class="d" cx="6.5" cy="6.5" r="2"/><circle class="d" cx="25.5" cy="25.5" r="2"/><circle class="a" cx="16" cy="16" r="1.8"/>`,
  drive: `<circle class="d" cx="16" cy="16" r="12.3"/><path class="lnl" d="M16 4.5v3M16 24.5v3M4.5 16h3M24.5 16h3M7.9 7.9l2.1 2.1M22 22l2.1 2.1M7.9 24.1L10 22M22 10l2.1-2.1"/><circle class="m" cx="16" cy="16" r="6.2"/><circle class="l" cx="16" cy="16" r="2.4"/>`,
  capacitor: `<path class="sts" d="M13 23v6M19 23v6"/><rect class="cap" x="9" y="3.5" width="14" height="20" rx="3.4"/><rect class="l" x="10.8" y="7.5" width="3" height="12" rx="1"/><path class="ln" d="M9 7h14"/>`,
  potato: `<path class="pot" d="M6.5 18.5c-1-6.4 4.2-11.6 10.4-11.6 6.4 0 9.6 5 8.6 10.4-1 5.6-5.2 9.2-10.4 9.2-4.6 0-8-3-8.6-8z"/><circle class="ln" cx="12" cy="15" r=".8"/><circle class="ln" cx="19" cy="13" r=".8"/><circle class="ln" cx="17" cy="20.5" r=".8"/>`,
  carrot: `<path class="lf" d="M20 9l3-6 2 5 4-1-3 5z"/><path class="car" d="M21.5 9.5c2 1.6 2.3 4 .7 5.8L8.5 28.3c-1.2 1-2.8-.6-1.8-1.8l11.2-15.8c1-1.4 2.4-2 3.6-1.2z"/><path class="ln" d="M14.5 16.5l2.5 1.5M11 21.3l2.5 1.5"/>`,
  fish: `<path class="st" d="M4 16c3.5-5.5 8-7.5 12.5-7.5 4 0 7.2 2.3 9 5l3.5-3v11l-3.5-3c-1.8 2.7-5 5-9 5C12 23.5 7.5 21.5 4 16z"/><circle class="k" cx="10.5" cy="14.8" r="1.4"/><path class="ln" d="M14.5 11.5c1.6 2.8 1.6 6.2 0 9"/>`,

  // ——— снаряжение и расходники ———
  medkit: `<rect class="d" x="12" y="5.4" width="8" height="5" rx="1.6"/><rect class="mg" x="4" y="9" width="24" height="17.5" rx="3"/><path class="l" d="M14 12h4v3.6h3.6v4H18v3.6h-4v-3.6h-3.6v-4H14z"/>`,
  grenade: `<path class="m" d="M18.5 6.5l6.5 2.3-1.3 6.2-3.2-1.2z"/><circle class="ln" cx="10.3" cy="8.3" r="2.6"/><rect class="d" x="11.8" y="6.8" width="7.4" height="5.2" rx="1.2"/><circle class="ol" cx="15.5" cy="19.5" r="9"/><path class="ln" d="M7.5 18h16M7.6 22h15.8M15.5 10.5v18"/>`,
  pistol: `<path class="d" d="M9.5 14h7.5l-1.6 3.6h2.2v2h-2.4l1 7.2H9.5l-1.8-8.6z"/><rect class="m" x="4" y="8.3" width="23.5" height="6.2" rx="1.4"/><path class="ln" d="M15.3 17.6c0 2-1.2 3.2-3 3.2M22 11.4h3"/>`,
  machete: `<g transform="rotate(45 16 16)"><path class="st" d="M13 1.5h6.2c1.6 6.4 1.4 14.2 0 19.5H13z"/><rect class="d" x="10.5" y="20.5" width="11" height="2.8" rx="1"/><rect class="w" x="13.6" y="23" width="4.8" height="8" rx="1.6"/><path class="ln" d="M16 4v15"/></g>`,
  ammo: `<g><rect class="br" x="5" y="12" width="5.5" height="15" rx="1"/><path class="cu" d="M5 12c0-3 1.2-6 2.75-7.5C9.3 6 10.5 9 10.5 12z"/></g><g><rect class="br" x="13.25" y="12" width="5.5" height="15" rx="1"/><path class="cu" d="M13.25 12c0-3 1.2-6 2.75-7.5 1.55 1.5 2.75 4.5 2.75 7.5z"/></g><g><rect class="br" x="21.5" y="12" width="5.5" height="15" rx="1"/><path class="cu" d="M21.5 12c0-3 1.2-6 2.75-7.5C25.8 6 27 9 27 12z"/></g><path class="ln" d="M5 23h22"/>`,
  backpack: `<path class="ln" d="M12 7.5V5.6C12 4 13.6 3 16 3s4 1 4 2.6v1.9"/><rect class="bag" x="6.5" y="7" width="19" height="21.5" rx="5.2"/><path class="bagd" d="M6.5 13.2c0-3.3 2.2-5.4 5.4-5.4h8.2c3.2 0 5.4 2.1 5.4 5.4v3.3h-19z"/><rect class="bagd" x="10.5" y="19.5" width="11" height="6" rx="1.6"/><rect class="a" x="14.5" y="14.8" width="3" height="3" rx=".8"/>`,
  food: `<path class="sts" d="M5.5 4.5v22M3.5 4.5v5c0 1.8 1 2.8 2 2.8s2-1 2-2.8v-5"/><ellipse class="l" cx="18.5" cy="17" rx="10" ry="9.5"/><ellipse class="ln" cx="18.5" cy="17" rx="6" ry="5.6"/>`,
  flashlight: `<g transform="rotate(-35 16 16)"><rect class="d" x="13" y="12" width="6" height="16.5" rx="2"/><path class="m" d="M10.8 5h10.4l-1.6 7.4h-7.2z"/><rect class="a" x="11" y="3.4" width="10" height="2.8" rx="1.2"/></g>`,
  crouch: `<circle class="l" cx="19" cy="6.8" r="3.6"/><path class="l" d="M15.5 11.2h5.2l1.6 7 4.2 2.6-1.6 3.2-6.4-3.2-2 3.8 2.6 3.4h-4.4l-2.8-4.4 1.6-5.6-3.4 1.6-2-2.6z"/>`,
  reload: `<path class="ls" d="M24.8 11.5A9.6 9.6 0 0 0 7.2 13"/><path class="ls" d="M7.2 20.5a9.6 9.6 0 0 0 17.6 -1.5"/><path class="l" d="M26.2 5.6v8H18.4z"/><path class="l" d="M5.8 26.4v-8h7.8z"/>`,
  swap: `<path class="l" d="M4 8h15V4.2l7.5 5.3L19 14.8V11H4z"/><path class="m" d="M28 24H13v3.8l-7.5-5.3L13 17.2V21h15z"/>`,
  hp: `<path class="l" d="M12 4h8v8h8v8h-8v8h-8v-8H4v-8h8z"/><path class="ln" d="M12 12h8v8h-8z"/>`,
  loot: `<path class="w" d="M4 16.5h24v11H4z"/><path class="wl" d="M6.5 7l19-2.5 1.5 6L8 13z"/><circle class="a" cx="16" cy="15" r="4.5"/><path class="ln" d="M4 21.5h24M12 16.5v11"/><path class="lnl" d="M14.5 13.6l3 2.8"/>`,

  // ——— состояния героя ———
  blood: `<path class="r" d="M16 3.8c4 6 8.2 10.4 8.2 15a8.2 8.2 0 0 1-16.4 0c0-4.6 4.2-9 8.2-15z"/><path class="lnl" d="M12 19.5a4.2 4.2 0 0 0 3 4"/>`,
  flame: `<path class="fl" d="M16 3c1 5 8.4 8 8.4 15.3a8.4 8.4 0 0 1-16.8 0c0-4.1 2.1-6.2 4.2-8.4 0 3.1 1 5.2 3.1 5.2-1-4.2 0-8.3 1.1-12.1z"/><path class="a" d="M16 18c2.1 2.1 3.6 3.6 3.6 6.2a3.6 3.6 0 0 1-7.2 0c0-2.1 2.1-3.1 3.6-6.2z"/>`,
  bolt: `<path class="i" d="M18.5 2.5L6.5 18h7.4L11.5 29.5 25.5 13.5h-7.6z"/>`,
  emp: `<path class="is" d="M3 16c2.6-5 5.2-5 7.8 0s5.2 5 7.8 0 5.2-5 7.8 0"/><path class="ls" d="M6 26.5l20-21"/>`,
  poison: `<path class="pz" d="M16 3.8c4 6 8.2 10.4 8.2 15a8.2 8.2 0 0 1-16.4 0c0-4.6 4.2-9 8.2-15z"/><circle class="k" cx="13.2" cy="18" r="1.9"/><circle class="k" cx="18.8" cy="18" r="1.9"/><path class="ln" d="M13 23.5h6M14.5 22v3M17.5 22v3"/>`,

  // ——— тревога, время, угроза ———
  eye: `<path class="l" d="M2.5 16C6 9.5 10.5 7 16 7s10 2.5 13.5 9C26 22.5 21.5 25 16 25S6 22.5 2.5 16z"/><circle class="h" cx="16" cy="16" r="5.6"/><circle class="l" cx="14" cy="14" r="1.6"/>`,
  siren: `<path class="ls" d="M16 2.8v3.2M5.2 7.6l2.3 2.3M26.8 7.6l-2.3 2.3M2.6 17h3M26.4 17h3"/><path class="l" d="M9.5 22v-7a6.5 6.5 0 0 1 13 0v7z"/><rect class="l" x="6.5" y="22" width="19" height="5.5" rx="1.6"/><path class="h" d="M13 15.5a3 3 0 0 1 3-3v2a1 1 0 0 0-1 1z"/>`,
  cleaner: `<path class="l" d="M11 3.5h10l2.2 6.5v8l3.3 2.2v9.3H21v-6.2H11v6.2H5.5v-9.3L8.8 18v-8z"/><circle class="h" cx="16" cy="10" r="3.2"/><path class="ln" d="M8.8 18h14.4"/>`,
  moon: `<path class="l" d="M20.5 4.2a11.8 11.8 0 1 0 7.3 19.9A10.2 10.2 0 0 1 20.5 4.2z"/>`,
  sun: `<path class="as" d="M16 2.8v4M16 25.2v4M2.8 16h4M25.2 16h4M6.7 6.7l2.8 2.8M22.5 22.5l2.8 2.8M6.7 25.3l2.8-2.8M22.5 9.5l2.8-2.8"/><circle class="a" cx="16" cy="16" r="6.4"/>`,
  skull: `<path class="l" d="M16 4c-6.5 0-11 4.5-11 10.5 0 3.5 1.5 6 4 7.5V27.5h14V22c2.5-1.5 4-4 4-7.5C27 8.5 22.5 4 16 4z"/><circle class="h" cx="11.5" cy="15" r="3"/><circle class="h" cx="20.5" cy="15" r="3"/><path class="h" d="M16 18.6l-1.8 3h3.6z"/><path class="ln" d="M13 24v3.5M16 24v3.5M19 24v3.5"/>`,
  steps: `<rect class="l" x="6.5" y="4.5" width="7" height="23" rx="2.4"/><rect class="l" x="18.5" y="4.5" width="7" height="23" rx="2.4"/><path class="ln" d="M6.5 9.5h7M6.5 14h7M6.5 18.5h7M6.5 23h7M18.5 9.5h7M18.5 14h7M18.5 18.5h7M18.5 23h7"/>`,

  // ——— стороны мира ———
  mast: `<path class="d" d="M14.3 8.5h3.4l6.8 20.5h-17z"/><path class="lnl" d="M12.3 22l7.8-6M11.2 26.5l10.2-4.4M13.6 15.5h4.8"/><circle class="r" cx="16" cy="6.2" r="3.4"/>`,
  arc: `<path class="as2" d="M5.5 22.5a10.5 10.5 0 0 1 21 0"/><path class="as2" d="M3.5 27h6M13 27h6M22.5 27h6"/>`,
  nadzor: `<circle class="rs" cx="16" cy="16" r="10.5"/><rect class="r" x="14.4" y="8.5" width="3.2" height="15" rx="1.6"/>`,
  opekun: `<circle class="ms" cx="16" cy="16" r="11"/><path class="as2" d="M9.5 19.5a6.5 6.5 0 0 1 13 0"/>`,

  // ——— убежище и карта ———
  house: `<path class="l" d="M5 15L16 6l11 9v13H5z"/><path class="ter" d="M2.5 16L16 4.5 29.5 16l-2.2 2.3L16 8.6 4.7 18.3z"/><rect class="w" x="13.5" y="19" width="5" height="9"/><rect class="a" x="7.5" y="18.5" width="4" height="4" rx=".8"/>`,
  shovel: `<g transform="rotate(40 16 16)"><rect class="w" x="14.5" y="2.5" width="3" height="16" rx="1.2"/><path class="st" d="M10.5 18h11v5c0 4-2.5 6.5-5.5 7-3-.5-5.5-3-5.5-7z"/><rect class="d" x="12.5" y="1" width="7" height="3" rx="1.2"/></g>`,
  sleep: `<path class="l" d="M14.5 8.5a10 10 0 1 0 9.2 14 8.6 8.6 0 0 1-9.2-14z"/><path class="lsz" d="M18.5 4.5h5l-5 5h5M24.5 12.5H28l-3.5 3.5H28"/>`,
  check: `<path class="gs2" d="M6 16.5l6.5 6.5L26 9.5"/>`,
  cross: `<path class="xs" d="M9 9l14 14M23 9L9 23"/>`,
  minus: `<path class="ls4" d="M8 16h16"/>`,
  lock: `<path class="sts" d="M11 14.5V11a5 5 0 0 1 10 0v3.5"/><rect class="m" x="7" y="14" width="18" height="14.5" rx="3"/><circle class="k" cx="16" cy="20" r="2"/><rect class="k" x="15" y="20" width="2" height="4.6" rx="1"/>`,
  blueprint: `<rect class="bp" x="5.5" y="7" width="22" height="18" rx="1.5"/><rect class="bpl" x="3.5" y="5" width="5.2" height="22" rx="2.6"/><path class="lnl" d="M12 12h11M12 16h7M12 20h11"/>`,
  keycard: `<rect class="t1" x="4" y="8" width="24" height="16.5" rx="3"/><rect class="d" x="4" y="11.5" width="24" height="3.6"/><rect class="a" x="7.5" y="18" width="5.6" height="4" rx="1"/>`,
  door: `<rect class="i" x="12.5" y="2.4" width="7" height="3.2" rx="1.6"/><rect class="m" x="6" y="6.5" width="20" height="22" rx="3"/><circle class="d" cx="16" cy="17.5" r="5.6"/><path class="lnl" d="M16 12v11M10.5 17.5h11"/>`,
  wave: `<circle class="i" cx="7" cy="16" r="3.2"/><path class="is" d="M12.5 10.5a8 8 0 0 1 0 11M17 7a13 13 0 0 1 0 18M21.5 3.8a18 18 0 0 1 0 24.4"/>`,
  diamond: `<path class="ev" d="M16 3l13 13-13 13L3 16z"/><path class="l" d="M16 10l6 6-6 6-6-6z"/>`,
  exit: `<rect class="w" x="4.5" y="5" width="13" height="22.5" rx="1.6"/><path class="a" d="M16.5 12h7V7.8l6 8.2-6 8.2V20h-7z"/>`,
  star: `<path class="a" d="M16 3.5l3.7 7.6 8.3 1.2-6 5.9 1.4 8.3L16 22.6l-7.4 3.9L10 18.2 4 12.3l8.3-1.2z"/>`,
  heart: `<path class="hrt" d="M16 27S4 19.5 4 11.5A6 6 0 0 1 16 9a6 6 0 0 1 12 2.5C28 19.5 16 27 16 27z"/>`,
  ribbon: `<path class="i" d="M9 4h14v24l-7-5-7 5z"/><path class="ln" d="M9 9h14"/>`,
  radio: `<rect class="w" x="3.5" y="9" width="25" height="17.5" rx="3"/><path class="ln" d="M8 4l8 5"/><rect class="gl" x="6.5" y="12" width="11" height="11.5" rx="1.6"/><circle class="l" cx="23" cy="15" r="2.6"/><rect class="a" x="20" y="20.5" width="6" height="2.4" rx="1"/>`,

  // ——— машины ———
  mower: `<rect class="d" x="3" y="19.5" width="6" height="8" rx="2"/><rect class="d" x="23" y="19.5" width="6" height="8" rx="2"/><rect class="l" x="5" y="12.5" width="22" height="11.5" rx="3.2"/><rect class="co" x="5" y="17" width="22" height="2.2"/><rect class="l" x="10" y="5.5" width="12" height="8.5" rx="2.6"/><rect class="gl" x="12" y="7.5" width="8" height="4.6" rx="1.2"/><circle class="i" cx="14.3" cy="9.8" r="1"/><circle class="i" cx="17.7" cy="9.8" r="1"/>`,
  golem: `<rect class="d" x="9" y="23" width="5" height="6" rx="1.2"/><rect class="d" x="18" y="23" width="5" height="6" rx="1.2"/><circle class="m" cx="6.5" cy="9" r="4"/><circle class="m" cx="25.5" cy="9" r="4"/><rect class="ind" x="7.5" y="9.5" width="17" height="15" rx="2.2"/><path class="ln" d="M7.5 20.5h17"/><rect class="gl" x="11.5" y="12.5" width="9" height="4.6" rx="1.2"/><circle class="r" cx="16" cy="14.8" r="1.5"/>`,

  // ——— роли работников ———
  saw: `<rect class="d" x="17" y="2.8" width="5" height="15" rx="2" transform="rotate(32 19.5 10.3)"/><circle class="st" cx="12.5" cy="19.5" r="9.3"/><path class="ln" d="M12.5 10.2v3M21.8 19.5h-3M12.5 28.8v-3M3.2 19.5h3M5.9 12.9l2.1 2.1M19.1 26.1L17 24M5.9 26.1L8 24M19.1 12.9L17 15"/><circle class="d" cx="12.5" cy="19.5" r="2.6"/>`,
  drill: `<path class="st" d="M16 30l-5.5-12h11z"/><path class="ln" d="M12.5 21.5l6.5 2M13.8 25l4 1.3"/><rect class="ind" x="8.5" y="3.5" width="15" height="15" rx="3.2"/><rect class="gl" x="11.5" y="6.5" width="9" height="4.5" rx="1.2"/>`,
  watering: `<path class="sts" d="M22 12l6-5"/><path class="mg" d="M5 12h17v11.5a3.5 3.5 0 0 1-3.5 3.5h-10A3.5 3.5 0 0 1 5 23.5z"/><path class="ln" d="M8 6.8c2-2 7-2 9 0V12"/><circle class="i" cx="29" cy="10.5" r="1.2"/>`,
  magnet: `<path class="m" d="M6.5 5h6.4v12.3a3.1 3.1 0 0 0 6.2 0V5h6.4v12.3a9.5 9.5 0 0 1-19 0z"/><rect class="l" x="6.5" y="5" width="6.4" height="4.4"/><rect class="l" x="19.1" y="5" width="6.4" height="4.4"/>`,
  rod: `<path class="sts" d="M4 28C9 15 16 7 27 3.5"/><path class="lnl" d="M27 3.5V22"/><circle class="l" cx="27" cy="23.5" r="2.6"/><rect class="d" x="3" y="22.5" width="4" height="7" rx="1.4" transform="rotate(22 5 26)"/>`,
  cart: `<rect class="w" x="11" y="7.5" width="12.5" height="9" rx="1"/><path class="sts" d="M3 6h4l3 14h14.5l3-10H8.5"/><circle class="d" cx="12" cy="25" r="2.6"/><circle class="d" cx="22.5" cy="25" r="2.6"/>`,
  seed: `<rect class="wl" x="7" y="4" width="18" height="24" rx="2"/><path class="ln" d="M7 9h18"/><circle class="lf" cx="16" cy="18" r="4.6"/><path class="ln" d="M16 22.5v3"/>`,
};

const STROKE = 'ln lnl ls ls4 lsz as as2 rs is gs2 xs tube sts aus ks ks2 ms';

/** Разметка значка. cls — дополнительные классы: mono, ink, s24/s48. */
export function icon(name, cls = '') {
  const body = ICONS[name];
  if (!body) return `<svg class="ico ${cls}" viewBox="0 0 32 32"><rect x="4" y="4" width="24" height="24" fill="#f0f"/></svg>`;
  return `<svg class="ico ${cls}" viewBox="0 0 32 32" aria-hidden="true"><g class="sil">${body}</g><g class="col">${body}</g></svg>`;
}

/** Заменяет все <i data-i="имя"> на SVG, сохраняя классы и стиль. */
export function hydrateIcons(root = document) {
  root.querySelectorAll('i[data-i]').forEach((el) => {
    const tmp = document.createElement('div');
    tmp.innerHTML = icon(el.dataset.i, el.className);
    const svg = tmp.firstElementChild;
    if (el.getAttribute('style')) svg.setAttribute('style', el.getAttribute('style'));
    if (el.title) svg.insertAdjacentHTML('afterbegin', `<title>${el.title}</title>`);
    el.replaceWith(svg);
  });
}

export const STROKE_CLASSES = STROKE.split(' ');
