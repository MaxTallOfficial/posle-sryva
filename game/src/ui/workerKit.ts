// Общее для окна станка, «Работников», карточки и расстановки: тексты, значки, статусы. Числа — из sim.
import { BUILDING_NAME, ITEM_NAME, MASTER_QUEUE, PER_ROLE, RING, TEND_BEDS, WORKERS, accrue, collectWorker, hasMaster, junkNear, onJunk, type ResourceId, type Shelter, type Worker, type WorkerResult, type WorkerRole, type Yield } from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { duration } from '../strings';

const ICONS = import.meta.glob<string>('../../../art/export/icons/{worker_*_1,worker_post,bed}_128.png', { eager: true, query: '?url', import: 'default' });
export const roleIcon = (role: WorkerRole): string => ICONS[`../../../art/export/icons/${role}_1_128.png`] ?? '';
export const postIcon = ICONS['../../../art/export/icons/worker_post_128.png'] ?? '';

export const bedIcon = ICONS['../../../art/export/icons/bed_128.png'] ?? '';

export const ROLES = Object.keys(WORKERS) as WorkerRole[];

/** формы роли: винительный («Разобрать дровосека?»), «дровосеки 1/2», «дровосеков уже двое» */
const FORMS: Record<WorkerRole, [acc: string, few: string, many: string]> = {
  worker_woodcutter: ['дровосека', 'дровосеки', 'Дровосеков'],
  worker_mason: ['каменщика', 'каменщики', 'Каменщиков'],
  worker_smith: ['кузнеца', 'кузнецы', 'Кузнецов'],
  worker_gardener: ['огородника', 'огородники', 'Огородников'],
  worker_scrapper: ['разборщика', 'разборщики', 'Разборщиков'],
  worker_medic: ['медика', 'медики', 'Медиков'],
};

/** подпись на плитке роли */
export const ROLE_NOTE: Record<WorkerRole, string> = {
  worker_woodcutter: 'Приносит брёвна',
  worker_mason: 'Приносит камень',
  worker_smith: 'Мастер кузницы',
  worker_gardener: 'Ведёт грядки',
  worker_scrapper: 'Приносит лом',
  worker_medic: 'Мастер медпункта',
};

/** родительный для «Не хватает …» */
const GEN: Partial<Record<ResourceId, string>> = {
  part_frame_1: 'каркаса', part_drive_1: 'привода', part_control_1: 'платы управления', core_simple: 'простого ядра',
  res_planks: 'досок', res_blocks: 'блоков', res_iron: 'железа',
};
export const lackText = (id: ResourceId) => `Не хватает ${GEN[id] ?? `: ${ITEM_NAME[id].toLowerCase()}`}`.replace(' :', ':');

const PLURAL: Partial<Record<ResourceId, [string, string, string]>> = {
  res_logs: ['бревно', 'бревна', 'брёвен'],
  res_stone: ['камень', 'камня', 'камней'],
};
export function plural(n: number, [one, few, many]: [string, string, string]): string {
  const d = n % 10, h = n % 100;
  return d === 1 && h !== 11 ? one : d >= 2 && d <= 4 && (h < 12 || h > 14) ? few : many;
}
/** «24 бревна», «12 лома»; остальное — «Проволока ×2» */
export function amount(id: ResourceId, n: number): string {
  const f = PLURAL[id];
  if (f) return `${n} ${plural(n, f)}`;
  return id === 'res_scrap_iron' ? `${n} лома` : `${ITEM_NAME[id]} × ${n}`;
}
export const yieldText = (y: Yield): string => {
  const list = (Object.entries(y) as [ResourceId, number][]).filter(([, n]) => n > 0);
  return list.length ? list.map(([id, n]) => amount(id, n)).join(', ') : 'пока ничего';
};

/** штук в сутки при обычной ходке */
export const perDay = (role: WorkerRole, k = 1): number => Math.floor(86_400 / (WORKERS[role].trip! * k));

export function roleHint(role: WorkerRole): string {
  const def = WORKERS[role];
  if (def.gathers) return role === 'worker_scrapper' ? `${perDay(role)} лома в день, если он рядом`
    : `${amount(def.gathers, perDay(role))} в день, если ${role === 'worker_woodcutter' ? 'лес' : 'камень'} рядом`;
  if (def.workshop) return `${BUILDING_NAME[def.workshop]}: в очереди до ${MASTER_QUEUE} вещей`;
  return `До ${TEND_BEDS} грядок рядом`;
}

/** чего не хватает роли: станка нужного уровня и мастерской */
export function roleLock(s: Shelter, role: WorkerRole): string {
  const def = WORKERS[role];
  const rig = s.base.buildings.assembly_rig?.level ?? 0;
  const low = rig < def.rig;
  const shop = def.workshop && !s.base.buildings[def.workshop];
  if (low) return `Нужен станок ур. ${def.rig}${shop ? ` и ${BUILDING_NAME[def.workshop!].toLowerCase()}` : ''}`;
  if (shop) return def.workshop === 'forge' ? 'Нужна кузница' : `Нужен ${BUILDING_NAME[def.workshop!].toLowerCase()}`;
  // мастер один на мастерскую: место освобождает разбор (sim: has_master)
  if (hasMaster(s, role)) return `${def.name} уже есть`;
  return '';
}

