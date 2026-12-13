// 11 значков кнопки действия (design/ТЗ — кнопка действия.md §3.3), Интерфейс 2.0: одна плоская семья
// с тёмной обводкой (кнопка жёлтая). Мод подменяет значок ключом action_<вид>.
import type { ActionKind } from '../action';
import { registry } from '../sim';

const INK = 'stroke="#0A0E13" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"';
/** рабочая перчатка ладонью вперёд, пальцами вверх; с крагой */
const GLOVE = `<path d="M13 24V11a2.5 2.5 0 0 1 5 0v9V8a2.5 2.5 0 0 1 5 0v12V10a2.5 2.5 0 0 1 5 0v11v-6a2.5 2.5 0 0 1 5 0v11c0 6-4 10-10 10-5 0-7-2-9.500-6l-5-7.5a2.6 2.6 0 0 1 4.200-3z" fill="#FF9040" ${INK}/><path d="M15 33h16v5H15z" fill="#4D9DFF" ${INK}/>`;

/** черенок инструмента по диагонали, рабочий конец вверху справа */
const HAFT = `<path d="M5 31L23 13l5 5L10 36c-1.500 1.500-3.500 1.500-5 0s-1.500-3.500 0-5z" fill="#FF9040" ${INK}/>`;

const DRAWN: Record<ActionKind, string> = {
  chop: `${HAFT}<path d="M17 12l9-9 6 6c5 0 7 3 7 7-2 7-7 11-13 12 1-5 0-8-3-10z" fill="#DCE4EC" ${INK}/><path d="M36 16c-1 4-4 7-7 8" fill="none" stroke="#8291A5" stroke-width="2" stroke-linecap="round"/>`,
  mine: `${HAFT}<path d="M9 7c11-6 23-3 28 5 2 4 2 9 0 15-2-9-6-13-11-15l-2 2-5-5z" fill="#DCE4EC" ${INK}/>`,
  dig: `<path d="M9 31l16-16" stroke="#0A0E13" stroke-width="8" stroke-linecap="round" fill="none"/><path d="M9 31l16-16" stroke="#FF9040" stroke-width="4" stroke-linecap="round" fill="none"/><path d="M3 30l7 7" ${INK} fill="none" style="stroke-width:5"/><path d="M20 12l9-9c6 0 9 3 9 9l-9 9c-2 1-4 1-5 0l-4-4c-1-1-1-3 0-5z" fill="#DCE4EC" ${INK}/>`,
  search: `<path d="M3 13h26v21H3z" fill="#FF9040" ${INK}/><path d="M3 13l4-6h18l4 6z" fill="#C9682A" ${INK}/><path d="M3 20h26" fill="none" ${INK}/><path d="M31 31l6 6" stroke="#0A0E13" stroke-width="7" stroke-linecap="round" fill="none"/><circle cx="25" cy="25" r="9" fill="#EEF3F8" ${INK}/><circle cx="25" cy="25" r="5" fill="#4D9DFF"/>`,
  gather: `<g transform="translate(-2 2) scale(.94)">${GLOVE}</g><circle cx="31" cy="9" r="5.500" fill="#FF5A5F" ${INK}/><path d="M31 4c1-3 4-3.500 6-2-1 2.500-3.500 3.500-6 2z" fill="#5ED36A" ${INK}/>`,
  take: `<path d="M12 6h16v15H12z" fill="#4D9DFF" ${INK}/><path d="M18 6h4v6h-4z" fill="#EEF3F8"/><path d="M3 24h7l8-1h8a2.600 2.600 0 0 1 0 5.200h-7h8l7-5a2.700 2.700 0 0 1 3.500 4L29 35c-2 1.500-4 2-7 2H10H3z" fill="#FF9040" ${INK}/><path d="M3 23h6v15H3z" fill="#1C4A80" ${INK}/>`,
  open: `<path d="M6 8l27-5 2 9-27 5z" fill="#4D9DFF" ${INK}/><path d="M6 20h28v17H6z" fill="#1C4A80" ${INK}/><path d="M9 20h22v5H9z" fill="#0A0E13"/><path d="M17 25h6v6h-6z" fill="#EEF3F8" ${INK}/>`,
  pick: `<g transform="translate(40 30) rotate(180) scale(.82) translate(-3 -2)">${GLOVE}</g><path d="M13 33h14v5H13z" fill="#4D9DFF" ${INK}/><path d="M4 38h32" fill="none" ${INK}/>`,
  hack: `<path d="M2 12c9-1 8 8 17 8" fill="none" stroke="#0A0E13" stroke-width="7" stroke-linecap="round"/><path d="M2 12c9-1 8 8 17 8" fill="none" stroke="#FF5A5F" stroke-width="4" stroke-linecap="round"/><path d="M38 30c-9 1-8-8-17-8" fill="none" stroke="#0A0E13" stroke-width="7" stroke-linecap="round"/><path d="M38 30c-9 1-8-8-17-8" fill="none" stroke="#4D9DFF" stroke-width="4" stroke-linecap="round"/><path d="M24 3l-7 14h5l-4 11 11-15h-5l4-10z" fill="#EEF3F8" ${INK}/>`,
  leave: `<path d="M5 4h18v32H5z" fill="#1C4A80" ${INK}/><path d="M9 8h10v24H9z" fill="#0A0E13"/><path d="M14 16h12v-7l12 11-12 11v-7H14z" fill="#5ED36A" ${INK}/>`,
  revive: `<g transform="translate(-4 1)">${GLOVE}</g><circle cx="30" cy="11" r="9" fill="#EEF3F8" ${INK}/><path d="M28 5.500h4v3.500h3.500v4H32v3.500h-4V13h-3.500V9H28z" fill="#1E6131"/>`,
};

export function actionIcon(kind: ActionKind): string {
  const mod = registry().icons[`action_${kind}`];
  return mod ? `<img src="${mod}" alt="">` : `<svg viewBox="0 0 40 40" aria-hidden="true">${DRAWN[kind]}</svg>`;
}
