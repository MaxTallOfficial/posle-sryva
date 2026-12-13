// Пол убежища: трава как основа, проплешины, тропы и гравий смешаны крупными мягкими масками.
// К сетке объектов пол не привязан (решение пользователя 2026-12-06): клетки — только для построек и декора.
// Фактуры — game/public/textures/ground_*.jpg (бесшовные 1024², Gemini, JPEG 88), повтор 5 м: без мелкой ряби.
// Свет и тени — тот же тун-материал, что у моделей (плагин к StandardMaterial подменяет только цвет основы).
import {
  DynamicTexture,
  MaterialPluginBase,
  MeshBuilder,
  Texture,
  type Material,
  type MaterialDefines,
  type Mesh,
  type Scene,
  type UniformBuffer,
} from '@babylonjs/core';
import { toonMaterial } from './toon';

/** Тропа: ломаная в координатах сцены (x, z), ширина в метрах */
export interface Path { pts: [number, number][]; width: number; gravel?: number }
/** Проплешина: центр, радиус */
export interface Patch { x: number; z: number; r: number }

const TILE_M = 5;

class GroundPlugin extends MaterialPluginBase {
  constructor(material: Material, private tex: Record<'grass' | 'dirt' | 'path' | 'gravel' | 'mask', Texture>, private rect: [number, number, number]) {
    super(material, 'Ground', 200, { GROUND: false });
    this._enable(true);
  }
  override getClassName() {
    return 'GroundPlugin';
  }
  override prepareDefines(defines: MaterialDefines) {
    defines['GROUND'] = true;
  }
  override isReadyForSubMesh() {
    return Object.values(this.tex).every((t) => t.isReady());
  }
  override getSamplers(samplers: string[]) {
    samplers.push('gGrass', 'gDirt', 'gPath', 'gGravel', 'gMask');
  }
  override getUniforms() {
    return {
      ubo: [{ name: 'gRect', size: 4, type: 'vec4' }],
      // без UBO gRect объявляется здесь; с UBO — в блоке UBO (ADDITIONAL_FRAGMENT_DECLARATION туда не попадает)
      fragment: `#ifdef GROUND
uniform vec4 gRect;
#endif`,
    };
  }
  override bindForSubMesh(ubo: UniformBuffer) {
    ubo.updateFloat4('gRect', this.rect[0], this.rect[1], this.rect[2], 1 / TILE_M);
    ubo.setTexture('gGrass', this.tex.grass);
    ubo.setTexture('gDirt', this.tex.dirt);
    ubo.setTexture('gPath', this.tex.path);
    ubo.setTexture('gGravel', this.tex.gravel);
    ubo.setTexture('gMask', this.tex.mask);
  }
  override getCustomCode(shaderType: string) {
    if (shaderType !== 'fragment') return null;
    return {
      // текстуры и шум — в точке, которая есть всегда: с UBO (телефоны) объявления из getUniforms().fragment терялись
      CUSTOM_FRAGMENT_DEFINITIONS: `#ifdef GROUND
uniform sampler2D gGrass;
uniform sampler2D gDirt;
uniform sampler2D gPath;
uniform sampler2D gGravel;
uniform sampler2D gMask;
float gHash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float gNoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(gHash(i), gHash(i + vec2(1, 0)), u.x), mix(gHash(i + vec2(0, 1)), gHash(i + vec2(1, 1)), u.x), u.y);
}
float gFbm(vec2 p) { return gNoise(p) * 0.6 + gNoise(p * 2.07 + 13.1) * 0.3 + gNoise(p * 4.3 + 7.7) * 0.1; }
#endif`,
      CUSTOM_FRAGMENT_UPDATE_DIFFUSE: `
#ifdef GROUND
{
  vec2 w = vPositionW.xz;
  float k = gRect.w;
  // крупные пятна (7–20 м): ими прячем повтор тайла и рвём края масок
  float n1 = gFbm(w / 7.0);
  float n2 = gFbm(w / 19.0 + 31.0);
  // трава: два слоя одного тайла — 5 м и 12 м под углом 37°, смешаны пятнами
  mat2 R = mat2(0.799, 0.602, -0.602, 0.799);
  vec3 grass = mix(texture2D(gGrass, w * k).rgb, texture2D(gGrass, R * w / 12.0).rgb, smoothstep(0.35, 0.65, n2));
  vec3 dirt = texture2D(gDirt, R * w * k * 0.9 + 0.37).rgb;
  vec3 path = texture2D(gPath, w * k * 0.8).rgb;
  vec3 gravel = texture2D(gGravel, R * w * k).rgb;
  vec4 m = texture2D(gMask, (w - gRect.xy) / gRect.z);
  // проплешины: нарисованные места (у верстака, у остова) и редкие пятна от шума
  float dirtM = smoothstep(0.42, 0.62, m.b + (n1 - 0.5) * 0.55) ;
  dirtM = max(dirtM, smoothstep(0.70, 0.80, n1 * 0.6 + n2 * 0.5) * 0.85);
  float gravelM = smoothstep(0.40, 0.62, m.g + (n1 - 0.5) * 0.5);
  float pathM = smoothstep(0.42, 0.58, m.r + (n1 - 0.5) * 0.35);
  vec3 col = grass;
  col = mix(col, dirt, dirtM);
  col = mix(col, gravel, gravelM);
  col = mix(col, path, pathM);
  // лёгкая «погода» пятнами: на 4% светлее и темнее, без ряби
  col *= 0.96 + 0.08 * n2;
  baseColor.rgb = col;
}
#endif
`,
    };
  }
}

