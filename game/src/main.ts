// Каркас «После Срыва»: сцена в стиле «Пластик и свет» с косилкой из art/export/.
// Камера — ортографическая изометрия и сетка объектов (design/Камера и сетка.md), свет — как в тесте стиля (Стиль 2.3).
import './decoders';
import './style.css';
import '@babylonjs/loaders/glTF';
import {
  Color3,
  Color4,
  DirectionalLight,
  Engine,
  GlowLayer,
  HemisphericLight,
  ImportMeshAsync,
  Scene,
  ShadowGenerator,
  SpotLight,
  type StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Material,
} from '@babylonjs/core';
import mowerUrl from '../../art/export/mower.glb?url';
import mowerWreckUrl from '../../art/export/mower_wreck.glb?url';
// торговый терминал — модель 2.0 (Tripo, art/concept/tripo/terminal)
import terminalUrl from '../../art/export/terminal_v2.glb?url';
import bench0Url from '../../art/export/workbench_0.glb?url';
import bench1Url from '../../art/export/workbench_1.glb?url';
import toolboxUrl from '../../art/export/toolbox_old.glb?url';
import toolsHeroUrl from '../../art/export/tools_hero.glb?url';
import toolsUrl from '../../art/export/tools_t1.glb?url';
import itemsP0Url from '../../art/export/items_p0.glb?url';
import itemsP1bUrl from '../../art/export/items_p1b.glb?url';
import { OUTLINE, fromBlender, look, mixLook } from './look';
import { MOWER_STATES, Mower, loadMowerFaces, type MowerState } from './mower';
import { Outline } from './outline';
import { createAutoScale } from './autoScale';
import { Workbench } from './workbench';
import { toonFromGltf } from './toon';
import { createHud } from './ui/hud';
import { initAudio, play } from './audio';
import { actSounds, isMetal, type ItemInfo } from './sound';
import { createSoundscape } from './soundscape';
import { gearKind, gearStats } from './sim/index.ts';
import { createMenu, startHint } from './ui/help';
import { createSettings } from './ui/settings';
import { fps, onPrefs, prefs, quality } from './ui/prefs';
import { createStick } from './ui/stick';
import { createOcclusion } from './occlusion';
import { IsoCamera, ISO } from './camera';
import { CELL, GridView } from './grid';
import { Placer, bodyRect, type Placeable } from './place';
import { createGround } from './ground';
import { Hero } from './hero';
import { AimRing } from './aimRing';
import { HealthFx } from './healthFx';
import { calendarView, gameDay, makeHealth } from './sim/index.ts';
import { HERO_IDS, HeroModel, loadItems, type HeroId, type SceneHooks } from './heroModel';
import { GatherScene, devToolsFrom } from './gatherScene';
import { openSave, SAVE_KEY, type Opened } from './saveStore';
import { attach, boot, forget, net, send, serverNow } from './net';
import { createAccountUi } from './ui/account';
import { ModError, openWorld, showWorldBadge } from './mods';
import { BedScene } from './bedScene';
import { createSeedPicker } from './ui/seedPicker';
import { itemArt } from './ui/itemArt';
import { TutorialScene } from './tutorialScene';
import { createGainHud } from './ui/gain';
import { createTradeWindow, type TradeWindow } from './ui/trade';
import { Stations, iconUrl } from './stations';
import { createCraftWindow, type CraftWindow } from './ui/craft';
import { createStorageWindow, type StorageWindow } from './ui/storage';
import { openStash } from './ui/stashWindow';
import { createGiftWindow, type GiftWindow } from './ui/gift';
import { createWardrobeWindow, type WardrobeWindow } from './ui/wardrobe';
import { createBuildBar, type BuildBar } from './ui/build';
import { WORKERS, dayTime, minutesLeft, stateHash, gardenerDue, type BuildingId, type ResourceId, type WorkerRole } from './sim/index.ts';
import { MSG } from './strings';
import { PlotScene } from './plotScene';
import { createPlotTag, type PlotTag } from './ui/plotTag';
import { SortieScene } from './sortieScene';
import { makeSortieHud } from './ui/sortieHud';
import { createMapWindow, type MapWindow } from './ui/mapWindow';
import { createWorkersWindow, type WorkersWindow } from './ui/workers';
import { createTasksWindow, type TasksWindow } from './ui/tasks';
import { createWorkerYard, type WorkerYard } from './workerYard';
import { createPrepWindow } from './ui/prepWindow';
import { createLootWindow } from './ui/lootWindow';
import { createSortieResults } from './ui/sortieResults';
import { VisitScene } from './visitScene';
import { touchPoint } from './ik';
import { bindAction, action, type ActionKind, type ActionTarget } from './action';
import { KEEP_EXTRA_M, RANK, pickTarget, type PickCandidate } from './sim/pick.ts';
import type { Rect } from './hero';

const canvas = document.getElementById('game') as HTMLCanvasElement;
// холсту сглаживание не нужно: на него идёт только готовая картинка с пост-эффекта (сглаживает он — outline.ts)
const engine = new Engine(canvas, false, { stencil: false, powerPreference: 'high-performance' }, false);
// плотность пикселей и частота кадров — по настройке «Графика» (ниже, onPrefs)
engine.setHardwareScalingLevel(1 / Math.min(window.devicePixelRatio || 1, 2));

const scene = new Scene(engine);
scene.ambientColor = Color3.Black();
scene.skipPointerMovePicking = true;

const v3 = (x: number, y: number, z: number) => new Vector3(...fromBlender(x, y, z));

// ---------- камера: орто, наклон 45°, азимут 45°, кадр 8 м (щипком до 20, в стройке до 36) ----------
const iso = new IsoCamera(scene, canvas, { target: v3(0, 0.4, 0) });
const camera = iso.cam;
// пол 100 × 100 м под все участки (content/core/plots.json); герой ходит по открытым участкам,
// центр кадра не уходит дальше 2 м за них (ТЗ 3.6) — границы ставит plotScene после загрузки
const GROUND = 100;
const CAM_SLACK = 2;
const camBounds = (r: Rect) => ({ x0: r.x0 - CAM_SLACK, z0: r.z0 - CAM_SLACK, x1: r.x1 + CAM_SLACK, z1: r.z1 + CAM_SLACK });
// ---------- сетка объектов: клетка 1,5 м; видна только в режиме стройки и при переносе ----------
const grid = new GridView(scene, () => camera.target, () => iso.width);
const placer = new Placer(scene, iso, grid, canvas);
let building = false;
function setBuild(on: boolean) {
  building = on;
  placer.setBuild(on);
  iso.setBuildMode(on);
  if (on) craft?.close();
  if (on) yard?.cancel();
  if (stations) stations.building = on;
  buildBar?.show(on);
}

// ---------- свет: солнце спереди-слева и небо ----------
const sunDir = v3(0.55, 0.38, -0.75).normalize();
const sun = new DirectionalLight('sun', sunDir.clone(), scene);
sun.position = sunDir.scale(-25);
const sky = new HemisphericLight('sky', new Vector3(0, 1, 0), scene);
sky.specular = Color3.Black();
sun.specular = Color3.Black();

