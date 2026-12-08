// Частицы работающих станков: дым, пар, искры, опилки, каменная пыль. Ставятся в пустышки моделей
// (smoke, steam, fx_sparks, fx_weld, fx_arc, fx_sawdust, fx_dust, fx_drill) и идут, пока у постройки есть очередь.
// Количество малое: на телефоне в кадре бывает несколько станков сразу.
import { Color4, ParticleSystem, Vector3, type BaseTexture, type Scene } from '@babylonjs/core';
import { softDot } from './fx';

type Kind = 'smoke' | 'steam' | 'sparks' | 'sawdust' | 'dust';

/** Пустышка модели → вид частиц */
export const FX_POINTS: Record<string, Kind> = {
  smoke: 'smoke',
  steam: 'steam',
  fx_sparks: 'sparks',
  fx_weld: 'sparks',
  fx_arc: 'sparks',
  fx_sawdust: 'sawdust',
  fx_drill: 'sawdust',
  fx_dust: 'dust',
};

/** Сколько частиц в секунду, пока станок работает */
const RATE: Record<Kind, number> = { smoke: 6, steam: 5, sparks: 18, sawdust: 24, dust: 16 };

let dot: BaseTexture | null = null;

export function workFx(scene: Scene, name: string, kind: Kind): { ps: ParticleSystem; rate: number } {
  dot ??= softDot('stationFxDot', scene, 32);
  const capacity = { smoke: 40, steam: 30, sparks: 50, sawdust: 60, dust: 50 }[kind];
  const ps = new ParticleSystem(name, capacity, scene);
  ps.particleTexture = dot;
  ps.emitter = Vector3.Zero();
  ps.emitRate = 0;
  ps.blendMode = ParticleSystem.BLENDMODE_STANDARD;
  ps.minAngularSpeed = -1;
  ps.maxAngularSpeed = 1;
  switch (kind) {
    case 'smoke':
      // серый дым поднимается и расходится; ночью не светится
      ps.color1 = new Color4(0.55, 0.53, 0.5, 0.55);
      ps.color2 = new Color4(0.45, 0.44, 0.42, 0.45);
      ps.colorDead = new Color4(0.5, 0.5, 0.5, 0);
      [ps.minSize, ps.maxSize] = [0.5, 1.1];
      [ps.minLifeTime, ps.maxLifeTime] = [2.5, 4];
      [ps.minEmitPower, ps.maxEmitPower] = [0.3, 0.6];
      ps.direction1 = new Vector3(-0.2, 1, -0.2);
      ps.direction2 = new Vector3(0.3, 1.4, 0.3);
      ps.addSizeGradient(0, 0.4);
      ps.addSizeGradient(1, 1.6);
      break;
    case 'steam':
      ps.color1 = new Color4(0.95, 0.95, 0.93, 0.6);
      ps.color2 = new Color4(0.88, 0.9, 0.9, 0.45);
      ps.colorDead = new Color4(1, 1, 1, 0);
      [ps.minSize, ps.maxSize] = [0.25, 0.5];
      [ps.minLifeTime, ps.maxLifeTime] = [0.8, 1.4];
      [ps.minEmitPower, ps.maxEmitPower] = [0.4, 0.8];
      ps.direction1 = new Vector3(-0.1, 1, -0.1);
      ps.direction2 = new Vector3(0.1, 1.2, 0.1);
      ps.addSizeGradient(0, 0.5);
      ps.addSizeGradient(1, 1.5);
      break;
    case 'sparks':
      // искры — яркие точки, падают дугой
      ps.blendMode = ParticleSystem.BLENDMODE_ADD;
      ps.color1 = new Color4(1, 0.78, 0.35, 1);
      ps.color2 = new Color4(1, 0.55, 0.2, 1);
      ps.colorDead = new Color4(0.6, 0.2, 0.05, 0);
      [ps.minSize, ps.maxSize] = [0.03, 0.07];
      [ps.minLifeTime, ps.maxLifeTime] = [0.3, 0.7];
      [ps.minEmitPower, ps.maxEmitPower] = [1.2, 2.4];
      ps.direction1 = new Vector3(-1, 1.5, -1);
      ps.direction2 = new Vector3(1, 2.5, 1);
      ps.gravity = new Vector3(0, -9.8, 0);
      ps.manualEmitCount = 0;
      break;
    case 'sawdust':
      ps.color1 = new Color4(0.86, 0.72, 0.5, 1);
      ps.color2 = new Color4(0.74, 0.58, 0.37, 1);
      ps.colorDead = new Color4(0.8, 0.68, 0.5, 0);
      [ps.minSize, ps.maxSize] = [0.04, 0.09];
      [ps.minLifeTime, ps.maxLifeTime] = [0.5, 1];
      [ps.minEmitPower, ps.maxEmitPower] = [0.5, 1.2];
      ps.direction1 = new Vector3(-1, 0.6, -1);
      ps.direction2 = new Vector3(1, 1.4, 1);
      ps.gravity = new Vector3(0, -6, 0);
      break;
    case 'dust':
      ps.color1 = new Color4(0.78, 0.76, 0.72, 0.7);
      ps.color2 = new Color4(0.68, 0.66, 0.62, 0.6);
      ps.colorDead = new Color4(0.75, 0.73, 0.7, 0);
      [ps.minSize, ps.maxSize] = [0.15, 0.35];
      [ps.minLifeTime, ps.maxLifeTime] = [0.6, 1.2];
      [ps.minEmitPower, ps.maxEmitPower] = [0.3, 0.7];
      ps.direction1 = new Vector3(-0.6, 0.6, -0.6);
      ps.direction2 = new Vector3(0.6, 1.2, 0.6);
      ps.addSizeGradient(0, 0.6);
      ps.addSizeGradient(1, 1.4);
      break;
  }
  ps.start();
  return { ps, rate: RATE[kind] };
}
