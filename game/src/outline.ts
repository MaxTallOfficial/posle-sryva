// Контур по дизайн-системе: внешний — вокруг всей вещи целиком, одинаковой толщины на любом расстоянии;
// внутренние линии — тонкие, только на изломах и там, где одна деталь заслоняет другую.
// Окружение (земля, трава, камни) контура не получает: у него номер 0.
// Мелочи вещи (болты, наклейки, рычаги — узел Details) получают номер вещи + 0,25:
// общий внешний контур с вещью, но без внутренних линий — ни на них, ни вокруг них.
//
// Как устроено: отдельный проход рисует сцену в буфер «номер вещи, нормаль, глубина»,
// пост-эффект ищет края по этому буферу и рисует линии поверх готовой картинки.
import {
  Color3,
  Color4,
  Constants,
  Effect,
  PostProcess,
  RenderTargetTexture,
  ShaderMaterial,
  type AbstractMesh,
  type Camera,
  type Scene,
  type Texture,
} from '@babylonjs/core';
import { look, OUTLINE } from './look';

Effect.ShadersStore['outlineIdVertexShader'] = `
precision highp float;
attribute vec3 position;
attribute vec3 normal;
// кости и ключи формы (герой): без них контур остался бы в позе покоя
#include<bonesDeclaration>
#include<morphTargetsVertexGlobalDeclaration>
#include<morphTargetsVertexDeclaration>[0..maxSimultaneousMorphTargets]
#include<instancesDeclaration>
uniform mat4 view;
uniform mat4 projection;
varying vec3 vN;
varying float vD;
void main() {
  vec3 positionUpdated = position;
  vec3 normalUpdated = normal;
#include<morphTargetsVertexGlobal>
#include<morphTargetsVertex>[0..maxSimultaneousMorphTargets]
#include<instancesVertex>
#include<bonesVertex>
  vec4 vp = view * finalWorld * vec4(positionUpdated, 1.0);
  gl_Position = projection * vp;
  vN = normalize(mat3(view) * normalize(mat3(finalWorld) * normalUpdated));
  vD = vp.z;
}`;

Effect.ShadersStore['outlineIdFragmentShader'] = `
precision highp float;
uniform float objId;
varying vec3 vN;
varying float vD;
void main() {
  vec3 n = normalize(vN);
  gl_FragColor = vec4(objId, n.x, n.y, vD);
}`;

// вариант с вырезом по альфе текстуры: листва на карточках заслоняет ветки только листьями, а не квадратами
Effect.ShadersStore['outlineCutVertexShader'] = `
precision highp float;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
uniform mat4 world;
uniform mat4 view;
uniform mat4 projection;
varying vec3 vN;
varying float vD;
varying vec2 vUV;
void main() {
  vec4 vp = view * world * vec4(position, 1.0);
  gl_Position = projection * vp;
  vN = normalize(mat3(view) * normalize(mat3(world) * normal));
  vD = vp.z;
  vUV = uv;
}`;

Effect.ShadersStore['outlineCutFragmentShader'] = `
precision highp float;
uniform float objId;
uniform float cutoff;
uniform sampler2D cutSampler;
varying vec3 vN;
varying float vD;
varying vec2 vUV;
void main() {
  if (texture2D(cutSampler, vUV).a < cutoff) discard;
  vec3 n = normalize(vN);
  gl_FragColor = vec4(objId, n.x, n.y, vD);
}`;