const shadows = new ShadowGenerator(2048, sun);
shadows.usePercentageCloserFiltering = true;
shadows.filteringQuality = ShadowGenerator.QUALITY_MEDIUM;
// без смещения по нормали: у гофры и других граней с раздельными нормалями оно раздвигает полоски,
// и в тени появляются щели света (полосы под навесом верстака)
shadows.bias = 0.003;
shadows.normalBias = 0;
sun.shadowMinZ = 1;
sun.shadowMaxZ = 60;
// карта теней — квадрат 24 м вокруг сцены, а не вся тестовая земля: иначе тонкие листы (навес) дают полосы.
// В игре этот квадрат будет ездить за камерой.
sun.shadowFrustumSize = 24;
// Карта теней тоже ничего не отсекает: рисуем только вещи, чья тень может лечь в кадр.
// Тень вещи — от её основания до вершины, сдвинутой по солнцу до земли (вечером солнце ниже — тень длиннее)
const casters: AbstractMesh[] = [];
/** полукадр по земле с запасом: по вертикали земля вытянута наклоном камеры (1 / cos β) */
function shadowReach() {
  const hw = (camera.orthoRight! - camera.orthoLeft!) / 2, hh = (camera.orthoTop! - camera.orthoBottom!) / 2;
  return Math.max(hw, hh / Math.max(0.3, Math.cos(camera.beta))) + 1;
}
const shadowList = (_layer: number, list: ArrayLike<unknown> | null, n: number) => {
  casters.length = 0;
  if (!list) return null;
  const c = camera.target;
  const r = shadowReach();
  const k = Math.hypot(sunDir.x, sunDir.z) > 0 ? 1 / Math.max(0.15, sunDir.y) : 0;
  const dx = sunDir.x * k, dz = sunDir.z * k; // куда уходит тень с высоты 1 м (sunDir смотрит от солнца)
  for (let i = 0; i < n; i++) {
    const m = list[i] as AbstractMesh;
    if (m.alwaysSelectAsActiveMesh) { casters.push(m); continue; }
    const b = m.getBoundingInfo().boundingBox;
    const top = Math.max(0, b.maximumWorld.y);
    const x0 = Math.min(b.minimumWorld.x, b.minimumWorld.x + dx * top), x1 = Math.max(b.maximumWorld.x, b.maximumWorld.x + dx * top);
    const z0 = Math.min(b.minimumWorld.z, b.minimumWorld.z + dz * top), z1 = Math.max(b.maximumWorld.z, b.maximumWorld.z + dz * top);
    if (x1 > c.x - r && x0 < c.x + r && z1 > c.z - r && z0 < c.z + r) casters.push(m);
  }
  return casters;
};
// Смена размера карты пересоздаёт её внутри Babylon вместе с настройками: отбор вешаем заново
function shadowSize(size: number) {
  if (shadows.mapSize !== size) shadows.mapSize = size;
  shadows.getShadowMap()!.getCustomRenderList = shadowList;
}
shadowSize(2048);

// фонарь героя (ночью): справа на груди, гнездо chest_r
// широкий конус с крутым спадом: края круга мягкие, как в тесте (w2 = 0.45), а не обрезанные
const HERO = [1.15, 0.3] as const;
// торговый терминал: восток, север, м (в прототипе двора — у края, по ТЗ — сразу за воротами справа)
const TERMINAL_AT = [-7.5, 8.25] as const;
// Фонарь едет с героем: направление — в осях героя (вперёд и вниз), место каждый кадр берётся из гнезда chest_r
const heroRoot = new TransformNode('hero', scene);
const lamp = new SpotLight('lamp', new Vector3(0.17, 1.3, 0.11), new Vector3(0, -0.62, 1).normalize(), (120 * Math.PI) / 180, 5, scene);
lamp.parent = heroRoot;
lamp.diffuse = new Color3(1, 0.78, 0.55);
lamp.range = 9;
lamp.specular = Color3.Black();
// ночью героя видно и без фонаря: мягкий свет только на нём и его вещах. Землю он не трогает —
// иначе пятно сливается с лучом и кажется, что фонарь светит за спину
const halo = new HemisphericLight('heroHalo', new Vector3(0, 1, 0), scene);
halo.diffuse = new Color3(1, 0.86, 0.7);
halo.groundColor = new Color3(0.8, 0.68, 0.56);
halo.specular = Color3.Black();
const heroLit = new Set<AbstractMesh>();

const glow = new GlowLayer('glow', scene, { mainTextureRatio: 0.5, blurKernelSize: 48 });
// светится только то, чему игра задала свечение (material.metadata.glow): лицо-экран, полоса, кольцо.
// У лица цвет в самой текстуре (glow = белый), у полосы — в glow.
glow.customEmissiveColorSelector = (_mesh, _sub, material, result) => {
  const g = (material?.metadata as { glow?: Color3 } | null)?.glow;
  if (g) result.set(g.r, g.g, g.b, 1);
  else result.set(0, 0, 0, 1);
};
// Остальные вещи слой рисовал бы чёрными, чтобы они загораживали свечение: это второй проход всей сцены
// (~50–110 вызовов) ради редкого случая, когда экран косилки за деревом. Рисуем только светящееся.
{
  const thin = (glow as unknown as { _thinEffectLayer: { hasMesh(m: AbstractMesh): boolean } })._thinEffectLayer;
  const has = thin.hasMesh.bind(thin);
  thin.hasMesh = (m) => !!(m.material?.metadata as { glow?: Color3 } | null)?.glow && has(m);
}

function applyLook() {
  sun.intensity = look.sun;
  sun.diffuse = look.sunColor;
  sky.intensity = look.sky;
  sky.diffuse = look.skyColor;
  sky.groundColor = look.skyColor.scale(0.35);
  // фонарь всегда включён (днём сила 0): иначе при смене дня и ночи меняется число источников,
  // все шейдеры перестраиваются и картинка на кадр «моргает»
  lamp.intensity = look.lamp;
  halo.intensity = look.halo;
  // стекло фонаря горит, только когда фонарь светит
  if (lanternGlass) {
    if (lanternGlass.emissiveTexture) lanternGlass.emissiveTexture.level = look.lamp > 0 ? 1 : 0;
    (lanternGlass.metadata.glow as Color3).copyFrom(look.lamp > 0 ? lamp.diffuse : Color3.Black());
  }
  glow.intensity = look.glow;
  scene.clearColor = Color4.FromColor3(look.clear, 1);
}

// ---------- контур ----------
const outline = new Outline(scene, camera);

// ---------- модели ----------
let mower: Mower | null = null;
let bench: Workbench | null = null;

function toonify(meshes: AbstractMesh[]) {
  const done = new Map<Material, Material>();
  for (const m of meshes) {
    const src = m.material;
    if (!src) continue;
    let t = done.get(src);
    if (!t) {
      t = toonFromGltf(src, scene);
      done.set(src, t);
    }
    m.material = t;
  }
  for (const src of done.keys()) src.dispose(false, false);
}

// ---------- тело героя ----------
const heroHooks: SceneHooks = {
  toonify,
  add(meshes) {
    for (const m of meshes) {
      m.receiveShadows = true;
      shadows.addShadowCaster(m, false);
    }
    outline.add(meshes, 2);
    for (const m of meshes) heroLit.add(m);
    halo.includedOnlyMeshes = [...heroLit];
  },
  remove(meshes) {
    for (const m of meshes) heroLit.delete(m);
    halo.includedOnlyMeshes = [...heroLit];
    for (const m of meshes) shadows.removeShadowCaster(m, false);
    outline.remove(meshes);
  },
};
// выбор героя: пока адресом (/?hero=male) и клавишей H; экран выбора сделаем с интерфейсом
const asked = new URLSearchParams(location.search).get('hero') ?? localStorage.getItem('hero');
let heroId: HeroId = HERO_IDS.find((h) => h === asked) ?? 'female';
let heroModel: HeroModel | null = null;
let heroBusy = false;
let inHand: { url: string; name: string } | null = null; // при смене героя предмет остаётся
async function setHero(id: HeroId) {
  if (heroBusy) return;
  heroBusy = true;
  try {
    const next = await HeroModel.load(scene, id, heroRoot, heroHooks);
    const place = heroModel?.place;
    heroModel?.dispose();
    heroModel = next;
    next.onStep = () => void play(sortie?.active ? 'step_dirt' : 'step_grass', sortie?.crouched ? -6 : 0);
    if (inHand) void holdItem(inHand.url, inHand.name, place);
    void wearLantern();
    heroId = id;
    localStorage.setItem('hero', id);
  } finally {
    heroBusy = false;
  }
}
// фонарь на груди; пока снаряжения нет, он есть всегда. Грузится после героя и не держит запуск
let lanternBox: ReturnType<typeof loadItems> | null = null;
let lanternGlass: StandardMaterial | null = null;
async function wearLantern() {
  lanternBox ??= loadItems(itemsP1bUrl, scene, heroHooks);
  const box = await lanternBox;
  if (!lanternGlass) {
    const glass = box.meshes.find((m) => m.material?.name.includes('LanternGlow'));
    lanternGlass = (glass?.material as StandardMaterial) ?? null;
    if (lanternGlass) lanternGlass.metadata = { ...lanternGlass.metadata, glow: Color3.Black() };
    applyLook();
  }
  heroModel?.wearLantern(box);
}
// предмет в руках или в гнезде покоя — для проверки хвата, инвентаря ещё нет
const boxes = new Map<string, ReturnType<typeof loadItems>>();
async function holdItem(url: string, name: string | null, place: 'hand' | 'stow' = 'hand') {
  inHand = name ? { url, name } : null;
  if (!name) return heroModel?.equip(null);
  if (!boxes.has(url)) boxes.set(url, loadItems(url, scene, heroHooks));
  const box = await boxes.get(url)!;
  heroModel?.equip({ box, name }, place);
}
const TEST_ITEMS: [string, string | null, 'hand' | 'stow'][] = [
  ['', null, 'hand'],
  [toolsUrl, 'tool_axe_1', 'stow'], [toolsUrl, 'tool_axe_1', 'hand'], [toolsUrl, 'tool_pick_1', 'hand'],
  [toolsHeroUrl, 'tool_shovel_wood', 'hand'], [itemsP0Url, 'gun_zip_revolver', 'hand'], [itemsP0Url, 'gun_zip_revolver', 'stow'],
];
let testItem = 0;
const lampAt = new Vector3();
// кольцо направления: в убежище кольца нет, стрелка видна, пока герой идёт (ТЗ боя 5.1)
const aimRing = new AimRing(scene);
// во дворе герой цел и сыт: урон и сытость тикают только в вылазке (sortie.health)
const health = makeHealth();
const healthFx = new HealthFx(canvas);
scene.onBeforeRenderObservable.add(() => {
  healthFx.update(sortie?.health ?? health);
});
scene.onBeforeRenderObservable.add(() => {
  aimRing.set({ arrow: hero?.isMoving ?? false });
  aimRing.update(heroRoot.position, heroRoot.rotation.y, Math.min(engine.getDeltaTime() / 1000, 0.1));
  if (!heroModel) return;
  heroModel.update(Math.min(engine.getDeltaTime() / 1000, 0.1), hero?.isMoving ?? false, hero?.speedNow ?? 0, hero?.turnRate ?? 0);
  // фонарь: место гнезда в осях героя (без поворота груди, чтобы луч не болтало на бегу)
  Vector3.TransformCoordinatesToRef(heroModel.lightNode.getAbsolutePosition(), heroRoot.getWorldMatrix().clone().invert(), lampAt);
  lamp.position.copyFrom(lampAt);
});

