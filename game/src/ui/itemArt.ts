// Значки вещей для окон: те же файлы, что у игры (art/export/icons); нет значка — серый силуэт по виду вещи, не буква.
import { gearKind, type GearKind } from '../sim/index.ts';

const FILES = import.meta.glob<string>(
  '../../../art/export/icons/{res,tool,med,part,food,core,gun,wpn,ammo,kit,bat,thr,pack,ar,cl,seed,crop,herb,dye,bp,card,key}_*_128.png',
  { eager: true, query: '?url', import: 'default' },
);
/** вещь и файл значка названы по-разному */
const ALIAS: Record<string, string> = {
  bp_cloth: 'pack_cloth', bp_dural: 'pack_dural', bp_titan: 'pack_ti', bp_fragment: 'bp_scrap_1',
  crop_potato: 'res_potato', crop_carrot: 'res_carrot', crop_corn: 'res_corn', crop_pumpkin: 'res_pumpkin', herb_chamomile: 'res_chamomile',
  crop_rapeseed: 'crop_rapeseed_ripe', crop_pepper: 'crop_pepper_ripe',
};

export const itemArt = (id: string): string | undefined => FILES[`../../../art/export/icons/${ALIAS[id] ?? id}_128.png`];

type Shape = GearKind | 'tool' | 'part' | 'plant' | 'dye' | 'sheet' | 'box';

const SHAPES: Record<Shape, string> = {
  helm: '<path d="M4 21.5c0-8 5.3-13.5 12-13.5s12 5.5 12 13.5zM2 22h28v4H2z"/>',
  body: '<path d="M9 4.5l7 2.5 7-2.5 5 3-1.6 7.5.6 13.5H5l.6-13.5L4 7.5z"/>',
  boots: '<path d="M6 3.5h9v13.5l9.6 3.6c2.4.9 3.4 2.4 3.4 4.4v4H5z"/>',
  pack: '<path d="M11 7V4h10v3h-2.4V6h-5.2v1zM7 12c0-3 3-5 9-5s9 2 9 5l1 16H6z"/>',
  weapon: '<path d="M4 24l4 4 7-7 2 2 3-3-2-2L29 7V3h-4L14 14l-2-2-3 3 2 2z"/>',
  fit_head: '<path d="M5 19c0-8 4.8-12 11-12s11 4 11 12v6H4v-6z"/>',
  fit_face: '<path d="M9 10.5c2.4-2.6 4.6-3.6 7-3.6s4.6 1 7 3.6l-1 9.6c-1.4 3-3.6 4.4-6 4.4s-4.6-1.4-6-4.4z"/><circle cx="6.5" cy="18" r="4"/><circle cx="25.500" cy="18" r="4"/>',
  fit_top: '<path d="M11 4l5 3 5-3 6 3 3 15-4 1-1.4-8.6V29H7.4V14.4L6 23l-4-1L5 7z"/>',
  fit_bottom: '<path d="M7 4h18l2 25h-7.6L16 13l-3.4 16H5z"/>',
  fit_feet: '<path d="M3 15c3 0 5-2 6.400-5l9.600 6.600c3 1.600 7 2 9.400 3.400 1.600 1 1.600 3.600 1.600 7.800H3z"/>',
  fit_acc: '<path d="M9.5 2h13l-1.4 8.5h-10.2zM10.9 21.5h10.2l1.4 8.5h-13z"/><circle cx="16" cy="16" r="9"/>',
  tool: '<path d="M5 25l12-12-3-3 6-6 8 8-6 6-3-3L7 27z"/>',
  part: '<path fill-rule="evenodd" d="M13 3h6l1 4 3 1.4 3.6-2.2 4 4-2.2 3.6L30 17v6l-4 1-1.4 3-18-.2L5 24l-4-1v-6l4-1 1.4-3-2.200-3.600 4-4L12 8l1-1zM16 11a5 5 0 1 0 0 10 5 5 0 0 0 0-10z"/>',
  plant: '<path d="M15 29V17C8 18 4 13 4 6c8 0 12 4 12 9 1-6 5-10 12-10 0 8-4 12-11 12v12z"/>',
  dye: '<path d="M7 8h18v4H7zM8 13h16v13c0 2-2 3-8 3s-8-1-8-3zM12 3h8v4h-8z"/>',
  sheet: '<path d="M7 3h13l6 6v20H7z"/>',
  box: '<path d="M4 9l12-6 12 6v14l-12 6-12-6zM16 15L6 10v2l9 5v10h2V17l9-5v-2z" fill-rule="evenodd"/>',
};

const shapeOf = (id: string): Shape =>
  gearKind(id) ?? (/^tool_/.test(id) ? 'tool' : /^part_/.test(id) ? 'part' : /^(seed|crop|herb)_/.test(id) ? 'plant'
    : /^dye_/.test(id) ? 'dye' : /^bp_/.test(id) ? 'sheet' : 'box');

const draw = (shape: Shape, size: number) =>
  `<svg class="sw-shape" width="${size}" height="${size}" viewBox="0 0 32 32" fill="currentColor" aria-hidden="true">${SHAPES[shape]}</svg>`;

export const silhouette = (id: string, size: number): string => draw(shapeOf(id), size);
/** пустое место под вещь этого вида */
export const slotShape = (kind: GearKind, size: number): string => draw(kind, size);
