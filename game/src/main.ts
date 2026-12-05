// Каркас «После Срыва»: сцена в стиле «Пластик и свет» с косилкой из art/export/.
// Камера и свет — как в тесте стиля (design/Стиль, звук и музыка.md, разделы 2.3–2.4).
import './style.css';
import '@babylonjs/loaders/glTF';
import {
  ArcRotateCamera,
  Camera,
  Color3,
  Color4,
  DirectionalLight,
  Engine,
  GlowLayer,
  HemisphericLight,
  ImportMeshAsync,
  MeshBuilder,
  Scene,
  ShadowGenerator,
  SpotLight,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Material,
} from '@babylonjs/core';
import mowerUrl from '../../art/export/mower.glb?url';
import mowerWreckUrl from '../../art/export/mower_wreck.glb?url';
import bench0Url from '../../art/export/workbench_0.glb?url';
import bench1Url from '../../art/export/workbench_1.glb?url';
import toolboxUrl from '../../art/export/toolbox_old.glb?url';
import house0Url from '../../art/export/house_0.glb?url';
import house1Url from '../../art/export/house_1.glb?url';
import groundUrl from '../../art/export/ground-test.glb?url';
import { DAY, NIGHT, OUTLINE, fromBlender, hex, look, setLook } from './look';
import { MOWER_STATES, Mower, loadMowerFaces, type MowerState } from './mower';
import { Outline } from './outline';
import { House } from './house';
import { Workbench } from './workbench';
import { toonFromGltf, toonMaterial } from './toon';
import { createHud } from './ui/hud';

const canvas = document.getElementById('game') as HTMLCanvasElement;
const engine = new Engine(canvas, true, { stencil: false, powerPreference: 'high-performance' }, false);
engine.setHardwareScalingLevel(1 / Math.min(window.devicePixelRatio || 1, 2));

const scene = new Scene(engine);
scene.ambientColor = Color3.Black();
scene.skipPointerMovePicking = true;

const v3 = (x: number, y: number, z: number) => new Vector3(...fromBlender(x, y, z));

// ---------- камера: наклон 55°, угол обзора 25° по ширине ----------
const FOV = (25 * Math.PI) / 180;
const distForWidth = (w: number) => w / (2 * Math.tan(FOV / 2));
const camera = new ArcRotateCamera('cam', Math.PI / 2, (35 * Math.PI) / 180, distForWidth(8), v3(0, 0.4, 0), scene);
camera.fovMode = Camera.FOVMODE_HORIZONTAL_FIXED;
camera.fov = FOV;
camera.lowerBetaLimit = camera.upperBetaLimit = camera.beta;
camera.lowerRadiusLimit = distForWidth(3.8); // крупный план
camera.upperRadiusLimit = distForWidth(20);  // игровой масштаб
camera.wheelDeltaPercentage = 0.01;
camera.pinchDeltaPercentage = 0.004;
camera.panningSensibility = 0;
camera.minZ = 0.5;
camera.maxZ = 200;
camera.attachControl(canvas, true);

// ---------- свет: солнце спереди-слева и небо ----------
const sunDir = v3(0.55, 0.38, -0.75).normalize();
const sun = new DirectionalLight('sun', sunDir, scene);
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
// карта теней — квадрат 24 м вокруг сцены (с домом), а не вся тестовая земля: иначе тонкие листы (навес) дают полосы.
// В игре этот квадрат будет ездить за камерой.
sun.shadowFrustumSize = 24;

// фонарь героя (ночью): в руке болванки героя, светит на косилку — как в тесте стиля
// широкий конус с крутым спадом: края круга мягкие, как в тесте (w2 = 0.45), а не обрезанные
const HERO = [1.15, 0.3] as const;
const lamp = new SpotLight('lamp', v3(0.983, 0.19, 1.3), Vector3.Zero(), (120 * Math.PI) / 180, 7, scene);
lamp.setDirectionToTarget(v3(-2.19, -1.9, 0));
lamp.diffuse = new Color3(1, 0.78, 0.55);
lamp.range = 9;
lamp.specular = Color3.Black();

const glow = new GlowLayer('glow', scene, { mainTextureRatio: 0.5, blurKernelSize: 48 });
// светится только то, чему игра задала свечение (material.metadata.glow): лицо-экран, полоса, кольцо.
// У лица цвет в самой текстуре (glow = белый), у полосы — в glow.
glow.customEmissiveColorSelector = (_mesh, _sub, material, result) => {
  const g = (material?.metadata as { glow?: Color3 } | null)?.glow;
  if (g) result.set(g.r, g.g, g.b, 1);
  else result.set(0, 0, 0, 1);
};