Effect.ShadersStore['toonOutlineFragmentShader'] = `
precision highp float;
varying vec2 vUV;
uniform sampler2D textureSampler;
uniform sampler2D idSampler;
uniform sampler2D fxSampler;
uniform vec2 texel;
uniform float outerR;
uniform float innerR;
uniform vec3 lineColor;
uniform float tone;
uniform float toneK;
uniform float vig;
uniform vec3 hiIds;
uniform vec3 hiColor;
uniform float hiR;

bool isHi(float id) {
  return id > 0.5 && (abs(id - hiIds.x) < 0.1 || abs(id - hiIds.y) < 0.1 || abs(id - hiIds.z) < 0.1);
}

vec3 decodeN(vec4 g) {
  return vec3(g.g, g.b, -sqrt(max(0.0, 1.0 - g.g * g.g - g.b * g.b)));
}

void main() {
  vec4 c = texture2D(textureSampler, vUV);
  vec4 g0 = texture2D(idSampler, vUV);
  bool self = g0.r > 0.5;

  // внешний контур: рядом есть вещь с другим номером, и она ближе к камере
  float outer = 0.0;
  vec2 hitUV = vUV;
  // номер -1 — листва: она прячет линии за собой и сама ни с чем линий не образует
  if (g0.r > -0.5) {
    // дешёвая проверка по кольцу: всюду тот же номер — линии здесь взяться неоткуда (таких пикселей большинство)
    bool near = false;
    for (int i = 0; i < 8; i++) {
      float a = float(i) * 0.78539816;
      if (abs(texture2D(idSampler, vUV + vec2(cos(a), sin(a)) * (outerR + 0.7) * texel).r - g0.r) > 0.5) near = true;
    }
    // край линии мягкий: в пределах толщины — сплошная, ещё 0,7 пикселя дальше — в половину силы
    if (near) for (int i = 0; i < 16; i++) {
      float a = float(i) * 0.39269908;
      vec2 dir = vec2(cos(a), sin(a));
      for (int r = 0; r < 3; r++) {
        float len = r == 0 ? outerR * 0.5 : r == 1 ? outerR : outerR + 0.7;
        vec2 uv = vUV + dir * len * texel;
        vec4 g = texture2D(idSampler, uv);
        if (g.r > 0.5 && abs(g.r - g0.r) > 0.5 && (!self || g.a < g0.a - 0.05)) {
          outer = max(outer, r == 2 ? 0.5 : 1.0);
          hitUV = uv;
        }
      }
    }
    // пиксель самой вещи на её краю: цвет там уже смешан с фоном, а номер — нет; линия заходит на него на треть,
    // иначе между вещью и линией остаётся светлая крошка
    if (self && near && outerR > 0.0 && outer < 0.35) {
      for (int i = 0; i < 4; i++) {
        vec2 o = i == 0 ? vec2(1.0, 0.0) : i == 1 ? vec2(-1.0, 0.0) : i == 2 ? vec2(0.0, 1.0) : vec2(0.0, -1.0);
        vec4 g = texture2D(idSampler, vUV + o * texel);
        if (abs(g.r - g0.r) > 0.5 && g.r > -0.5 && g.a > g0.a + 0.05) { outer = 0.35; hitUV = vUV; }
      }
    }
  }

  // внутренние линии: резкий излом поверхности или деталь заметно ближе к камере
  float inner = 0.0;
  if (innerR > 0.0 && self && fract(g0.r) < 0.1) {
    vec3 n0 = decodeN(g0);
    vec2 offs[4];
    offs[0] = vec2(innerR, 0.0); offs[1] = vec2(-innerR, 0.0);
    offs[2] = vec2(0.0, innerR); offs[3] = vec2(0.0, -innerR);
    for (int i = 0; i < 4; i++) {
      vec4 g = texture2D(idSampler, vUV + offs[i] * texel);
      if (abs(g.r - g0.r) > 0.5 || fract(g.r) > 0.1) continue;
      float closer = g0.a - g.a;
      if (closer > max(0.06, 0.006 * g0.a)) inner = 1.0;
      if (dot(n0, decodeN(g)) < 0.55 && closer > -0.02) inner = max(inner, 0.85);
    }
  }

  // подсветка того, с чем можно взаимодействовать: толстая янтарная обводка снаружи вещи (ТЗ 6.3)
  float hi = 0.0;
  bool hiNear = false;
  if (hiR > 0.0 && !isHi(floor(g0.r + 0.01))) for (int i = 0; i < 16; i++) {
    float a = float(i) * 0.78539816;
    vec4 g = texture2D(idSampler, vUV + vec2(cos(a), sin(a)) * hiR * (i < 8 ? 1.0 : 0.5) * texel);
    if (isHi(floor(g.r + 0.01))) hiNear = true;
  }
  if (hiNear) for (int i = 0; i < 16; i++) {
    float a = float(i) * 0.39269908;
    vec2 dir = vec2(cos(a), sin(a));
    for (int r = 1; r <= 3; r++) {
      vec2 uv = vUV + dir * hiR * float(r) / 3.0 * texel;
      vec4 g = texture2D(idSampler, uv);
      if (isHi(floor(g.r + 0.01)) && (!self || g.a < g0.a - 0.05)) hi = 1.0;
    }
  }

  // пыль, дым и искры (буфер частиц): сквозь них линии не просвечивают
  float veil = clamp(texture2D(fxSampler, vUV).a * 1.6, 0.0, 1.0);
  // tone > 0: линия не единого цвета, а тёмный тон самой вещи (внешняя — цвет вещи по ту сторону края)
  vec3 outerCol = mix(lineColor, texture2D(textureSampler, hitUV).rgb * toneK, tone);
  vec3 innerCol = mix(lineColor, c.rgb * 0.55, tone);
  vec3 col = mix(c.rgb, innerCol, inner * (1.0 - veil));
  col = mix(col, outerCol, outer * (1.0 - veil));
  col = mix(col, hiColor, hi * (1.0 - veil * 0.5));
  vec2 q = vUV - 0.5;
  col *= 1.0 - vig * dot(q, q) * 1.6;
  gl_FragColor = vec4(col, c.a);
}`;

