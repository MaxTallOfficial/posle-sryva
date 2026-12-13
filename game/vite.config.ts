import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import { packModels } from './tools/pack-models.ts';

// Снимки из игры в полном размере для ревью моделей (только в режиме разработки и только с этого компьютера):
// в консоли игры shot('имя') → game/.shots/имя.png. Папка не попадает в git.
function shots(): Plugin {
  const dir = resolve(__dirname, '.shots');
  return {
    name: 'shots',
    apply: 'serve',
    configureServer(server) {
      server.middlewares.use('/__shot/', (req, res) => {
        const local = ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress ?? '');
        const name = decodeURIComponent((req.url ?? '').replace(/^\//, '').split('?')[0]);
        if (req.method !== 'POST' || !local || !/^[\w-]{1,64}$/.test(name)) {
          res.statusCode = 403;
          res.end();
          return;
        }
        const chunks: Buffer[] = [];
        let size = 0;
        req.on('data', (c: Buffer) => {
          size += c.length;
          if (size > 30 * 1024 * 1024) req.destroy();
          else chunks.push(c);
        });
        req.on('end', () => {
          const png = Buffer.concat(chunks);
          if (png.subarray(1, 4).toString() !== 'PNG') {
            res.statusCode = 400;
            res.end();
            return;
          }
          mkdirSync(dir, { recursive: true });
          writeFileSync(resolve(dir, name + '.png'), png);
          res.end(resolve(dir, name + '.png'));
        });
      });
    },
  };
}

// Телефон в вертикали: игра повёрнута во фрейме (index.html), а env(safe-area-inset-*) внутри отдаёт отступы
// неповёрнутого телефона — шапка уезжала вниз на высоту выреза. Все env() в стилях идут через --safe-*,
// фрейм их обнуляет (сам он уже стоит вне выреза).
const safeArea = {
  postcssPlugin: 'safe-area-vars',
  OnceExit(root: { walkDecls(cb: (d: { value: string }) => void): void }) {
    root.walkDecls((d) => {
      d.value = d.value.replace(/env\(\s*safe-area-inset-(top|right|bottom|left)(?:\s*,\s*0px)?\s*\)/g,
        'var(--safe-$1, env(safe-area-inset-$1, 0px))');
    });
  },
};

// Модели лежат вне папки игры, в art/export/; игра получает их сжатые копии из .models/ (tools/pack-models.ts).
export default defineConfig({
  // выкладка под подпутём: BASE=/путь/ npm run build
  base: process.env.BASE || '/',
  define: { __LOCAL_KTX2__: JSON.stringify(existsSync(resolve(__dirname, 'public/decoders/ktx2/babylon.ktx2Decoder.js'))) },
  assetsInclude: ['**/*.glb'],
  plugins: [packModels(), shots()],
  css: { postcss: { plugins: [safeArea] } },
  server: {
    host: true, // открыть игру с телефона в той же сети Wi-Fi
    port: 5173,
    fs: { allow: ['..'] },
    // сервер игры (server/index.ts, порт 8787): время, сохранение, перенос; без него игра идёт на часах и хранилище браузера
    proxy: { '/api': 'http://localhost:8787' },
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 6000,
  },
});