export const workshopOf = (w: Worker) => typeof w.at === 'object' && 'workshop' in w.at ? w.at.workshop : null;
export const isGatherer = (w: Worker) => !WORKERS[w.role].workshop;

export const placeName = (w: Worker): string => {
  const shop = workshopOf(w);
  return shop ? BUILDING_NAME[shop] : w.at === 'reserve' ? 'В резерве' : onJunk(w) ? 'Свалка' : 'Убежище';
};

/** работник Свалки, а игрок не там: его только проведать («Поехать») */
export const farAway = (s: Shelter, w: Worker) => onJunk(w) && !s.sortie?.peace;
/** на Свалке выбраны все узлы в кольце: работник стоит */
export function dry(s: Shelter, w: Worker): boolean {
  const res = WORKERS[w.role].gathers;
  return !!res && onJunk(w) && !junkNear(s, res, w.at, RING).length;
}
/** «Поехать»: мирная поездка на зачищенную Свалку; сцену открывает visit */
export function goVisit(save: Opened, visit: () => void): void {
  const r = save.act({ t: 'visit_start' });
  if (r.t === 'visit_start' && r.ok) visit();
}

/** остаток заряда добытчика — до часов, меньше часа — минутами */
const chargeLeft = (ms: number) => {
  if (ms < 3_600_000) return timeLeft(ms);
  const h = Math.round(ms / 3_600_000);
  if (h <= 24) return `${h} ч`;
  const d = Math.floor(h / 24);
  return `${d} ${plural(d, ['день', 'дня', 'дней'])}${h % 24 ? ` ${h % 24} ч` : ''}`;
};
export const charged = (w: Worker, now: number) => isGatherer(w) ? w.chargeUntil > now : !!w.charge;
/** добытчику заряд — по часам, мастеру — остаток времени работы; ещё не заряжали — просим батарею */
export const chargeText = (w: Worker, now: number) => !charged(w, now) ? (w.chargeUntil ? 'кончился' : 'нужна батарея')
  : `на ${isGatherer(w) ? chargeLeft(w.chargeUntil - now) : timeLeft(w.charge!)}`;
export const stopped = (w: Worker, now: number) => isGatherer(w) && w.at !== 'reserve' && w.chargeUntil <= now;

/** строка состояния в списке: warn — оранжевая */
export function status(s: Shelter, w: Worker, now: number): { text: string; warn: boolean } {
  if (w.at === 'reserve') return { text: 'В резерве', warn: false };
  const shop = workshopOf(w);
  // мастер тратит заряд при постановке в очередь: заказанное доделает и разряженным
  if (shop) {
    if (s.base.buildings[shop]?.queue.length) return { text: 'Работает', warn: false };
    return charged(w, now) ? { text: 'Свободен', warn: false } : { text: 'Стоит, нужна батарея', warn: true };
  }
  if (dry(s, w)) return { text: 'Стоит: рядом пусто', warn: true };
  return stopped(w, now) ? { text: 'Стоит, нужна батарея', warn: true } : { text: `Заряда на ${chargeLeft(w.chargeUntil - now)}`, warn: false };
}

/** кучка на сейчас — досчёт на копии, сохранение не трогаем (случайная добыча видна после «Забрать») */
export function pileNow(s: Shelter, w: Worker, now: number): Yield {
  const copy = { ...w, pile: { ...w.pile } };
  // Свалка тратит общий запас узлов: тот же collectWorker на копии, склад не трогаем
  if (onJunk(w)) {
    const at = { ...s, sortie: { peace: true }, junk: { ...s.junk }, staff: [copy], storage: { addAll: () => {} } } as unknown as Shelter;
    return collectWorker(at, w.id, now, () => 1);
  }
  accrue(copy, now, () => 1);
  return copy.pile;
}

export const timeLeft = (ms: number) => duration(Math.max(0, ms));

export const roleLimitText = (role: WorkerRole) => `${FORMS[role][2]} уже двое`;
export const roleCount = (role: WorkerRole, n: number) => `${FORMS[role][1]} ${n}/${PER_ROLE}`;
export const accusative = (role: WorkerRole) => FORMS[role][0];

/** отказы sim */
export const WHY: Record<Exclude<WorkerResult, { ok: true }>['reason'], string> = {
  no_rig: 'Нужен станок',
  low_rig: 'Сначала улучши станок',
  no_workshop: 'Нужна мастерская',
  busy: 'Станок занят',
  not_ready: 'Ещё собирается',
  no_resources: 'Не хватает ресурсов',
  no_worker: 'Работника нет',
  no_slots: 'Мест нет',
  role_limit: 'Двое уже стоят',
  has_master: 'Мастер уже есть',
  too_far: 'Ресурс далеко',
  not_there: 'Только на Свалке', no_credits: 'Не хватает кредитов',
};

export const LOCK_SVG = '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><rect x="2" y="6" width="10" height="7" fill="currentColor"/><path d="M4 6V4a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>';
export const MOVE_SVG = '<svg width="20" height="20" viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2l5 6h-3.4v6.4H24V11l6 5-6 5v-3.4h-6.4V24H21l-5 6-5-6h3.4v-6.4H8V21l-6-5 6-5v3.4h6.4V8H11z" fill="currentColor"/></svg>';
