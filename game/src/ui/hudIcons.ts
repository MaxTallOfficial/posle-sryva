// Значки HUD двора и стройки — из символов макетов C_hud_home и C_s_build (Интерфейс 2.0).
const P = {
  food: '<path d="M3 15h26c0 7-5.4 12-13 12S3 22 3 15z" fill="#D9B36C"/><path d="M8 13c0-4 3.6-7 8-7s8 3 8 7z" fill="#9A6234"/><path d="M6 18.4c1.4 3.4 4.4 5.6 8 6" stroke="#F1D9A6" stroke-width="1.6" fill="none" stroke-linecap="round"/>',
  menu: '<path d="M5 8h22v3H5zM5 14.5h22v3H5zM5 21h14v3H5z" fill="#DCE4EC"/>',
  bell: '<path d="M16 4c-5 0-8 3.6-8 8.4v5.2L5.4 22v1.6h21.2V22L24 17.6v-5.2C24 7.6 21 4 16 4z" fill="#DCE4EC"/><path d="M12.6 25.4a3.4 3.4 0 0 0 6.8 0z" fill="#DCE4EC"/><path d="M10.4 12.4c0-2.6 1.4-4.6 3.8-5.4" stroke="#fff" stroke-width="1.4" fill="none" stroke-linecap="round"/>',
  hand: '<path d="M9 15V7.6a2 2 0 0 1 4 0V14V5.6a2 2 0 0 1 4 0V14V7a2 2 0 0 1 4 0v8V10a2 2 0 0 1 4 0v9.4c0 5.6-3.4 9.6-9 9.6-4 0-6-2-8-5l-3.4-5.4a2 2 0 0 1 3.4-2z" fill="#0A0E13"/><path d="M13 14V5.6M17 14V7M21 15V10" stroke="#E8F23C" stroke-width="1"/>',
  tablet: '<path d="M6 3h20l2 2v22l-2 2H6l-2-2V5z" fill="#7F8DA0"/><path d="M7 6h18v18H7z" fill="#18222E"/><path d="M9 8h6.4v6.4H9z" fill="#FFC24D"/><path d="M16.6 8H23v6.4h-6.4z" fill="#4D9DFF"/><path d="M9 15.6h6.4V22H9z" fill="#5ED36A"/><path d="M16.6 15.6H23V22h-6.4z" fill="#B98CFF"/><circle cx="16" cy="26.6" r="1.1" fill="#DCE4EC"/>',
  coin: '<ellipse cx="16" cy="18.4" rx="12" ry="10.6" fill="#A8661C"/><ellipse cx="16" cy="15.6" rx="12" ry="10.6" fill="#FFC24D"/><ellipse cx="16" cy="15.6" rx="8.4" ry="7.2" fill="none" stroke="#E0952B" stroke-width="1.6"/><path d="M11.6 17.6a4.4 4.4 0 0 1 8.8 0" stroke="#6E3F0E" stroke-width="2.4" fill="none" stroke-linecap="round"/>',
  goal: '<path d="M7 3v27" stroke="#A8B5C3" stroke-width="2.6" stroke-linecap="round"/><path d="M8.4 5h17l-4 5.6 4 5.6h-17z" fill="#5ED36A"/><path d="M8.4 5h6v11.2h-6z" fill="#3A9A48"/>',
  back: '<path d="M14 6L4 16l10 10v-6.4h14v-7.2H14z" fill="#DCE4EC"/>',
  close: '<path d="M6 9l3-3 7 7 7-7 3 3-7 7 7 7-3 3-7-7-7 7-3-3 7-7z" fill="#DCE4EC"/>',
  check: '<path d="M4.6 16.6l3-3 5.4 5.4L24.4 7.6l3 3L13 25z" fill="currentColor"/>',
  lock: '<path d="M10.4 14v-3.4a5.6 5.6 0 0 1 11.2 0V14" stroke="#7F8DA0" stroke-width="3" fill="none"/><path d="M7 14h18v13H7z" fill="#DCE4EC"/><path d="M15 18.6h2v4.4h-2z" fill="#3B4757"/>',
  bag: '<path d="M12.6 6.4a3.4 3.4 0 0 1 6.8 0" stroke="#7F8DA0" stroke-width="2.2" fill="none"/><path d="M5 12.4C5 8.8 8.6 6 16 6s11 2.8 11 6.4V26a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3z" fill="#DCE4EC"/><path d="M5 12.4C5 8.8 8.6 6 16 6s11 2.8 11 6.4v4.4C23.6 18 20 18.6 16 18.6S8.4 18 5 16.8z" fill="#7F8DA0"/><path d="M10 21.4h12V27H10z" fill="#7F8DA0"/><path d="M14.6 16.6h2.8v3.6h-2.8z" fill="#3B4757"/><path d="M3 15v8M29 15v8" stroke="#7F8DA0" stroke-width="2.4" stroke-linecap="round"/>',
  rotate: '<path d="M25 16a9 9 0 1 1-3-6.7" stroke="#DCE4EC" stroke-width="3.4" fill="none"/><path d="M25.6 4v8.6H17z" fill="#DCE4EC"/>',
};

export function ui(name: keyof typeof P, size: number): string {
  return `<svg width="${size}" height="${size}" viewBox="0 0 32 32" aria-hidden="true">${P[name]}</svg>`;
}
