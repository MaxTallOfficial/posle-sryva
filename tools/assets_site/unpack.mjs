// Снимает сжатие meshopt с .glb из Tripo, чтобы сайту не нужен был WebAssembly-декодер.
// node unpack.mjs ВХОД.glb ВЫХОД.glb   (запускается из папки, где установлены @gltf-transform и meshoptimizer — её готовит build.py)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';

const [, , src, dst] = process.argv;
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(src);
for (const ext of doc.getRoot().listExtensionsUsed()) {
  if (ext.extensionName === 'EXT_meshopt_compression') ext.dispose();
}
await io.write(dst, doc);