/** янтарь Опекуна — цвет подсветки того, с чем можно взаимодействовать */
const HI_COLOR = Color3.FromHexString('#FFB547');

export class Outline {
  private rt: RenderTargetTexture;
  private fx: RenderTargetTexture;
  private mats = new Map<string, ShaderMaterial>();
  private cuts = new Map<string, ShaderMaterial>();
  /** чей номер у сетки — чтобы подсветить вещь по её узлу */
  private ids = new Map<AbstractMesh, number>();
  /** номера подсвеченных вещей: наведение, дело героя, цель обучения; 0 — нет */
  private hi: [number, number, number] = [0, 0, 0];

  constructor(private scene: Scene, camera: Camera) {
    // размер задан числами: при { ratio } Babylon округляет до степени двойки (3840×2160 → 2048×2048),
    // и линии выходили лесенкой. И сам за окном такой буфер не следит — ниже подгоняем его по кадру
    const engine = scene.getEngine();
    const frame = () => ({ width: engine.getRenderWidth(), height: engine.getRenderHeight() });
    this.rt = new RenderTargetTexture('outlineIds', frame(), scene, {
      type: Constants.TEXTURETYPE_HALF_FLOAT,
      samplingMode: Constants.TEXTURE_NEAREST_SAMPLINGMODE,
      generateMipMaps: false,
      generateDepthBuffer: true,
    });
    this.rt.clearColor = new Color4(0, 0, 0, 1e4);
    this.rt.activeCamera = camera;
    this.rt.renderList = [];
    // частицы в буфер номеров не пишем: иначе каждая искра и клуб пыли обводятся рамкой
    this.rt.renderParticles = false;
    this.rt.renderSprites = false;
    // буфер номеров сам ничего не отсекает: без этого он рисовал все ~200 вещей сцены, а в кадре их ~50
    const inView: AbstractMesh[] = [];
    this.rt.getCustomRenderList = (_layer, list, n) => {
      inView.length = 0;
      const planes = scene.frustumPlanes;
      if (!list || !planes) return list ? [...list] : null;
      for (let i = 0; i < n; i++) {
        const m = list[i] as AbstractMesh;
        if (m.alwaysSelectAsActiveMesh || m.isInFrustum(planes)) inView.push(m);
      }
      return inView;
    };
    scene.customRenderTargets.push(this.rt);
    // этот проход идёт до того, как Babylon обновит кости для камеры: без prepare контур отстаёт от тела на кадр
    this.rt.onBeforeBindObservable.add(() => {
      for (const sk of scene.skeletons) sk.prepare(true);
    });

    // буфер только частиц (вполовину): где пыль, контур гаснет
    this.fx = new RenderTargetTexture('outlineFx', { ratio: 0.5 }, scene, {
      generateMipMaps: false,
      generateDepthBuffer: false,
    });
    this.fx.clearColor = new Color4(0, 0, 0, 0);
    this.fx.activeCamera = camera;
    this.fx.renderList = [];
    this.fx.renderParticles = true;
    scene.customRenderTargets.push(this.fx);
    // проход частиц нужен, только пока частицы живы: потом ещё пару кадров (буфер очищается) — и выключаем
    let fxOn = true;
    let idle = 0;
    scene.onBeforeRenderObservable.add(() => {
      const size = this.rt.getSize();
      if (size.width !== engine.getRenderWidth() || size.height !== engine.getRenderHeight()) this.rt.resize(frame());
      const alive = scene.particleSystems.some(
        (p) => p.getActiveCount() > 0 || (p.isStarted() && (p.emitRate > 0 || p.manualEmitCount > 0)),
      );
      if (alive) {
        idle = 0;
        if (!fxOn) {
          scene.customRenderTargets.push(this.fx);
          fxOn = true;
        }
      } else if (fxOn && ++idle > 2) {
        const i = scene.customRenderTargets.indexOf(this.fx);
        if (i >= 0) scene.customRenderTargets.splice(i, 1);
        fxOn = false;
      }
    });

    const pp = new PostProcess('toonOutline', 'toonOutline',
      ['texel', 'outerR', 'innerR', 'lineColor', 'tone', 'toneK', 'vig', 'hiIds', 'hiColor', 'hiR'], ['idSampler', 'fxSampler'], 1.0, camera);
    // сцена рисуется в буфер этого эффекта: сглаживание краёв — здесь, у холста оно выключено (main.ts)
    pp.samples = 4;
    pp.onApply = (effect) => {
      const h = pp.height;
      const k = h / 1080;
      effect.setTexture('idSampler', this.rt);
      effect.setTexture('fxSampler', this.fx);
      effect.setFloat2('texel', 1 / pp.width, 1 / h);
      // 0 — линия выключена (проба стиля)
      effect.setFloat('outerR', OUTLINE.outerPx > 0 ? Math.max(1.2, OUTLINE.outerPx * k) : 0);
      effect.setFloat('innerR', OUTLINE.innerPx > 0 ? Math.max(1.0, OUTLINE.innerPx * k) : 0);
      effect.setColor3('lineColor', OUTLINE.color);
      effect.setFloat('tone', OUTLINE.tone);
      effect.setFloat('toneK', OUTLINE.toneK);
      effect.setFloat('vig', look.vig);
      effect.setFloat3('hiIds', this.hi[0], this.hi[1], this.hi[2]);
      effect.setColor3('hiColor', HI_COLOR);
      effect.setFloat('hiR', this.hi.some((x) => x > 0) ? Math.max(2.5, 4 * k) : 0);
    };
  }