function applyLook() {
  sun.intensity = look.sun;
  sun.diffuse = look.sunColor;
  sky.intensity = look.sky;
  sky.diffuse = look.skyColor;
  sky.groundColor = look.skyColor.scale(0.35);
  // фонарь всегда включён (днём сила 0): иначе при смене дня и ночи меняется число источников,
  // все шейдеры перестраиваются и картинка на кадр «моргает»
  lamp.intensity = look.lamp;
  glow.intensity = look.glow;
  scene.clearColor = Color4.FromColor3(look.clear, 1);
}

// ---------- контур ----------
const outline = new Outline(scene, camera);

// ---------- модели ----------
let mower: Mower | null = null;
let bench: Workbench | null = null;
let house: House | null = null;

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

async function load() {
  const ground = await ImportMeshAsync(groundUrl, scene, { pluginExtension: '.glb' });
  toonify(ground.meshes);
  for (const m of ground.meshes) m.receiveShadows = true;
  outline.add(ground.meshes, 0);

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

  // болванка героя для масштаба: рост 1,75 м (design/Стиль, звук и музыка.md, 2.3)
  const heroMat = toonMaterial('heroDummy', scene, { color: hex('#8E949B') });
  const body = MeshBuilder.CreateCapsule('heroBody', { height: 1.48, radius: 0.2 }, scene);
  body.position = v3(HERO[0], HERO[1], 0.74);
  const headBall = MeshBuilder.CreateSphere('heroHead', { diameter: 0.26, segments: 16 }, scene);
  headBall.position = v3(HERO[0], HERO[1], 1.62);
  for (const m of [body, headBall]) {
    m.material = heroMat;
    m.receiveShadows = true;
    shadows.addShadowCaster(m, false);
  }
  outline.add([body, headBall], 2);

  // убежище: верстак (сломан → ур. 1), ящик прежнего хозяина, остов косилки
  const glb = (url: string) => ImportMeshAsync(url, scene, { pluginExtension: '.glb' });
  const [b0, b1, box, wreck, h0, h1] = await Promise.all([
    glb(bench0Url), glb(bench1Url), glb(toolboxUrl), glb(mowerWreckUrl), glb(house0Url), glb(house1Url),
  ]);
  for (const a of [b0, b1, box, wreck, h0, h1]) {
    toonify(a.meshes);
    for (const m of a.meshes) {
      m.receiveShadows = true;
      shadows.addShadowCaster(m, false);
    }
  }
  // навес из профлиста — тонкий лист: материал workbench_N_roof приходит двусторонним (doubleSided в .glb)
  bench = new Workbench(scene, b0, b1, box);
  bench.holder.position = v3(3.0, 2.8, 0);
  // ящик — по договору сборщика: (2,3; −0,6) от центра верстака, поворот −4° (Blender)
  bench.boxHolder.position = new Vector3(...fromBlender(2.3, -0.6, 0));
  bench.boxHolder.rotation.y = (4 * Math.PI) / 180;
  const benchMeshes = [...b0.meshes, ...b1.meshes];
  outline.add(benchMeshes.filter((m) => !isDetail(m)), 3);
  outline.add(benchMeshes.filter(isDetail), 3, true);
  outline.add(box.meshes.filter((m) => !isDetail(m)), 4);
  outline.add(box.meshes.filter(isDetail), 4, true);

  const wreckHolder = new TransformNode('mowerWreckHolder', scene);
  wreck.meshes[0].parent = wreckHolder;
  wreckHolder.position = v3(-3.4, 2.4, 0);
  wreckHolder.rotation.y = (35 * Math.PI) / 180;
  outline.add(wreck.meshes.filter((m) => !isDetail(m) && !isLoose(m)), 5);
  outline.add(wreck.meshes.filter(isDetail), 5, true);
  outline.add(wreck.meshes.filter(isLoose), 0);

  // дом хозяина: севернее двора (высокое — севернее, ТЗ 3.3), фасадом к камере. В тестовой сцене — ближе, чем в ТЗ
  house = new House(scene, h0, h1);
  house.holder.position = v3(-3.6, 7.6, 0);
  house.setNight(night);
  const houseMeshes = [...h0.meshes, ...h1.meshes];
  outline.add(houseMeshes.filter((m) => !isDetail(m)), 6);
  outline.add(houseMeshes.filter(isDetail), 6, true);

  scene.onBeforeRenderObservable.add(() => {
    if (!bench || !house) return;
    const dt = Math.min(engine.getDeltaTime() / 1000, 0.1);
    bench.update(dt);
    house.update(dt);
    // облако починки в группе 1 закрывает всё, что за ним; героя на это время — поверх облака (группа 2)
    const g = bench.dusty || house.dusty ? 2 : 0;
    if (body.renderingGroupId !== g) body.renderingGroupId = headBall.renderingGroupId = g;
  });

  mower.target = v3(HERO[0], HERO[1], 1.62);
  scene.onBeforeRenderObservable.add(() => mower?.update(Math.min(engine.getDeltaTime() / 1000, 0.1)));
}

