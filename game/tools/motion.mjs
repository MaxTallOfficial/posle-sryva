// Движение частей из записей вещей (art/source/tripo/objects, поле moving) → content/core/motion.json.
// Запуск после правки записей: node tools/motion.mjs
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';

const DIR = new URL('../../art/source/tripo/objects/', import.meta.url);
export const OUT = new URL('../content/core/motion.json', import.meta.url);

export function collect() {
  const out = {};
  const walk = (o) => {
    if (!o || typeof o !== 'object') return;
    if (typeof o.id === 'string' && Array.isArray(o.moving)) {
      const parts = {};
      for (const m of o.moving) {
        if (!m?.type) continue;
        // крышка тайника в файле открыта и пока не анимируется: ход от покоя увёл бы её вдвое дальше
        const openRest = o.id.startsWith('stash_box') && m.node === 'lid';
        const type = openRest ? 'fixed' : m.type;
        // «a, b» — одна строка на несколько одинаковых узлов
        for (const node of String(m.node).split(',').map((n) => n.trim())) {
          parts[node] = { type, ...(type === 'fixed' || type === 'scroll' ? {} : { axis: m.axis, range: m.range }), ...(m.with ? { with: m.with } : {}) };
        }
      }
      if (Object.keys(parts).length) out[o.id] = parts;
    }
    Object.values(o).forEach(walk);
  };
  for (const f of readdirSync(DIR).filter((f) => f.endsWith('.json')).sort()) walk(JSON.parse(readFileSync(new URL(f, DIR), 'utf8')));
  return out;
}

export const text = () => '{\n' + Object.entries(collect()).map(([id, p]) => `  ${JSON.stringify(id)}: ${JSON.stringify(p)}`).join(',\n') + '\n}\n';

if (import.meta.url === new URL(`file://${process.argv[1]}`).href) writeFileSync(OUT, text());