async function load() {
  // мир: официальный или локальный с модами (?mods=…); моды встают в таблицы до того, как сцены их прочтут
  const world = await openWorld(location.search);
  // пол: трава, проплешины, тропа от дороги к верстаку, гравий у дороги (к сетке не привязан).
  // Координаты сцены: восток = −x, юг = +z (камера на юго-востоке)
  const ground = createGround(scene, {
    size: GROUND,
    paths: [
      { pts: [[-30, 8.5], [-8, 8.2], [0, 7.6], [10, 8.4], [30, 8]], width: 2.6, gravel: 0.9 }, // дорога за двором
      { pts: [[0.6, 8], [0.4, 4.5], [-0.6, 1.2], [-2.4, -0.6], [-3, -1.2]], width: 1.5 }, // тропа к верстаку
      { pts: [[-0.6, 1.2], [1.6, -0.6], [3.2, -1.2]], width: 1.0 }, // тропка к остову
    ],
    patches: [{ x: -3.2, z: -0.9, r: 1.5 }, { x: 3.8, z: -3, r: 1.7 }, { x: 6, z: 3, r: 1.2 }],
  });
  outline.add([ground], 0);

  const [mowerAsset, faces] = await Promise.all([
    ImportMeshAsync(mowerUrl, scene, { pluginExtension: '.glb' }),
    loadMowerFaces(),
  ]);
  toonify(mowerAsset.meshes);
  mower = new Mower(scene, mowerAsset.meshes, mowerAsset.transformNodes, faces);
  mower.holder.position = v3(-0.45, -0.75, 0);
  mower.holder.rotation.y = (-28 * Math.PI) / 180;
  mower.setNight(night);
  for (const m of mowerAsset.meshes) {
    m.receiveShadows = true;
    shadows.addShadowCaster(m, false);
  }
  // мелочи (узел Details) — общий внешний контур без внутренних линий
  const isDetail = (m: AbstractMesh) => m.name === 'Details' || m.parent?.name === 'Details';
  // Loose — то, что лежит вокруг вещи на земле (трава у остова): в контур не входит (каталог 1.6)
  const isLoose = (m: AbstractMesh) => m.name === 'Loose' || m.parent?.name === 'Loose';
  outline.add(mowerAsset.meshes.filter((m) => !isDetail(m)), 1);
  outline.add(mowerAsset.meshes.filter(isDetail), 1, true);
  // косилка стоит во дворе: её клетки заняты, постройку на неё не поставить
  {
    const c = mower.holder.position, r = 0.55;
    const i0 = Math.floor((c.x - r) / CELL), i1 = Math.floor((c.x + r) / CELL);
    const j0 = Math.floor((c.z - r) / CELL), j1 = Math.floor((c.z + r) / CELL);
    const cells = [];
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) cells.push({ i, j });
    placer.occ.occupy('mower', cells);
  }

  // узел hero стоит на земле и поворачивается по ходу; тело — выбранный герой (рост 1,75 м, Стиль 2.3)
  heroRoot.position = v3(HERO[0], HERO[1], 0);
  {
    const toMower = v3(-0.45, -0.75, 0).subtract(heroRoot.position);
    heroRoot.rotation.y = Math.atan2(toMower.x, toMower.z); // в начале смотрит на косилку, как в тесте стиля
  }
  await setHero(heroId);
  // камера держит героя; перетащил — камера свободна; герой пошёл, пробел или двойной тап — назад к герою
  iso.setFollow(() => heroRoot.position);

  // убежище: верстак (сломан → ур. 1), ящик прежнего хозяина, остов косилки
  const glb = (url: string) => ImportMeshAsync(url, scene, { pluginExtension: '.glb' });
  const [b0, b1, box, wreck, term] = await Promise.all([
    glb(bench0Url), glb(bench1Url), glb(toolboxUrl), glb(mowerWreckUrl), glb(terminalUrl),
  ]);
  for (const a of [b0, b1, box, wreck, term]) {
    toonify(a.meshes);
    for (const m of a.meshes) {
      m.receiveShadows = true;
      shadows.addShadowCaster(m, false);
    }
  }
  // навес из профлиста — тонкий лист: материал workbench_N_roof приходит двусторонним (doubleSided в .glb)
  bench = new Workbench(scene, b0, b1, box);
  // по сетке (design/Камера и сетка.md, 3.3): верстак 2 × 2 клетки (3 × 3 м), ящик 1 × 1 — отдельный объект,
  // справа от верстака у правого переднего угла, как в договоре сборщика (2,3; −0,6), но по клеткам и без перекоса
  bench.boxHolder.parent = null;
  placer.add({ id: 'workbench', node: bench.holder, w: 2, d: 2, rot: 0, movable: true, at: v3(3.0, 2.8, 0) });
  placer.add({ id: 'toolbox', node: bench.boxHolder, w: 1, d: 1, rot: 0, movable: true, at: v3(3.0 + 2.3, 2.8 - 0.6, 0) });
  const benchMeshes = [...b0.meshes, ...b1.meshes];
  outline.add(benchMeshes.filter((m) => !isDetail(m)), 3);
  outline.add(benchMeshes.filter(isDetail), 3, true);
  outline.add(box.meshes.filter((m) => !isDetail(m)), 4);
  outline.add(box.meshes.filter(isDetail), 4, true);

  const wreckHolder = new TransformNode('mowerWreckHolder', scene);
  wreck.meshes[0].parent = wreckHolder;
  // точка добычи: стоит на месте и занимает 1 × 2 клетки, модель внутри клеток — под своим углом
  placer.add({ id: 'mowerWreck', node: wreckHolder, w: 1, d: 2, rot: 0, movable: false, yaw: (35 * Math.PI) / 180, at: v3(-3.4, 2.4, 0) });
  outline.add(wreck.meshes.filter((m) => !isDetail(m) && !isLoose(m)), 5);
  outline.add(wreck.meshes.filter(isDetail), 5, true);
  outline.add(wreck.meshes.filter(isLoose), 0);

  // торговый терминал (ТЗ 4.2): стоит и работает с начала, 2 × 1 клетки, экраном на юг; не переносится
  const termHolder = new TransformNode('terminalHolder', scene);
  term.meshes[0].parent = termHolder;
  placer.add({ id: 'terminal', node: termHolder, w: 2, d: 1, rot: 0, movable: false, at: v3(TERMINAL_AT[0], TERMINAL_AT[1], 0) });
  outline.add(term.meshes.filter((m) => m.getTotalVertices() > 0), 7);

  scene.onBeforeRenderObservable.add(() => {
    if (!bench) return;
    const dt = Math.min(engine.getDeltaTime() / 1000, 0.1);
    bench.update(dt);
    // облако починки в группе 1 закрывает всё, что за ним; героя на это время — поверх облака (группа 2)
    heroModel?.setGroup(bench.dusty ? 2 : 0);
  });

  // косилка следит за головой героя, где бы он ни был
  const headAt = new Vector3();
  mower.target = headAt;
  scene.onBeforeRenderObservable.add(() => {
    if (heroModel) headAt.copyFrom(heroModel.socket('head_top').getAbsolutePosition());
    headAt.y -= 0.15;
    mower?.update(Math.min(engine.getDeltaTime() / 1000, 0.1));
  });

  // ---------- ходьба героя ----------
  // занятые клетки — по площадке объекта, ужатой на 0,15 м: модель вписана в клетки с отступом (Камера и сетка 4)
  const INSET = 0.15;
  hero = new Hero(scene, heroRoot, walkWorld = {
    bounds: PlotScene.worldBounds(),
    rects: () => sortie?.active ? [] : visit?.where ? visit.walls() : [...(plots?.closedRects() ?? []), ...placer.items.flatMap((p) => {
      if (p.solid) return p.solid;
      const r = placer.rectOf(p);
      const cell = { x0: r.x0 + INSET, z0: r.z0 + INSET, x1: r.x1 - INSET, z1: r.z1 - INSET };
      return bodyRect(p, cell) ?? cell;
    })],
    circles: () => sortie?.active ? sortie.circles() : [...(plots?.waterCircles() ?? []), ...(mower ? [{ x: mower.holder.position.x, z: mower.holder.position.z, r: 0.55 }] : [])],
  }, () => iso.screenAxes());
  // герой пошёл — камера плавно возвращается к нему
  hero.onStartMove = () => iso.resume();

  // ---------- добыча и сохранение ----------
  // сервер главный: сначала подложить его запись (если он доступен), потом читать.
  // Дальше каждое изменение — действие (save.act): оно применяется здесь и уходит на сервер, сервер считает сам
  // локальный мир с модами живёт без сервера и в своём сохранении: официальное убежище он не трогает
  if (!world.local) await boot(world.prefix + SAVE_KEY);
  const save = openSave(() => world.store(localStorage), serverNow(), {
    now: serverNow, send: world.local ? () => {} : send, dev: import.meta.env.DEV,
    done: (a, r) => { for (const id of actSounds(a, r, ITEM_SOUND)) void play(id); },
  });
  if (!world.local) attach((at) => stateHash(save.shelter, at));
  showWorldBadge(hud.root, world);
  // состояние разошлось с сервером (его запись уже в хранилище): перезапуск с ней
  net.onResync = () => {
    save.lock();
    location.reload();
  };
  opened = save;
  trade = createTradeWindow(hud.root, save, {
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
      tut?.sync();
    },
    say: (t) => gain.say(t, 'coin'),
  });
  if (import.meta.env.DEV) Object.assign(window, { health, aimRing, save, gatherScene: () => gather, walker: () => hero, plotScene: () => plots, plotTagUi: () => plotTag, stationsUi: () => stations, visitScene: () => visit, sortie: () => sortie });
  hud.set({ credits: save.shelter.credits });
  const gain = createGainHud(hud.root);
  toast = (t) => gain.say(t);
  gather = await GatherScene.create({
    scene, placer, outline, shadows, toonify, hero, save,
    model: () => heroModel,
    hold: holdItem,
    hud: gain,
    devTools: devToolsFrom(location.search),
    kick: (k) => !prefs.calm && iso.kick(k),
    // счётчик обучения ведёт само действие (sim/actions.ts)
    onGather: () => tut?.sync(),
    holding: () => action.held,
  });

  // ---------- участки: закрытые за лентой, карточка с условием открытия ----------
  plots = new PlotScene({ scene, placer, outline, shadows, save, hero, card: (id) => plotTag?.open(id), say: (t) => gain.say(t) });
  plotTag = createPlotTag({
    layer: hud.root, canvas, save,
    project: (p) => stations?.project(p) ?? null,
    signTop: (id) => plots?.signTop(id) ?? null,
    gateTop: (g) => gather?.top(g) ?? null,
    near: () => (hero && plots?.signNear(hero.position, 12)) ?? null,
    tapSign: (id) => plots?.tap('plot:' + id),
    goGate: (g) => {
      iso.resume();
      gather?.tap(g);
    },
    build: () => !building && setBuild(true),
    trade: () => trade?.open(),
    fetch: (res) => {
      if (!stations?.fetch(res)) gain.say('Во дворе этого нет');
    },
    opened: (id) => {
      plots?.opened(id);
      if (plots) iso.bounds = camBounds(plots.openBounds());
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
    },
  });
  scene.onBeforeRenderObservable.add(() => plotTag?.update());
  iso.bounds = camBounds(plots.openBounds());

  // ---------- постройки, окно производства, стройка ----------
  const st = Stations.create({
    scene, placer, outline, shadows, toonify, hero, save, gain, gather, canvas, bench,
    model: () => heroModel,
    camera: iso,
    layer: hud.root,
    // сарай-склад, гардероб и ящик открывают свои окна, остальные постройки — окно постройки
    open: (id) => {
      if (id === 'assembly_rig' && save.shelter.base.buildings.assembly_rig) workersWin?.openRig();
      else if (id === 'storage' && save.shelter.base.buildings.storage) storeWin?.open();
      else if (id === 'wardrobe' && save.shelter.base.buildings.wardrobe) { void play('wardrobe_door'); wardWin?.open(); }
      else if (id === 'stash_box' && save.shelter.base.buildings.stash_box) {
        void play('stash_lid');
        openStash({ layer: hud.root, save, icon: (i) => iconUrl(i), changed: () => { hud.set({ credits: save.shelter.credits }); buildBar?.refresh(); tut?.sync(); }, say: (t) => gain.say(t), upgrade: () => craft?.open('stash_box') });
      }
      else craft?.open(id);
    },
  });
  stations = st;
  // «Нужен кузнец/медик»: станок на этой роли, а пока станка нет — его карточка в «Стройке»
  const rigCard = () => {
    setBuild(true);
    const card = document.querySelector<HTMLElement>('.bb-card[data-id="assembly_rig"]');
    card?.scrollIntoView({ inline: 'center', block: 'nearest' });
    card?.focus({ preventScroll: true });
  };
  craft = createCraftWindow(hud.root, st, {
    save,
    master: (building) => {
      const role = (Object.keys(WORKERS) as WorkerRole[]).find((r) => WORKERS[r].workshop === building);
      const master = save.shelter.staff?.find((w) => w.role === role && w.at !== 'reserve');
      if (master) workersWin?.openCard(master.id); // мастер на месте, но без заряда
      else if (save.shelter.base.buildings.assembly_rig) workersWin?.openRig(role);
      else rigCard();
    },
  });
  // «Где взять?» склада и гардероба ведёт к точке, станку или торговцу
  const where: NonNullable<Parameters<typeof createStorageWindow>[0]['where']> = (id, links) => {
    const node = links.from.find((x) => x.kind === 'node');
    const rec = links.from.find((x) => x.kind === 'recipe' && save.shelter.base.buildings[x.building]);
    if (node && st.fetch(id as ResourceId)) return;
    if (rec && rec.kind === 'recipe') return craft?.open(rec.building);
    if (links.from.some((x) => x.kind === 'trade')) return trade?.open();
    gain.say(links.from[0] ? `Нужно: ${links.from[0].name.toLowerCase()}` : 'Во дворе этого нет');
  };
  // ---------- работники: станок сборки, список, посты во дворе ----------
  const workersChanged = () => {
    hud.set({ credits: save.shelter.credits });
    buildBar?.refresh();
    tut?.sync();
  };
  workersWin = createWorkersWindow({
    save,
    where,
    changed: workersChanged,
    say: (t) => gain.say(t),
    upgrade: () => craft?.open('assembly_rig'),
    show: (id) => yard?.show(id),
    place: (id) => yard?.place(id),
    visit: () => void sortie?.enter(true),
  });
  yard = createWorkerYard({
    scene, canvas, placer, iso, outline, shadows, toonify, save,
    project: (p) => st.project(p),
    freeSpot: (w, d) => st.freeSpot(w, d),
    heroAt: () => heroRoot.position,
    card: (id) => {
      workersWin?.openCard(id);
      yard?.show(id, document.querySelector('.wk-card')?.getBoundingClientRect().width);
    },
    say: (t) => gain.say(t),
    changed: workersChanged,
    away: () => building || !!visit?.where,
    hud: (workers) => hud.set({ workers }),
  });
  // ---------- задания: поручения и неделя ----------
  const showItem = (...ids: string[]) => {
    const item = placer.items.find((p) => ids.some((id) => p.id === id || p.id.startsWith(`${id}.`)));
    if (!item) return null;
    return () => {
      const r = placer.rectOf(item);
      iso.panTo(new Vector3((r.x0 + r.x1) / 2, 0, (r.z0 + r.z1) / 2));
    };
  };
  const inYard = (id: string) => showItem(`st.${id}`, id);
  const fetchNode = (res: ResourceId) => (gather?.nearest(res) ? () => void st.fetch(res) : null);
  // где на карте делают дело поручения или недели; null — идти некуда
  const places: Record<string, () => (() => void) | null> = {
    sortie: () => () => mapWin?.open(),
    scrap: () => () => mapWin?.open(),
    mower: () => () => mapWin?.open(),
    chop: () => fetchNode('res_logs'),
    stone: () => fetchNode('res_stone'),
    harvest: () => showItem('bed'),
    cook: () => inYard('kitchen'),
    smelt: () => inYard('smelter'),
    bench: () => inYard('workbench'),
    craft: () => inYard('workbench'),
    battery: () => inYard('assembly_rig'),
    workers: () => (save.shelter.base.buildings.assembly_rig ? () => workersWin?.openList() : null),
  };
  tasksWin = createTasksWindow({
    save,
    icon: (id) => iconUrl(id),
    place: (deed) => places[deed]?.() ?? null,
    gift: (back) => giftWin?.open(back),
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
      tut?.sync();
    },
    say: (t) => gain.say(t, 'coin'),
    hud: (tasks) => hud.set({ tasks }),
  });
  giftWin = createGiftWindow({
    layer: hud.root, save,
    icon: (id) => iconUrl(id),
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
      tut?.sync();
    },
    say: (t) => gain.say(t, 'coin'),
  });
  wardWin = createWardrobeWindow({
    layer: hud.root, save,
    icon: (id) => iconUrl(id),
    hero: () => heroId,
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
      tut?.sync();
    },
    say: (t) => gain.say(t, 'coin'),
    where,
    upgrade: () => craft?.open('wardrobe'),
  });
  if (import.meta.env.DEV) Object.assign(window, { wardrobe: () => wardWin });
  // склад — своё окно (ТЗ «Склад и настройки», макет A2)
  storeWin = createStorageWindow({
    layer: hud.root, save,
    icon: (id) => iconUrl(id),
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      buildBar?.refresh();
      tut?.sync();
    },
    say: (t) => gain.say(t, 'coin'),
    where,
  });
  buildBar = createBuildBar(hud.root, st, {
    done: () => setBuild(false), rotate: () => placer.rotate(), beds: () => beds, credits: () => save.shelter.credits,
  });
  st.onFeed = (feed) => hud.set({ feed });
  st.onChange = () => {
    craft?.refresh();
    buildBar?.refresh();
    tut?.sync();
  };

  // ---------- грядки и обучение ----------
  const seedPicker = createSeedPicker({ save, icon: itemArt, layer: hud.root, plant: (id, crop) => beds?.plantAt(id, crop), where: () => trade?.open() });
  // огородник собирает и сеет по времени, а не по действиям игрока
  setInterval(() => {
    if (!visit?.where && gardenerDue(save.shelter, serverNow())) save.act({ t: 'sync' });
  }, 5000);
  // сытость дома убывает, только пока игрок у себя и смотрит на игру
  const HOME_TICK = 20;
  setInterval(() => {
    if (!visit?.where && !sortie?.active && !document.hidden) save.act({ t: 'home_tick', sec: HOME_TICK });
  }, HOME_TICK * 1000);
  beds = await BedScene.create({
    pickSeed: (id) => seedPicker.open(id),
    scene, placer, outline, shadows, toonify, hero, save, gain, stations: st,
    model: () => heroModel,
    onChange: () => {
      buildBar?.refresh();
      tut?.sync();
      hud.set({ credits: save.shelter.credits });
    },
  });
  const rail = (name: string) => hud.root.querySelector<HTMLElement>(`.j-tab[aria-label="${name}"]`);
  tut = await TutorialScene.create({
    scene, placer, outline, shadows, toonify, hero, save, gain, stations: st, gather, bench, layer: hud.root,
    model: () => heroModel,
    beds: () => beds,
    setGoal: (goal) => hud.set({ goal }),
    setCredits: (credits) => {
      if (hud.state.credits !== credits) hud.set({ credits });
    },
    highlightTab: (name) => {
      for (const t of hud.root.querySelectorAll('.j-tab')) t.classList.toggle('tt-hl', t.getAttribute('aria-label') === name);
    },
    showFriends: (on) => {
      const b = rail('Друзья');
      if (b) b.style.display = on ? '' : 'none';
    },
  });

  // ---------- в гостях: двор соседа, клады (ТЗ шага 11) ----------
  const t = tut;
  visit = new VisitScene({
    scene, shadows, outline, toonify, hero, save, gain, layer: hud.root,
    model: () => heroModel,
    project: (p) => st.project(p),
    scale: () => st.scale,
    area: (r) => {
      if (walkWorld) walkWorld.bounds = r ?? PlotScene.worldBounds();
      iso.bounds = camBounds(r ?? plots!.openBounds());
    },
    homeAt: () => t.gateFront(),
    jump: (p) => iso.jumpTo(p),
    changed: () => {
      hud.set({ credits: save.shelter.credits });
      t.sync();
      if (!visit?.where) t.finale();
    },
    say: (who, text, button, ok) => t.line(who, text, button, ok),
  });
  sortie = makeSortie(t, (text, icon) => gain.say(text, icon ?? 'wpn_pipe'));
}
// ---------- вылазка «Полигон»: бой ----------
const { sortie: SORTIE_WIDTH, default: DEFAULT_WIDTH } = ISO.frame_width_m;
function makeSortie(t: NonNullable<typeof tut>, gainSay: (text: string, icon?: string) => void) {
  const hidden = new Map<HTMLElement, string>();
  // окна вылазки: карта → сборы → бой → обыск → «Итоги» или «Герой пал» (src/ui, Интерфейс)
  const deps = { save: opened!, icon: (id: string) => iconUrl(id) };
  const changed = () => {
    hud.set({ credits: opened!.shelter.credits });
    buildBar?.refresh();
    tut?.sync();
  };
  const prep = createPrepWindow({ ...deps, changed, say: (text) => gainSay(text), start: () => void sortie?.enter(), back: () => mapWin?.open() });
  // игру закрыли посреди мирной поездки — поездка кончена, герой дома
  if (opened!.shelter.sortie?.peace) opened!.act({ t: 'fight_end', wear: { weapon1: 0, weapon2: 0, armor: 0 }, used: {}, dead: false });
  mapWin = createMapWindow({
    ...deps, changed, go: () => prep.open(), visit: () => void sortie?.enter(true),
    post: () => {
      // один в резерве — сразу расстановка, несколько — выбрать в списке
      const spare = opened!.shelter.staff.filter((w) => w.at === 'reserve' && !WORKERS[w.role].workshop);
      if (spare.length === 1) yard?.place(spare[0].id);
      else workersWin?.openList();
    },
  });
  const lootWin = createLootWindow({ ...deps, foeNear: () => sortie?.foeNear() ?? false, attack: () => sortie?.attack(), hits: () => sortie?.hits ?? 0 });
  const results = createSortieResults({ ...deps, again: () => prep.open(), visit: () => void sortie?.enter(true) });
  return new SortieScene({
    scene, canvas, hero: hero!, root: heroRoot, model: () => heroModel, save: opened!, toonify,
    outline: (m, g, noInner) => outline.add(m, g, noInner),
    shadow: (m) => shadows.addShadowCaster(m, false),
    area: (r) => {
      if (walkWorld) walkWorld.bounds = r ?? PlotScene.worldBounds();
      iso.bounds = camBounds(r ?? plots!.openBounds());
    },
    jump: (p) => iso.jumpTo(p),
    zoom: (on) => iso.zoomTo(on ? SORTIE_WIDTH : DEFAULT_WIDTH, true),
    homeAt: () => t.gateFront(),
    // лента сообщений живёт в том же слое и в бою остаётся
    yardHud: (on) => {
      if (on) {
        for (const [el, was] of hidden) el.style.display = was;
        hidden.clear();
        return;
      }
      for (const el of hud.root.children as HTMLCollectionOf<HTMLElement>) {
        if (el.classList.contains('jh-gain')) continue;
        hidden.set(el, el.style.display);
        el.style.display = 'none';
      }
    },
    say: gainSay,
    onLoot: (spot) => lootWin.open(spot),
    onBag: () => lootWin.openBag(),
    paused: () => lootWin.isBag,
    onResult: (r) => {
      lootWin.close();
      changed();
      results.show(r);
    },
    hud: makeSortieHud,
  });
}
let walkWorld: import('./hero').WalkWorld | null = null;
let sortie: SortieScene | null = null;
let visit: VisitScene | null = null;
let beds: BedScene | null = null;
let tut: TutorialScene | null = null;
let gather: GatherScene | null = null;
let trade: TradeWindow | null = null;
let plotTag: PlotTag | null = null;
let plots: PlotScene | null = null;
let opened: Opened | null = null;
let stations: Stations | null = null;
let craft: CraftWindow | null = null;
let storeWin: StorageWindow | null = null;
let wardWin: WardrobeWindow | null = null;
let giftWin: GiftWindow | null = null;
let mapWin: MapWindow | null = null;
let workersWin: WorkersWindow | null = null;
let tasksWin: TasksWindow | null = null;
let yard: WorkerYard | null = null;
/** лента сообщений для кода вне загрузки сохранения */
let toast: (text: string) => void = () => {};
let buildBar: BuildBar | null = null;

