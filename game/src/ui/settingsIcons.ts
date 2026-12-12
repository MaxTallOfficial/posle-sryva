// Значки разделов настроек — из макета C_settings (Интерфейс 2.0), цвет берут у строки
const svg = (body: string) => `<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">${body}</svg>`;

export const SET_ICONS = {
  sound: svg('<path d="M4 9v6h4l5 4V5L8 9z" fill="currentColor"/><path d="M16 8c2 2 2 6 0 8" fill="none" stroke="currentColor" stroke-width="2"/>'),
  screen: svg('<rect x="3" y="5" width="18" height="12" rx="1.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M9 21h6" stroke="currentColor" stroke-width="2"/>'),
  graphics: svg('<path d="M12 4l9 5-9 5-9-5z" fill="currentColor"/><path d="M4 14l8 5 8-5" fill="none" stroke="currentColor" stroke-width="2"/>'),
  control: svg('<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="currentColor"/>'),
  account: svg('<circle cx="12" cy="8" r="4" fill="currentColor"/><path d="M4 21c1-9 15-9 16 0z" fill="currentColor"/>'),
};
