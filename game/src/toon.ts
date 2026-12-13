// Тун-материал «Пластик и свет»: мягкие ступени света, цветные тени, цвет фонаря, ночная цветокоррекция.
// Устроен так же, как группа «Toon» в тесте стиля: берём суммарный рассеянный свет всех источников
// (с тенями), переводим его яркость в три ступени и красим тень в холодный цвет.
// Сделан плагином к стандартному материалу Babylon, поэтому тени, туман и все виды света работают сами.
import {
  Color3,
  Material,
  MaterialPluginBase,
  StandardMaterial,
  type MaterialDefines,
  type Scene,
  type Texture,
  type UniformBuffer,
} from '@babylonjs/core';
import { look } from './look';

export class ToonPlugin extends MaterialPluginBase {
  /**
   * @param linearTextures текстуры приходят в шейдер уже линейными (так их грузит glTF: sRGB-буфер).
   *   Тогда свет считается в линейном пространстве, как в Blender, а в цвет экрана переводится в конце.
   */
  constructor(material: Material, private linearTextures = false) {
    super(material, 'Toon', 300, { TOON: false, TOON_LINEAR: false });
    this._enable(true);
  }

  override getClassName() {
    return 'ToonPlugin';
  }

  override prepareDefines(defines: MaterialDefines) {
    defines['TOON'] = true;
    defines['TOON_LINEAR'] = this.linearTextures;
  }

  override getUniforms() {
    return {
      ubo: [
        { name: 'toonSteps', size: 3, type: 'vec3' },
        { name: 'toonThr', size: 4, type: 'vec4' },
        { name: 'toonTint', size: 3, type: 'vec3' },
        { name: 'toonGrade', size: 4, type: 'vec4' },
        { name: 'toonMisc', size: 4, type: 'vec4' },
      ],
      fragment: `#ifdef TOON
uniform vec3 toonSteps;
uniform vec4 toonThr;
uniform vec3 toonTint;
uniform vec4 toonGrade;
uniform vec4 toonMisc;
#endif`,
    };
  }

  override bindForSubMesh(ubo: UniformBuffer) {
    const l = look;
    ubo.updateFloat3('toonSteps', l.s0, l.s1, l.s2);
    ubo.updateFloat4('toonThr', l.t1, l.t2, l.w, l.w2);
    ubo.updateFloat3('toonTint', l.stint.r, l.stint.g, l.stint.b);
    ubo.updateFloat4('toonGrade', l.grade.r, l.grade.g, l.grade.b, l.desat);
    ubo.updateFloat4('toonMisc', l.lscale, l.hue, l.litgrade, 0);
  }

  override getCustomCode(shaderType: string) {
    if (shaderType !== 'fragment') return null;
    // Подменяем итоговый цвет перед туманом: diffuseBase — сумма света всех источников с тенями.
    return {
      CUSTOM_FRAGMENT_BEFORE_FOG: `
#ifdef TOON
{
  vec3 lightSum = diffuseBase / toonMisc.x;
  float L = dot(lightSum, vec3(0.2126, 0.7152, 0.0722));
  float b1 = smoothstep(toonThr.x - toonThr.z, toonThr.x + toonThr.z, L);
  float b2 = smoothstep(toonThr.y - toonThr.w, toonThr.y + toonThr.w, L);
  float band = toonSteps.x + (toonSteps.y - toonSteps.x) * b1 + (toonSteps.z - toonSteps.y) * b2;
  float k = clamp((band - toonSteps.x) / max(toonSteps.z - toonSteps.x, 1e-3), 0.0, 1.0);
  vec3 tint = mix(toonTint, vec3(1.0), k);
  float mx = max(lightSum.r, max(lightSum.g, lightSum.b));
  vec3 hueC = mx > 1e-4 ? lightSum / mx : vec3(1.0);
  vec3 lightC = band * tint * mix(vec3(1.0), hueC, toonMisc.y);
#ifdef TOON_LINEAR
  vec3 toonCol = pow(max(baseColor.rgb * pow(diffuseColor, vec3(2.2)) * lightC, 0.0), vec3(1.0 / 2.2));
  vec3 toonEm = pow(max(emissiveColor, 0.0), vec3(1.0 / 2.2));
#else
  // текстура в гамма-пространстве: переводим в него только множитель света
  vec3 toonCol = baseColor.rgb * diffuseColor * pow(lightC, vec3(1.0 / 2.2));
  vec3 toonEm = emissiveColor;
#endif
  // ночь: обесцвечивание и синева; тёплый свет фонаря их снимает
  float warm = smoothstep(0.05, 0.4, lightSum.r - lightSum.b) * toonMisc.z;
  float lum = dot(toonCol, vec3(0.299, 0.587, 0.114));
  toonCol = mix(toonCol, vec3(lum), toonGrade.a * (1.0 - warm));
  toonCol *= mix(toonGrade.rgb, vec3(1.0), warm);
  color.rgb = toonCol + toonEm;
}
#endif
`,
    };
  }
}