// ---------- тап и клик по сцене ----------
// По земле — идти туда. По постройке или точке добычи — подойти и встать лицом (хук interact для будущих действий).
// В стройке тап по земле никуда героя не ведёт: перетаскивание двигает камеру, касание объекта берёт его.
let hero: Hero | null = null;
function interact(id: string) {
  // TODO: окно постройки, добыча — по ТЗ убежища 4.1 и Интерфейсу 9.3; пока герой только показывает действие
  console.log('[hero] подошёл к', id);
  const act: Record<string, string> = { workbench: 'work_loop', toolbox: 'open', mowerWreck: 'gather' };
  const item = placer.items.find((p) => p.id === id);
  if (act[id]) heroModel?.play(act[id], { repeat: 2, touch: item && hero ? touchPoint(item.node, hero.position) : null });
}
iso.onTap = (x, y, e) => {
  if (!hero || building || placer.carrying) return;
  if (yard?.placing) return yard.tapGround(x, y);
  // в гостях — только ходьба: клады ловят свои жетоны
  if (visit?.where) {
    const g = iso.groundAt(x, y);
    if (g) hero.walkTo(g);
    return;
  }
  craft?.close();
  if (yard?.tapMaster(x, y)) return;
  if (sortie?.active && sortie.tap(x, y, iso.groundAt(x, y))) return;
  const item = placer.itemAt(x, y) ?? (e && e.pointerType !== 'mouse' ? nearTap(x, y) : null);
  if (item) return useItem(item);
  gather?.cancel();
  const g = iso.groundAt(x, y);
  if (g) hero.walkTo(g);
};