// ---------- режимы и интерфейс ----------
// HUD убежища «Журнал» (данные пока заглушкой в ui/state.ts)
const hud = createHud(canvas);
let night = false;
function toggleNight() {
  night = !night;
  setLook(night ? NIGHT : DAY);
  applyLook();
  mower?.setNight(night);
  house?.setNight(night);
  document.getElementById('night')!.textContent = night ? 'День' : 'Ночь';
  hud.set({ night, timeLeft: night ? '31 мин' : '47 мин' }); // заглушка часов, тексты черновые
}
applyLook();

document.getElementById('night')!.addEventListener('click', toggleNight);
window.addEventListener('keydown', (e) => {
  // ` — отладочная панель (ночь, состояние косилки, верстак)
  if (e.code === 'Backquote') {
    const dbg = document.getElementById('hud')!;
    dbg.hidden = !dbg.hidden;
  }
  if (e.code === 'KeyN') toggleNight();
  if (e.code === 'Space') camera.radius = distForWidth(8);
  // R — починить или снова сломать верстак, C — крафт у тисков, B — крышка ящика
  if (e.code === 'KeyR') benchStep(bench?.level === 1 ? 'break' : 'repair');
  if (e.code === 'KeyC') bench?.setCraft(!bench.crafting);
  if (e.code === 'KeyB') bench?.setToolbox(!bench.boxOpen);
  // H — обустроить дом или снова заколотить, O — дверь, L — люк погреба
  if (e.code === 'KeyH') {
    if (house?.level === 1) house.abandon();
    else house?.settle();
  }
  if (e.code === 'KeyO') house?.setDoor(!house.doorOpen);
  if (e.code === 'KeyL') house?.setCellar(!house.cellarOpen);
  // 1–5: состояния косилки (покой, заметил, злится, ЭМИ, остов)
  const n = Number(e.key);
  if (n >= 1 && n <= MOWER_STATES.length) setMowerState(MOWER_STATES[n - 1]);
});

const STATE_LABEL: Record<MowerState, string> = {
  idle: 'Покой', notice: 'Заметил', angry: 'Злится', emp: 'ЭМИ', off: 'Остов',
};
const stateBtn = document.getElementById('state')!;
function setMowerState(s: MowerState) {
  mower?.setState(s);
  stateBtn.textContent = STATE_LABEL[s];
}
const benchBtn = document.getElementById('bench')!;
// шаг 2 обучения по порядку: открыть ящик хозяина → починить верстак → крафт; «Сломать» — вернуть разруху
type BenchAction = 'box' | 'repair' | 'craft' | 'stop' | 'break';
function benchStep(action: BenchAction) {
  if (!bench) return;
  if (action === 'box') bench.setToolbox(true);
  if (action === 'repair') bench.repair();
  if (action === 'craft') bench.setCraft(true);
  if (action === 'stop') bench.setCraft(false);
  if (action === 'break') bench.breakDown();
  const next: Record<BenchAction, BenchAction> = { box: 'repair', repair: 'craft', craft: 'stop', stop: 'break', break: 'box' };
  const label: Record<BenchAction, string> = { box: 'Открыть ящик', repair: 'Починить', craft: 'Крафт', stop: 'Стоп', break: 'Сломать' };
  benchBtn.dataset.next = next[action];
  benchBtn.textContent = label[next[action]];
}
benchBtn.addEventListener('click', () => benchStep((benchBtn.dataset.next ?? 'box') as BenchAction));
stateBtn.addEventListener('click', () => {
  const i = MOWER_STATES.indexOf(mower?.state ?? 'idle');
  setMowerState(MOWER_STATES[(i + 1) % MOWER_STATES.length]);
});
canvas.addEventListener('dblclick', () => {
  camera.alpha = Math.PI / 2;
  camera.radius = distForWidth(8);
});

const start = document.getElementById('start')!;
document.getElementById('play')!.addEventListener('click', async () => {
  start.classList.add('hidden');
  document.body.classList.add('started');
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
    document.getElementById('status')!.textContent = 'Не удалось загрузить модели';
  });

// для отладки из консоли браузера
Object.assign(window, { scene, camera, look, OUTLINE, toggleNight, setMowerState, benchStep, hud });
Object.defineProperty(window, 'mower', { get: () => mower });
Object.defineProperty(window, 'bench', { get: () => bench });
Object.defineProperty(window, 'house', { get: () => house });

// снимки HUD в headless Chrome: /?shot — сразу «Играть», /?shot&open — с раскрытой лентой (только режим разработки)
if (import.meta.env.DEV && new URLSearchParams(location.search).has('shot')) {
  start.classList.add('hidden');
  document.body.classList.add('started');
  if (new URLSearchParams(location.search).has('open')) hud.open(true);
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