/** Стандартный материал со ступенчатым светом. */
export function toonMaterial(name: string, scene: Scene, opts: {
  albedo?: Texture | null;
  color?: Color3;
  normal?: Texture | null;
  invertNormalX?: boolean;
  invertNormalY?: boolean;
  emissive?: Texture | null;
  backFaceCulling?: boolean;
  linearTextures?: boolean;
} = {}) {
  const m = new StandardMaterial(name, scene);
  m.diffuseColor = opts.color ?? Color3.White();
  if (opts.albedo) m.diffuseTexture = opts.albedo;
  if (opts.normal) {
    m.bumpTexture = opts.normal;
    m.invertNormalMapX = !!opts.invertNormalX;
    m.invertNormalMapY = !!opts.invertNormalY;
  }
  if (opts.emissive) {
    // в стандартном материале текстура свечения прибавляется к emissiveColor, поэтому цвет — чёрный
    m.emissiveTexture = opts.emissive;
    m.emissiveColor = Color3.Black();
  }
  m.specularColor = Color3.Black();
  m.ambientColor = Color3.Black();
  m.backFaceCulling = opts.backFaceCulling ?? true;
  new ToonPlugin(m, !!opts.linearTextures);
  return m;
}

/** Материал из glTF (PBR) → тун-материал с теми же текстурами. */
export function toonFromGltf(src: Material, scene: Scene) {
  const p = src as unknown as Record<string, unknown>;
  const tex = (...keys: string[]) => {
    for (const k of keys) if (p[k]) return p[k] as Texture;
    return null;
  };
  // свечение с нулевой силой (emissiveFactor = 0) не включаем: так сборщик выгружает погасшие экраны (остов)
  const ec = (p['emissiveColor'] ?? p['emissionColor']) as Color3 | undefined;
  const glows = !ec || ec.r + ec.g + ec.b > 0;
  const albedo = tex('albedoTexture', 'baseColorTexture', 'diffuseTexture');
  // без текстуры цвет задан числом (линейный) — иначе тёмные части рисуются белыми
  const flat = albedo ? undefined : (p['albedoColor'] as Color3 | undefined)?.toGammaSpace();
  const m = toonMaterial(src.name + '_toon', scene, {
    color: flat,
    albedo,
    normal: tex('bumpTexture', 'geometryNormalTexture', 'normalTexture'),
    invertNormalX: !!p['invertNormalMapX'],
    invertNormalY: !!p['invertNormalMapY'],
    emissive: glows ? tex('emissiveTexture', 'emissionColorTexture') : null,
    backFaceCulling: src.backFaceCulling,
    linearTextures: true,
  });
  // альфа-тест из glTF (MASK): карточки листвы — вырез по альфе текстуры, тень тоже по вырезу
  if (src.transparencyMode === Material.MATERIAL_ALPHATEST && albedo) {
    albedo.hasAlpha = true;
    m.useAlphaFromDiffuseTexture = true; // без этого вырез идёт по альфе материала, а не текстуры
    m.transparencyMode = Material.MATERIAL_ALPHATEST;
    m.alphaCutOff = (p['alphaCutOff'] as number | undefined) ?? 0.5;
  }
  // полупрозрачное из glTF (BLEND): стёкла будки и теплицы — сила из baseColorFactor, плюс альфа текстуры
  if (src.transparencyMode === Material.MATERIAL_ALPHABLEND) {
    if (albedo) {
      albedo.hasAlpha = true;
      m.useAlphaFromDiffuseTexture = true;
    }
    m.alpha = src.alpha;
    m.transparencyMode = Material.MATERIAL_ALPHABLEND;
  }
  return m;
}