/** Палец промахнулся: ближайшая вещь с контуром не дальше TAP_SLOP px от касания (по середине её высоты) */
const TAP_SLOP = 34;
function nearTap(x: number, y: number): Placeable | null {
  let best: Placeable | null = null;
  let bd = TAP_SLOP * TAP_SLOP;
  for (const it of placer.items) {
    if (it.id === 'mower' || !it.node.isEnabled() || !outline.idOf(it.node)) continue;
    const r = placer.rectOf(it);
    const c = new Vector3((r.x0 + r.x1) / 2, 0.5, (r.z0 + r.z1) / 2);
    const scr = stations?.project(c);
    if (!scr) continue;
    const d = (scr.x - x) ** 2 + (scr.y - y) ** 2;
    if (d < bd) [best, bd] = [it, d];
  }
  return best;
}

/** Взаимодействие с вещью — тап по ней или E рядом */
function useItem(item: Placeable) {
  if (!hero) return;
  if (tut?.tap(item.id) || plots?.tap(item.id) || gather?.tap(item.id) || beds?.tap(item.id) || stations?.tap(item.id) || yard?.tap(item.id)) return;
  gather?.cancel();
  const r = placer.rectOf(item);
  if (item.id === 'terminal') {
    hero.approach(bodyRect(item, r) ?? r, () => trade?.open());
    return;
  }
  hero.approach(bodyRect(item, r) ?? r, () => interact(item.id));
}