  // kind: сетки с костями и без — разными материалами, у них разные шейдеры
  private material(id: number, kind: string) {
    const key = id + kind;
    let m = this.mats.get(key);
    if (!m) {
      m = new ShaderMaterial('outlineId' + key, this.scene, 'outlineId', {
        attributes: ['position', 'normal'],
        uniforms: ['world', 'view', 'projection', 'objId'],
      });
      m.setFloat('objId', id);
      m.backFaceCulling = false;
      this.mats.set(key, m);
    }
    return m;
  }

  /**
   * Добавить сетки в проход контура. id 0 — без контура (окружение), 1, 2, … — отдельные вещи.
   * details — мелочи вещи id: только общий внешний контур, без внутренних линий.
   * Номера целые и не больше ~250: буфер хранит их в половинной точности.
   */
  add(meshes: AbstractMesh[], id: number, details = false) {
    for (const mesh of meshes) {
      if (!mesh.getTotalVertices()) continue;
      const kind = (mesh.skeleton ? 'skin' : '') + (mesh.morphTargetManager ? 'morph' : '');
      this.rt.renderList!.push(mesh);
      this.rt.setMaterialForRendering(mesh, this.material(details && id > 0 ? id + 0.25 : id, kind));
      this.ids.set(mesh, id);
    }
  }

  /** Номер вещи по её узлу (первая сетка с контуром); 0 — у вещи контура нет */
  idOf(node: { getChildMeshes(direct?: boolean): AbstractMesh[] }): number {
    for (const m of node.getChildMeshes(false)) {
      const id = this.ids.get(m);
      if (id && id > 0) return id;
    }
    return 0;
  }

  /** Подсветить вещи по номерам (до трёх): наведение, дело героя, цель обучения */
  highlight(a: number, b: number, c: number) {
    this.hi = [a, b, c];
  }

  /** Убрать сетки из прохода (сменили героя или предмет в руках) */
  remove(meshes: AbstractMesh[]) {
    const gone = new Set(meshes);
    this.rt.renderList = this.rt.renderList!.filter((m) => !gone.has(m));
    for (const m of meshes) {
      this.rt.setMaterialForRendering(m, undefined);
      this.ids.delete(m);
    }
  }

  /**
   * Листва на карточках с вырезом по альфе: в буфер идёт только сам лист.
   * С номером -1 листья не обводятся и не дают линий на стыке с ветками, но заслоняют ветки и ствол за собой — их линии не просвечивают сквозь крону.
   */
  addCutout(meshes: AbstractMesh[], id: number) {
    for (const mesh of meshes) {
      if (!mesh.getTotalVertices()) continue;
      const src = mesh.material as unknown as { diffuseTexture?: Texture | null; alphaCutOff?: number } | null;
      const tex = src?.diffuseTexture;
      if (!tex) { this.add([mesh], id); continue; }
      const key = `${id}|${tex.uniqueId}`;
      let m = this.cuts.get(key);
      if (!m) {
        m = new ShaderMaterial('outlineCut' + key, this.scene, { vertex: 'outlineCut', fragment: 'outlineCut' }, {
          attributes: ['position', 'normal', 'uv'],
          uniforms: ['world', 'view', 'projection', 'objId', 'cutoff'],
          samplers: ['cutSampler'],
        });
        m.setFloat('objId', id);
        m.setFloat('cutoff', src?.alphaCutOff ?? 0.5);
        m.setTexture('cutSampler', tex);
        m.backFaceCulling = false;
        this.cuts.set(key, m);
      }
      this.rt.renderList!.push(mesh);
      this.rt.setMaterialForRendering(mesh, m);
    }
  }

  /** Убрать сетки из контура на время (прозрачная крона) или вернуть их. */
  hide(meshes: AbstractMesh[], hidden: boolean) {
    const list = this.rt.renderList!;
    for (const mesh of meshes) {
      const i = list.indexOf(mesh);
      if (hidden && i >= 0) list.splice(i, 1);
      else if (!hidden && i < 0 && mesh.getTotalVertices()) list.push(mesh);
    }
  }
}
