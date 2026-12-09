// Баланс «обучение → кузнец» (ТЗ убежища 2.7) по настоящим данным кода: цены построек и рецептов — craftData,
// добыча — NODES, состав зоны — START_ZONE. Всё сводится к сырью: доска = 2 бревна, блок = 2 камня, слиток = 3 лома.
// Цель ТЗ: дерево и камень с запасом 15–35%, железа без Свалки нарочно не хватает (~95 лома), 3 вылазки закрывают.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BUILDINGS, NODES, RECIPES, START_ZONE, GATE_COST, type NodeDef, type Yield } from '../src/sim/index.ts';

type Raw = Record<string, number>;
const RAW = ['res_logs', 'res_stone', 'res_scrap_iron', 'res_scrap_copper', 'res_scrap_lead', 'res_sticks', 'res_wire'];

/** раскладывает цену до сырья по рецептам переработки (доски, блоки, слитки, провод) */
function expand(cost: Yield, out: Raw = {}): Raw {
  for (const [id, n] of Object.entries(cost) as [string, number][]) {
    const r = (RECIPES as Record<string, { cost: Yield; gives: { items?: Yield } }>)[id];
    const made = r?.gives.items?.[id as keyof Yield];
    if (!RAW.includes(id) && r && made) expand(scale(r.cost, Math.ceil(n / made)), out);
    else out[id] = (out[id] ?? 0) + n;
  }
  return out;
}
const scale = (c: Yield, k: number): Yield => Object.fromEntries(Object.entries(c).map(([id, n]) => [id, (n as number) * k])) as Yield;
const add = (...cs: Yield[]): Yield => {
  const o: Record<string, number> = {};
  for (const c of cs) for (const [id, n] of Object.entries(c) as [string, number][]) o[id] = (o[id] ?? 0) + n;
  return o as Yield;
};
const cost = (id: keyof typeof RECIPES) => RECIPES[id].cost;
const build = (id: keyof typeof BUILDINGS) => BUILDINGS[id][0].cost;

// Чего в коде ещё нет — из ТЗ 2.7, помечено
const BLACKSMITH_BODY: Yield = { res_iron: 30 }; // корпус кузнеца (сборка работников — не в коде)
const BATTERY: Yield = { res_lead: 1, res_copper: 1 }; // батарея на второй день кузнеца
const CABLE_FROM_PANEL = 2; // 2 провода из щитка на столбе (ТЗ 2.7) — не в коде

const NEED = {
  'A. до первой вылазки': add(
    build('workbench'), cost('tool_axe_stone'), cost('tool_pick_stone'), cost('tool_shovel_wood'),
    build('sawmill'), build('smelter'), cost('tool_axe_1'), cost('tool_pick_1'), build('storage'), build('kitchen'), build('loom'),
  ),
  'B. до строителя': GATE_COST,
  'C. до кузнеца': add(
    build('assembly_rig'), build('stonecutter'), build('forge'),
    cost('part_frame_1'), cost('part_drive_1'), { res_cable: 4 }, // плата управления I: 2 платы (не из убежища) и 4 провода
    BLACKSMITH_BODY, BATTERY, cost('tool_axe_1'), cost('tool_pick_1'), // инструменты взамен стёртых
    { res_cable: -CABLE_FROM_PANEL },
  ),
};

function zone(): Raw {
  const out: Raw = {};
  const take = (def: NodeDef, k: number) => {
    const units = def.mode === 'hand' ? def.units : 1;
    for (const [id, n] of Object.entries(def.yield) as [string, number][]) out[id] = (out[id] ?? 0) + n * units * k;
  };
  let trees = 0;
  for (const [id, k] of Object.entries(START_ZONE) as [keyof typeof NODES, number][]) {
    const def = NODES[id] as NodeDef;
    take(def, k);
    if ('leaves' in def && def.leaves === 'stump') trees += k;
  }
  take(NODES.stump as NodeDef, trees);
  return expand(out as Yield);
}

test('стартовая зона совпадает с итогом ТЗ 2.3', () => {
  const z = zone();
  // 510 брёвен с пнями + 16 досок руками = 542 в пересчёте на брёвна
  assert.equal(z.res_logs, 542);
  assert.equal(z.res_stone, 249);
  assert.equal(z.res_scrap_iron, 220);
  assert.equal(z.res_scrap_copper, 34);
  assert.equal(z.res_scrap_lead, 9);
  assert.equal(z.res_sticks, 28);
  assert.equal(z.res_wire, 12);
});

test('баланс до кузнеца: дерево и камень с запасом 15–35%, железо — со Свалки', () => {
  const need = expand(add(...Object.values(NEED)));
  const have = zone();
  const margin = (id: string) => (have[id] - need[id]) / need[id];
  const rows = RAW.map((id) => `${id.padEnd(17)} нужно ${String(need[id] ?? 0).padStart(4)}  есть ${String(have[id] ?? 0).padStart(4)}  запас ${need[id] ? Math.round(margin(id) * 100) + '%' : '—'}`);
  console.log('\n' + rows.join('\n'));
  for (const id of ['res_logs', 'res_stone']) {
    assert.ok(margin(id) >= 0.15 && margin(id) <= 0.35, `${id}: запас ${Math.round(margin(id) * 100)}%, нужно 15–35%`);
  }
  assert.ok(margin('res_scrap_copper') >= 0.15, `медь: запас ${Math.round(margin('res_scrap_copper') * 100)}%`);
  assert.ok(have.res_scrap_lead >= need.res_scrap_lead, 'свинца хватает');
  assert.ok(have.res_sticks >= need.res_sticks && have.res_wire >= need.res_wire, 'палок и проволоки хватает');
  // железа нарочно не хватает: 60–130 лома со Свалки; 3 вылазки по ~50 закрывают
  const lack = need.res_scrap_iron - have.res_scrap_iron;
  assert.ok(lack >= 60 && lack <= 130, `нехватка железа ${lack} лома, по ТЗ ~95`);
  assert.ok(lack <= 3 * 50, '3 вылазки на Свалку закрывают нехватку');
});