// ---------- цель кнопки действия и E (design/ТЗ — кнопка действия.md §3.1) ----------
const REACH = 3;
interface Usable extends PickCandidate { item: Placeable; kind: ActionKind }
let targetId: string | null = null;
/** вещь под курсором мыши */
let hoverItem: Placeable | null = null;

/** Что кнопка сделает с вещью и каким классом приоритета она идёт */
function whatFor(id: string): [ActionKind, number] {
  if (id === 'axe_rusty') return ['pick', RANK.loot];
  if (id === 'exit') return ['leave', RANK.urgent];
  const node = gather?.kindOf(id);
  if (node) return [node, node === 'open' ? RANK.station : RANK.gather];
  const bed = beds?.kindOf(id);
  if (bed) return [bed, RANK.bed];
  return [stations?.kindOf(id) ?? 'open', RANK.station];
}

/** Вещь как кандидат: с контуром, не косилка, не дальше max от её края */
function usable(it: Placeable, max: number, goal: Placeable | null): Usable | null {
  if (!hero || it.id === 'mower' || !it.node.isEnabled()) return null;
  const p = hero.position;
  const edgeTo = (b: Rect) => Math.hypot(Math.max(b.x0 - p.x, 0, p.x - b.x1), Math.max(b.z0 - p.z, 0, p.z - b.z1));
  const r = placer.rectOf(it);
  // тело не выходит за площадку клеток: дальние отсеиваются без обхода сеток
  if (edgeTo(r) > max || !outline.idOf(it.node)) return null;
  const b = bodyRect(it, r) ?? r;
  const edge = edgeTo(b);
  if (edge > max) return null;
  const [kind, rank] = whatFor(it.id);
  return { id: it.id, item: it, kind, rank: it === goal ? RANK.goal : rank, edge, x: (b.x0 + b.x1) / 2, z: (b.z0 + b.z1) / 2 };
}

function shelterTarget(): Usable | null {
  if (!hero) return null;
  const goal = tut?.targetItem() ?? null;
  // курсор на вещи важнее автовыбора
  if (hoverItem && placer.items.includes(hoverItem)) {
    const under = usable(hoverItem, Infinity, goal);
    if (under) return under;
  }
  const job = gather?.target ?? null;
  const busy = !!job && (hero.walking || gather!.working);
  const list = placer.items.flatMap((it) => usable(it, busy && it === job ? Infinity : REACH + KEEP_EXTRA_M, goal) ?? []);
  const yaw = heroRoot.rotation.y;
  const best = pickTarget(list, { hero: hero.position, face: { x: Math.sin(yaw), z: Math.cos(yaw) }, radius: REACH, held: busy ? job!.id : targetId, busy });
  targetId = best?.id ?? null;
  return best;
}

/** открыто окно, диалог, меню или карточка — кнопки действия нет и E молчит (тот же список — ui/actionButton.css) */
const covered = () => help.open || ['cw-open', 'mn-open', 'bb-open', 'pt-open', 'wy-on'].some((c) => document.body.classList.contains(c)) ||
  !!document.querySelector('.hp-back:not([hidden]), .tt-radio:not([hidden]) .tt-x, .hh-over:not([hidden]), .tt-card:not([hidden])');

/** Цель прямо сейчас: двор, гости или вылазка */
function findTarget(): ActionTarget | null {
  if (!hero || covered()) return null;
  if (sortie?.active) return sortie.target(hoverAt);
  if (building || placer.carrying || yard?.placing || visit?.friendsOpen) return null;
  if (visit?.where) return visit.target();
  const t = shelterTarget();
  if (!t) return null;
  return {
    kind: t.kind,
    at: new Vector3(t.x, 1.6, t.z),
    outline: outline.idOf(t.item.node),
    // тем же путём, что тап по вещи; готовое — как нажатие по бирке станка
    run: () => (t.kind === 'take' ? stations?.take(t.id) : useItem(t.item)),
  };
}
/** последняя посчитанная цель: пересчёт раз в 4 кадра, вместе с подсветкой */
let aimed: ActionTarget | null = null;
bindAction((fresh) => {
  if (covered()) return null;
  if (fresh) aimed = findTarget();
  return aimed;
}, (p) => stations?.project(p) ?? null);

