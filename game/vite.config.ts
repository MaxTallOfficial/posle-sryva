import { defineConfig } from 'vite';

// Модели лежат вне папки игры, в art/export/ — сборка берёт их прямо оттуда.
export default defineConfig({
  assetsInclude: ['**/*.glb'],
  server: {
    host: true, // открыть игру с телефона в той же сети Wi-Fi
    port: 5173,
    fs: { allow: ['..'] },
  },
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 6000,
  },
});
