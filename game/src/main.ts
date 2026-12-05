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
import groundUrl from '../../art/export/ground-test.glb?url';
import { DAY, NIGHT, fromBlender, hex, look, setLook } from './look';
import { Outline } from './outline';
import { toonFromGltf, toonMaterial } from './toon';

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
shadows.bias = 0.0015;
shadows.normalBias = 0.01;
sun.shadowMinZ = 1;
sun.shadowMaxZ = 60;

// фонарь героя (ночью): в руке болванки героя, светит на косилку — как в тесте стиля
// широкий конус с крутым спадом: края круга мягкие, как в тесте (w2 = 0.45), а не обрезанные
const HERO = [1.15, 0.3] as const;
const lamp = new SpotLight('lamp', v3(0.983, 0.19, 1.3), Vector3.Zero(), (120 * Math.PI) / 180, 7, scene);
lamp.setDirectionToTarget(v3(-2.19, -1.9, 0));
lamp.diffuse = new Color3(1, 0.78, 0.55);
lamp.range = 9;
lamp.specular = Color3.Black();

const glow = new GlowLayer('glow', scene, { mainTextureRatio: 0.5, blurKernelSize: 48 });
// светится только то, что запечено в текстуру свечения (лицо-экран, световое кольцо)
glow.customEmissiveColorSelector = (_mesh, _sub, material, result) => {
  const lit = !!(material as { emissiveTexture?: unknown } | null)?.emissiveTexture;
  result.set(lit ? 1 : 0, lit ? 1 : 0, lit ? 1 : 0, 1);
};

function applyLook() {
  sun.intensity = look.sun;
  sun.diffuse = look.sunColor;
  sky.intensity = look.sky;
  sky.diffuse = look.skyColor;
  sky.groundColor = look.skyColor.scale(0.35);
  lamp.intensity = look.lamp;
  lamp.setEnabled(look.lamp > 0);
  glow.intensity = look.glow;
  scene.clearColor = Color4.FromColor3(look.clear, 1);
}

// ---------- контур ----------
const outline = new Outline(scene, camera);

// ---------- модели ----------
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

  const mower = await ImportMeshAsync(mowerUrl, scene, { pluginExtension: '.glb' });
  toonify(mower.meshes);
  const holder = new TransformNode('mowerHolder', scene);
  holder.position = v3(-0.45, -0.75, 0);
  holder.rotation.y = (-28 * Math.PI) / 180;
  mower.meshes[0].parent = holder;
  for (const m of mower.meshes) {
    m.receiveShadows = true;
    shadows.addShadowCaster(m, false);
  }
  // кусочки травы на земле (узел Loose) — без контура, как всё мелкое
  outline.add(mower.meshes.filter((m) => m.name !== 'Loose'), 1);
  outline.add(mower.meshes.filter((m) => m.name === 'Loose'), 0);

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

  // голова косилки оглядывается
  const head = mower.transformNodes.find((n) => n.name === 'HeadPivot');
  if (head) {
    const base = head.rotationQuaternion ? head.rotationQuaternion.toEulerAngles() : head.rotation.clone();
    head.rotationQuaternion = null;
    head.rotation.copyFrom(base);
    let t = 0;
    scene.onBeforeRenderObservable.add(() => {
      t += engine.getDeltaTime() / 1000;
      const turn = Math.sin(t * 0.7) * 0.45 + Math.sin(t * 1.9) * 0.08;
      head.rotation.y = base.y + turn;
    });
  }
}

// ---------- режимы и интерфейс ----------
let night = false;
function toggleNight() {
  night = !night;
  setLook(night ? NIGHT : DAY);
  applyLook();
  document.getElementById('night')!.textContent = night ? 'День' : 'Ночь';
}
applyLook();

document.getElementById('night')!.addEventListener('click', toggleNight);
window.addEventListener('keydown', (e) => {
  if (e.code === 'KeyN') toggleNight();
  if (e.code === 'Space') camera.radius = distForWidth(8);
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
Object.assign(window, { scene, camera, look, toggleNight });