// подсветка того, с чем можно взаимодействовать (ТЗ 6.3): под курсором (только мышь), дело героя, цель обучения
let hoverAt: { x: number; y: number } | null = null;
canvas.addEventListener('pointermove', (e) => {
  const r = canvas.getBoundingClientRect();
  hoverAt = e.pointerType === 'mouse' ? { x: e.clientX - r.left, y: e.clientY - r.top } : null;
});
canvas.addEventListener('pointerleave', () => (hoverAt = null));
let hoverFrame = 0;
let hoverId = 0;
scene.onBeforeRenderObservable.add(() => {
  // выбор цели и пикинг под курсором — раз в 4 кадра: дорого
  if (++hoverFrame % 4 === 0) {
    hoverItem = hoverAt && !sortie?.active ? placer.itemAt(hoverAt.x, hoverAt.y) : null;
    aimed = findTarget();
    // под курсором пусто — подсвечиваем то, что возьмёт кнопка действия или E
    const under = hoverItem && hoverItem.id !== 'mower' ? outline.idOf(hoverItem.node) : 0;
    hoverId = under || (aimed?.outline ?? 0);
  }
  if (building || placer.carrying || document.body.classList.contains('cw-open')) {
    outline.highlight(0, 0, 0);
    return;
  }
  const job = gather?.target;
  const goal = tut?.targetItem();
  outline.highlight(hoverId, job ? outline.idOf(job.node) : 0, goal ? outline.idOf(goal.node) : 0);
});
scene.onBeforeRenderObservable.add(() => {
  if (hero) hero.enabled = !placer.carrying;
  // карта теней (квадрат 24 м) едет за кадром, иначе вдали от центра тени пропадают
  sun.position.copyFrom(camera.target.subtract(sunDir.scale(25)));
  // квадрат карты теней — по кадру: в 8 м тени чётче и рисуется меньше вещей
  sun.shadowFrustumSize = Math.max(16, shadowReach() * 2 + 2);
});

// ---------- режимы и интерфейс ----------
// HUD убежища «Журнал» (данные пока заглушкой в ui/state.ts)
const hud = createHud(canvas, {
  // закладка «Строить» — режим стройки: сетка, подсветка занятых клеток, масштаб до 36 м
  tab: (name) => {
    if (visit?.where) return;
    if (name === 'Строить') setBuild(!building);
    else if (name === 'Друзья') visit?.openFriends();
    // склад работает с первого бревна, ещё до сарая (ТЗ 1.1)
    else if (name === 'Склад') storeWin?.toggle();
    else if (name === 'Работники') {
      yard?.cancel();
      if (opened?.shelter.base.buildings.assembly_rig) workersWin?.openList();
      else toast('Сначала постройте станок сборки');
    }
    else if (name === 'Задания') tasksWin?.open();
    else console.log('[hud] закладка:', name);
  },
  collectAll: () => stations?.collectAll(),
  // тап по кредитам — торговый терминал (Интерфейс 6)
  credits: () => trade?.open(),
  goal: () => tut?.toggleCard(),
  menu: () => help.toggle(),
  polygon: () => {
    if (!visit?.where && !building && !placer.carrying) mapWin?.open();
  },
  entry: (e) => {
    if (e.building) craft?.open(e.building as BuildingId);
  },
});
const account = createAccountUi(hud.root, SAVE_KEY);
// меню «≡» и настройки — размытый слой (макет A2); перенос на другое устройство — в «Настройки → Аккаунт»
// настройки создаются раньше сохранения: берём его в момент обращения
const nameSave = {
  get shelter() {
    return opened!.shelter;
  },
  act: (a: Parameters<Opened['act']>[0]) => opened!.act(a),
  save: () => opened!.save(),
};
const settings = createSettings(hud.root, { back: () => help.show(), transfer: () => account.open(), save: nameSave });
const help = createMenu(hud.root, () => document.querySelector<HTMLElement>('.j-menu'), { settings: () => settings.open() });
let autoScale: ReturnType<typeof createAutoScale> | null = null;
scene.onAfterRenderObservable.add(() => {
  const next = autoScale?.(engine.getDeltaTime());
  if (next) engine.setHardwareScalingLevel(1 / next);
});
// настройки применяются сразу (ТЗ «Склад и настройки», 2.2)
onPrefs((p) => {
  document.documentElement.style.setProperty('--fk', String(p.text / 100));
  document.body.classList.toggle('soft-fx', p.soft);
  const q = quality();
  const dpr = Math.min(window.devicePixelRatio || 1, q === 'high' ? 2 : q === 'mid' ? 1.5 : 1);
  engine.setHardwareScalingLevel(1 / dpr);
  // «Графика» по устройству: не тянет — сами рисуем мельче; выбранное игроком не трогаем
  autoScale = p.quality ? null : createAutoScale([dpr, ...[1.5, 1.25, 1].filter((x) => x < dpr)], 1000 / fps());
  sun.shadowEnabled = q !== 'low';
  shadowSize(q === 'high' ? 2048 : 1024);
  engine.maxFPS = fps();
  iso.autoFollow = p.follow;
});
// ---------- телефон: стик слева, номера очереди добычи ----------
createStick(hud.root, iso, {
  allowed: () => !!hero && !building && !placer.carrying && !yard?.placing,
  move: (v) => {
    if (!hero) return;
    hero.stick = v;
    if (v) gather?.cancel(); // стик — стоп работе и очереди, как тап по земле
  },
  tap: (x, y, e) => iso.onTap?.(x, y, e),
});
const marks: HTMLElement[] = [];
scene.onAfterRenderObservable.add(() => {
  const list = building ? [] : gather?.queueMarks() ?? [];
  while (marks.length < list.length) {
    const m = document.createElement('div');
    m.className = 'gq-n';
    hud.root.append(m);
    marks.push(m);
  }
  marks.forEach((m, i) => {
    const q = list[i];
    const scr = q && stations?.project(q.at);
    m.hidden = !scr;
    if (!scr) return;
    m.textContent = String(q.n);
    m.style.transform = `translate(${scr.x}px, ${scr.y}px) scale(${stations!.scale})`;
  });
});

// ---------- перекрытие: вещь между камерой и героем полупрозрачна ----------
createOcclusion(scene, camera, {
  items: () => placer.items,
  hero: () => hero?.position ?? null,
  outlineHide: (m, h) => outline.hide(m, h),
  off: () => building || placer.carrying,
});

let night = false;
// ---------- общие сутки (sim/clock.ts): свет, косилка и часы в HUD идут по времени ----------
/** что знать о вещи, чтобы озвучить действие с ней */
const ITEM_SOUND: ItemInfo = {
  tier: (id) => gearStats(id)?.tier ?? 0,
  wear: (id) => (!gearKind(id) || gearKind(id) === 'weapon' ? null : isMetal(gearStats(id)) ? 'metal' : 'cloth'),
};
/** сдвиг часов для отладки (N): прыжок к ближайшему закату или рассвету */
let clockShift = 0;
const clockNow = () => serverNow() + clockShift;
let lastDark = -1, lastGolden = -1, lastLeft = '';
function tickClock() {
  const t = dayTime(clockNow());
  // свет меняем, только когда он заметно сдвинулся: смешивание пересоздаёт цвета
  if (Math.abs(t.dark - lastDark) > 0.002 || Math.abs(t.golden - lastGolden) > 0.004) {
    lastDark = t.dark;
    lastGolden = t.golden;
    mixLook(t.dark, t.golden);
    // к закату и рассвету солнце ниже — тени длиннее, но свет всё так же спереди-слева
    const g = t.golden * (1 - t.dark);
    sunDir.copyFrom(v3(0.55, 0.38 - 0.16 * g, -0.75).normalize());
    sun.direction.copyFrom(sunDir);
    applyLook();
  }
  // ночь для косилки и HUD — с середины заката
  const isNight = t.dark >= 0.5;
  const left = minutesLeft(t.left);
  if (isNight !== night || left !== lastLeft) {
    if (isNight !== night) mower?.setNight(isNight);
    night = isNight;
    lastLeft = left;
    document.getElementById('night')!.textContent = night ? 'К рассвету' : 'К закату';
    hud.set({ night: t.night, timeLeft: left });
  }
}
/** отладка: за 20 с до ближайшей смены дня и ночи — посмотреть закат или рассвет */
function toggleNight() {
  clockShift += dayTime(clockNow()).left - 20_000;
  tickClock();
}
tickClock();
scene.onBeforeRenderObservable.add(createSoundscape({ sortie: () => !!sortie?.active, night: () => night }));
scene.onBeforeRenderObservable.add(tickClock);