/** Маска R — тропа, G — гравий, B — проплешины. Квадрат size м с центром в (cx, cz), 8 пикселей на метр */
function paintMask(scene: Scene, cx: number, cz: number, size: number, paths: Path[], patches: Patch[]) {
  const px = 512;
  const s = px / size;
  const tex = new DynamicTexture('groundMask', { width: px, height: px }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, px, px);
  // u по x, v по z; DynamicTexture по умолчанию перевёрнута по v (invertY) — рисуем «снизу вверх»
  const X = (x: number) => (x - (cx - size / 2)) * s;
  const Y = (z: number) => px - (z - (cz - size / 2)) * s;
  ctx.globalCompositeOperation = 'lighter';
  ctx.lineCap = ctx.lineJoin = 'round';
  const stroke = (p: Path, w: number, color: string) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = w * s;
    ctx.beginPath();
    p.pts.forEach(([x, z], i) => (i ? ctx.lineTo(X(x), Y(z)) : ctx.moveTo(X(x), Y(z))));
    ctx.stroke();
  };
  for (const p of paths) {
    if (p.gravel) stroke(p, p.width + p.gravel * 2, 'rgb(0,255,0)');
    stroke(p, p.width, 'rgb(255,0,0)');
  }
  for (const b of patches) {
    ctx.fillStyle = 'rgb(0,0,255)';
    ctx.beginPath();
    ctx.ellipse(X(b.x), Y(b.z), b.r * s, b.r * s * 0.8, 0.6, 0, Math.PI * 2);
    ctx.fill();
  }
  // мягкие края: размытие на ~1 м (две пары проходов по 4 пикселя)
  const img = ctx.getImageData(0, 0, px, px);
  blur(img.data, px, 5);
  blur(img.data, px, 5);
  ctx.putImageData(img, 0, 0);
  tex.update(true);
  tex.wrapU = tex.wrapV = Texture.CLAMP_ADDRESSMODE;
  return tex;
}

/** Размытие квадратным окном по x и по y (каналы RGB) */
function blur(d: Uint8ClampedArray, n: number, r: number) {
  const tmp = new Float32Array(n * n * 3);
  for (let pass = 0; pass < 2; pass++) {
    for (let a = 0; a < n; a++) {
      for (let c = 0; c < 3; c++) {
        let sum = 0;
        const at = (b: number) => (pass ? (b * n + a) : (a * n + b));
        for (let b = -r; b <= r; b++) sum += d[at(Math.min(n - 1, Math.max(0, b))) * 4 + c];
        for (let b = 0; b < n; b++) {
          tmp[at(b) * 3 + c] = sum / (2 * r + 1);
          sum += d[at(Math.min(n - 1, b + r + 1)) * 4 + c] - d[at(Math.max(0, b - r)) * 4 + c];
        }
      }
    }
    for (let i = 0; i < n * n; i++) for (let c = 0; c < 3; c++) d[i * 4 + c] = tmp[i * 3 + c];
  }
}

/** at — центр пола (x, z) в сцене: двор в гостях стоит далеко от своего (visitScene.ts) */
export function createGround(scene: Scene, opt: { size: number; paths: Path[]; patches: Patch[]; at?: [number, number] }): Mesh {
  const [cx, cz] = opt.at ?? [0, 0];
  const t = (name: string) => {
    const tx = new Texture(`${import.meta.env.BASE_URL}textures/${name}.jpg`, scene, false, true, Texture.TRILINEAR_SAMPLINGMODE);
    tx.anisotropicFilteringLevel = 8;
    return tx;
  };
  const mask = paintMask(scene, cx, cz, opt.size, opt.paths, opt.patches);
  const mat = toonMaterial('ground', scene);
  new GroundPlugin(mat, {
    grass: t('ground_grass'), dirt: t('ground_grass_dirt'), path: t('ground_path'), gravel: t('ground_gravel'), mask,
  }, [cx - opt.size / 2, cz - opt.size / 2, opt.size]);
  const g = MeshBuilder.CreateGround('ground', { width: opt.size, height: opt.size }, scene);
  g.position.set(cx, 0, cz);
  g.material = mat;
  g.receiveShadows = true;
  g.isPickable = false;
  return g;
}
