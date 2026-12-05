// Общее для моделей из art/export/: состояние модели (один .glb) с узлами и пустышками по договору сборщика.
import { Quaternion, TransformNode, type AbstractMesh } from '@babylonjs/core';

export interface Asset {
  meshes: AbstractMesh[];
  transformNodes: TransformNode[];
}

/** Плавно к цели: доля пути за кадр не зависит от частоты кадров. */
export const approach = (v: number, to: number, rate: number, dt: number) => v + (to - v) * (1 - Math.exp(-rate * dt));

/** Одно состояние модели (один .glb): корень под держателем, узлы и пустышки по имени. */
export class Model {
  readonly root: AbstractMesh;
  readonly node = new Map<string, TransformNode>();
  constructor(asset: Asset, parent: TransformNode) {
    this.root = asset.meshes[0];
    this.root.parent = parent;
    for (const n of [...asset.meshes, ...asset.transformNodes]) this.node.set(n.name, n);
  }
  setEnabled(on: boolean) {
    this.root.setEnabled(on);
  }
  /** Сетки модели (без пустышек). */
  get meshes(): AbstractMesh[] {
    return [...this.node.values()].filter((n): n is AbstractMesh => 'getTotalVertices' in n);
  }
  /** Поворот узла в покое (как выгружен), чтобы вращать от него. */
  rest(name: string) {
    const n = this.node.get(name);
    return n ? (n.rotationQuaternion ?? Quaternion.FromEulerVector(n.rotation)).clone() : null;
  }
  /** Мировая точка пустышки. */
  point(name: string) {
    const n = this.node.get(name);
    if (!n) return null;
    n.computeWorldMatrix(true);
    return n.getAbsolutePosition().clone();
  }
}
