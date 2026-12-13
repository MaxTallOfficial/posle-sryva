// Декодеры сжатых моделей раздаём со своего адреса, а не с cdn.babylonjs.com.
// meshopt берётся из пакета Babylon; файлы KTX2 лежат в public/decoders/ktx2 — пока их нет, остаётся CDN.
import { MeshoptCompression } from '@babylonjs/core/Meshes/Compression/meshoptCompression';
import { KhronosTextureContainer2 } from '@babylonjs/core/Misc/khronosTextureContainer2';
import meshoptUrl from '@babylonjs/core/assets/meshopt/meshopt_decoder.js?url';

MeshoptCompression.Configuration = { decoder: { url: meshoptUrl } };

if (__LOCAL_KTX2__) {
  const at = (f: string) => `${import.meta.env.BASE_URL}decoders/ktx2/${f}`;
  KhronosTextureContainer2.URLConfig = {
    jsDecoderModule: at('babylon.ktx2Decoder.js'),
    jsMSCTranscoder: at('msc_basis_transcoder.js'),
    wasmMSCTranscoder: at('msc_basis_transcoder.wasm'),
    wasmZSTDDecoder: at('zstddec.wasm'),
    wasmUASTCToASTC: at('uastc_astc.wasm'),
    wasmUASTCToBC7: at('uastc_bc7.wasm'),
    wasmUASTCToRGBA_UNORM: at('uastc_rgba8_unorm_v2.wasm'),
    wasmUASTCToRGBA_SRGB: at('uastc_rgba8_srgb_v2.wasm'),
    wasmUASTCToR8_UNORM: at('uastc_r8_unorm.wasm'),
    wasmUASTCToRG8_UNORM: at('uastc_rg8_unorm.wasm'),
  };
}