document.getElementById('night')!.addEventListener('click', toggleNight);
window.addEventListener('keydown', (e) => {
  // открыто меню или окно «Управление» — клавиши игры молчат; в поле ввода (поиск склада) — тоже:
  // в русской раскладке «ш» — та же клавиша, что I
  if (help.open || (e.target as HTMLElement | null)?.closest?.('input, textarea')) return;
  // E — кнопка действия: то же, что на телефоне (в окне постройки E листает вкладки — там цели нет)
  if (e.code === 'KeyE' && !e.repeat) action.press();
  // в вылазке остальные клавиши двора молчат: пробел там — удар (камера не прыгает), склад и стройка не открываются
  if (sortie?.active) return;
  // Esc при закрытых окнах открывает меню (ТЗ «Склад и настройки», 2.1); состояние — до того, как другие ветки его поменяют
  const idle = e.code === 'Escape' && !visit?.where && !visit?.friendsOpen && !building && !placer.carrying &&
    !document.body.classList.contains('cw-open') && !document.querySelector('.hp-back:not([hidden]), .tt-radio:not([hidden]) .tt-x');
  if (idle) return help.show();
  // ` — отладочная панель (ночь, состояние косилки, верстак); только в разработке
  if (import.meta.env.DEV && e.code === 'Backquote') {
    const dbg = document.getElementById('hud')!;
    dbg.hidden = !dbg.hidden;
  }
  if (import.meta.env.DEV && e.code === 'KeyN') toggleNight();
  if (e.code === 'Space') iso.home();
  if (e.code === 'Escape' && visit?.friendsOpen) visit.closeFriends();
  else if (e.code === 'Escape' && visit?.where) visit.askLeave();
  // G — режим стройки (сетка); Esc — выйти из него
  if (e.code === 'KeyG' && !visit?.where && !yard?.placing && (building || !document.body.classList.contains('cw-open'))) setBuild(!building);
  // I — склад (Интерфейс 4.1)
  if (e.code === 'KeyI' && !e.repeat && !visit?.where && !building && !yard?.placing && (storeWin?.isOpen || !document.body.classList.contains('cw-open'))) storeWin?.toggle();
  if (e.code === 'Escape' && building) setBuild(false);
  // R — в стройке и при переносе повернуть объект на 90°; B — крышка ящика.
  // Верстак чинится и работает через окно (очередь в sim/), отдельных клавиш больше нет
  if (e.code === 'KeyR' && (building || placer.busy)) placer.rotate();
  // дальше отладка: H — другой герой, T — следующий предмет, Y — следующая анимация
  if (!import.meta.env.DEV) return;
  if (e.code === 'KeyH') void setHero(heroId === 'female' ? 'male' : 'female');
  if (e.code === 'KeyT') void holdItem(...TEST_ITEMS[(testItem = (testItem + 1) % TEST_ITEMS.length)]);
  if (e.code === 'KeyY' && heroModel) {
    const names = Object.keys(heroModel.clips);
    const n = names[(names.indexOf(heroModel.playing ?? 'run') + 1) % names.length];
    heroModel.play(n, { repeat: 3 });
  }
  if (e.code === 'KeyB') bench?.setToolbox(!bench.boxOpen);
  // 1–5: состояния косилки (покой, заметил, злится, ЭМИ, остов)
  const n = Number(e.key);
  if (n >= 1 && n <= MOWER_STATES.length) setMowerState(MOWER_STATES[n - 1]);
});

window.addEventListener('keyup', (e) => {
  if (e.code === 'KeyE') action.release();
});
window.addEventListener('blur', () => action.release());

const STATE_LABEL: Record<MowerState, string> = {
  idle: 'Покой', notice: 'Заметил', angry: 'Злится', emp: 'ЭМИ', off: 'Остов',
};
const stateBtn = document.getElementById('state')!;
function setMowerState(s: MowerState) {
  mower?.setState(s);
  stateBtn.textContent = STATE_LABEL[s];
}
// отладка убежища: конец обучения (таймеры настоящие, стройки с временем), ресурсы, начать заново
document.getElementById('tutorialEnd')!.addEventListener('click', () => {
  if (!stations || !opened) return;
  opened.act({ t: 'dev', what: 'end_tutorial' });
  stations.commit();
});
document.getElementById('rich')!.addEventListener('click', () => {
  if (!stations) return;
  if (!opened) return;
  opened.act({ t: 'dev', what: 'rich' });
  stations.commit();
});
document.getElementById('reset')!.addEventListener('click', () => {
  if (!confirm(MSG.resetAsk)) return;
  // сброс — тоже действие: иначе сервер при входе вернёт прежнее убежище
  if (opened) opened.act({ t: 'dev', what: 'reset' });
  else {
    forget();
    localStorage.removeItem('shelter');
  }
  location.reload();
});
stateBtn.addEventListener('click', () => {
  const i = MOWER_STATES.indexOf(mower?.state ?? 'idle');
  setMowerState(MOWER_STATES[(i + 1) % MOWER_STATES.length]);
});
canvas.addEventListener('dblclick', () => sortie?.active || iso.home());

const start = document.getElementById('start')!;
/** «Подарок за заход» сам — при первом входе за игровой день, после обучения */
function offerGift() {
  const s = opened?.shelter;
  const day = String(gameDay(serverNow()));
  if (!s || s.base.tutorial || !calendarView(s, serverNow()).ready || localStorage.getItem('gift.day') === day) return;
  localStorage.setItem('gift.day', day);
  giftWin?.open();
}
document.getElementById('play')!.addEventListener('click', async () => {
  start.classList.add('hidden');
  document.body.classList.add('started');
  startHint(hud.root);
  offerGift();
  void initAudio().catch((e) => console.warn('[audio]', e)); // фон и музыку включает soundscape
  // На iPhone полноэкранного режима во вкладке нет: на весь экран игра открывается с иконки.
  const el = document.documentElement;
  if (el.requestFullscreen && !window.matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches) {
    try {
      await el.requestFullscreen({ navigationUI: 'hide' });
      const orientation = screen.orientation as ScreenOrientation & { lock?: (o: string) => Promise<void> };
      await orientation.lock?.('landscape');
    } catch {
      /* браузер не дал — играем в окне */
    }
  }
});

window.addEventListener('resize', () => engine.resize());

load()
  .then(() => {
    document.body.classList.add('ready');
    engine.runRenderLoop(() => scene.render());
  })
  .catch((err) => {
    console.error(err);
    document.body.classList.add('failed');
    document.getElementById('status')!.textContent = err instanceof ModError ? err.message : MSG.loadFailed;
  });

// для отладки из консоли браузера
if (import.meta.env.DEV) {
  Object.assign(window, { scene, camera, iso, grid, placer, setBuild, look, OUTLINE, toggleNight, setMowerState, hud, setHero, holdItem, toolsHeroUrl, toolsUrl, itemsP0Url });
  Object.defineProperty(window, 'mower', { get: () => mower });
  Object.defineProperty(window, 'bench', { get: () => bench });
  Object.defineProperty(window, 'hero', { get: () => hero });
  Object.defineProperty(window, 'heroModel', { get: () => heroModel });
  Object.defineProperty(window, 'gather', { get: () => gather });
  Object.defineProperty(window, 'stations', { get: () => stations });
  Object.defineProperty(window, 'craft', { get: () => craft });
  Object.defineProperty(window, 'tut', { get: () => tut });
  Object.defineProperty(window, 'beds', { get: () => beds });
}

// снимки HUD в headless Chrome: /?shot — сразу «Играть», /?shot&open — с раскрытой лентой (только режим разработки)
if (import.meta.env.DEV && new URLSearchParams(location.search).has('shot')) {
  start.classList.add('hidden');
  document.body.classList.add('started');
  startHint(hud.root);
  if (new URLSearchParams(location.search).has('open')) hud.open(true);
  // /?shot&grid — сразу в режиме стройки; &w=20 — ширина кадра в метрах
  if (new URLSearchParams(location.search).has('grid')) setBuild(true);
  const w = Number(new URLSearchParams(location.search).get('w'));
  if (w > 0) iso.zoomTo(w, true);
}

// снимок кадра в полном размере → game/.shots/<имя>.png (сервер разработки, см. vite.config.ts)
if (import.meta.env.DEV) {
  Object.assign(window, {
    shot: async (name: string) => {
      scene.render();
      const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, 'image/png'));
      const res = await fetch('/__shot/' + encodeURIComponent(name), { method: 'POST', body: blob });
      return res.ok ? res.text() : 'ошибка ' + res.status;
    },
  });
}
