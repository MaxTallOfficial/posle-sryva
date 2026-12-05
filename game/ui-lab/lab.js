// UI-лаборатория «После Срыва»: переключатели, рамки-пластины, данные макетов.
// Все тексты черновые — финальные пишет копирайтер по design/Голос игры.md.
import { ICONS, icon, hydrateIcons } from './icons.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const stage = $('#stage');
const viewport = $('#viewport');

const SCREENS = [
  ['home', 'Убежище'],
  ['sortie', 'HUD вылазки'],
  ['storage', 'Склад'],
  ['bench', 'Станок'],
  ['map', 'Карта Полигона'],
  ['notify', 'Уведомления'],
  ['kit', 'Набор'],
];

/* ---------- пластина: 9-частная рамка ---------- */
// Контур тёмный тёплый, скос справа сверху, светлая кромка сверху, тёмная ступень снизу,
// потёртости только в углах (углы не растягиваются). Центр — ровная заливка под текст.
function plateSVG({ fill, ink = '#1E1A17', rim, low = 'rgba(0,0,0,.20)', scuff = 'rgba(255,238,214,.09)' }) {
  const outer = 'M9 0H37L48 11V39A9 9 0 0 1 39 48H9A9 9 0 0 1 0 39V9A9 9 0 0 1 9 0Z';
  const inner = 'M9.5 2.5H36L45.5 12V38.5A7 7 0 0 1 38.5 45.5H9.5A7 7 0 0 1 2.5 38.5V9.5A7 7 0 0 1 9.5 2.5Z';
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48" viewBox="0 0 48 48">
<defs><clipPath id="c"><path d="${inner}"/></clipPath></defs>
<path d="${outer} ${inner}" fill-rule="evenodd" fill="${ink}"/>
<path d="${inner}" fill="${fill}"/>
<g clip-path="url(#c)">
<rect x="0" y="42.4" width="48" height="4" fill="${low}"/>
<path d="M7 4.1H35.3L43.9 12.7" fill="none" stroke="${rim}" stroke-width="1.6" stroke-linecap="round"/>
<path d="M4.2 8.5V14" stroke="${rim}" stroke-width="1.2" stroke-linecap="round"/>
<path d="M4.4 35.5q2.4-1.6 4.6.2l-.6 3.4q-2.6.6-4-1.2z" fill="${scuff}"/>
<path d="M40.8 41.6l3-1.2" stroke="${scuff}" stroke-width="1.4" stroke-linecap="round"/>
</g>
<path d="M17.5 1.2h4.5M0.9 21v3" stroke="#5A4F45" stroke-width="1.1" stroke-linecap="round"/>
</svg>`;
  return `url("data:image/svg+xml;utf8,${encodeURIComponent(svg)}")`;
}

function applyPlates() {
  const night = stage.dataset.time === 'night';
  const rim = night ? 'rgba(255,196,120,.42)' : 'rgba(255,238,214,.14)';
  stage.style.setProperty('--img-plate', plateSVG({ fill: '#2B2724', rim }));
  stage.style.setProperty('--img-hud', plateSVG({ fill: night ? 'rgba(36,32,30,.86)' : 'rgba(43,39,36,.80)', ink: 'rgba(30,26,23,.92)', rim }));
  stage.style.setProperty('--img-sheet', plateSVG({ fill: '#282421', rim }));
}

/* ---------- пузыри над объектами ---------- */
const BUB = 'M24 52L14.5 38.45A19 19 0 1 1 33.5 38.45Z';
function buildBubbles(root = document) {
  $$('.bubble', root).forEach((b) => {
    if (b.querySelector('.bshape')) return;
    const prog = b.dataset.kind === 'build'
      ? `<circle class="progbg" cx="24" cy="22" r="15.5"/><circle class="prog" cx="24" cy="22" r="15.5" pathLength="100" stroke-dasharray="60 100" transform="rotate(-90 24 22)"/>` : '';
    b.insertAdjacentHTML('afterbegin', `<svg class="bshape" viewBox="0 0 48 56"><path class="o" d="${BUB}"/><path class="f" d="${BUB}"/>${prog}</svg>`);
  });
}

/* ---------- склад ---------- */
const INV = [
  ['planks', 'Доски', 34], ['log', 'Брёвна', 46], ['stone', 'Камень', 28], ['iron', 'Железо', 12], ['copper', 'Медь', 7],
  ['wire', 'Провод', 9], ['coal', 'Уголь', 15], ['battery', 'Батарея', 3], ['board', 'Плата управления', 1], ['frame', 'Каркас', 1],
  ['drive', 'Привод', 2], ['capacitor', 'Конденсатор', 4], ['potato', 'Картофель', 22], ['carrot', 'Морковь', 9], ['fish', 'Рыба', 4],
  ['seed', 'Семена льна', 12, { mark: 'heart' }], ['machete', 'Мачете', 1, { tier: 1 }], ['pistol', 'Пистолет', 1, { tier: 2 }],
  ['backpack', 'Рюкзак туриста', 1, { tier: 3 }], ['medkit', 'Аптечка', 5], ['grenade', 'Граната', 2], ['ammo', 'Патроны', 60],
  ['flashlight', 'Фонарь', 1, { tier: 1 }], ['keycard', 'Ключ-карта I', 1], ['blueprint', 'Обрывок чертежа', 3], ['radio', 'Радиоприёмник', 1, { mark: 'star' }],
];
const ROMAN = ['', 'I', 'II', 'III', 'IV'];
const DESCR = {
  planks: 'Ровные доски с лесопилки. Нужны почти везде: грядки, мастерские, станок.',
  pistol: 'Надёжный, но громкий: выстрел поднимает тревогу.',
};
function renderInv(sel = 0) {
  const grid = $('#inv-grid');
  grid.innerHTML = INV.map(([ic, , n, o = {}], i) => `
    <button class="cell${i === sel ? ' sel' : ''}" data-i="${i}" data-tip="${INV[i][1]}">
      ${o.tier ? `<span class="tier t${o.tier}" data-t="${ROMAN[o.tier]}"></span>` : ''}
      ${icon(ic)}${n > 1 ? `<span class="n">${n}</span>` : ''}
      ${o.mark ? `<span class="mark">${icon(o.mark, 's16')}</span>` : ''}
    </button>`).join('');
  const [ic, name, n, o = {}] = INV[sel];
  $('#inv-detail').innerHTML = `
    <div class="big"><span class="cell">${o.tier ? `<span class="tier t${o.tier}" data-t="${ROMAN[o.tier]}"></span>` : ''}${icon(ic)}</span>
      <div><h3>${name}</h3><div class="meta">На складе: <b>${n}</b>${o.tier ? ` · тир ${ROMAN[o.tier]}` : ''}</div></div></div>
    <p>${DESCR[ic] || 'Описание черновое: одно-два предложения, до 140 знаков.'}</p>
    ${ic === 'planks' ? `<div class="needs"><div class="lbl-sec">Ждут</div><div style="display:flex;gap:6px;flex-wrap:wrap"><span class="tag">${icon('saw', 's16')}Дровосек · 20</span><span class="tag">${icon('house', 's16')}Навес · 12</span></div></div>` : ''}
    <div class="acts">
      <button class="key">${icon('magnifier', 's24')}Где взять?</button>
      <button class="key">${icon('credits', 's24')}Продать<span class="price">4 кр/шт</span></button>
    </div>`;
  $$('.cell', grid).forEach((c) => c.addEventListener('click', () => renderInv(+c.dataset.i)));
}

/* ---------- станок ---------- */
function initBench() {
  const pop = $('#where-pop');
  $('#where-core').addEventListener('click', (e) => { e.stopPropagation(); pop.hidden = !pop.hidden; });
  $('#where-close').addEventListener('click', () => { pop.hidden = true; });
  // тап по недостающему ингредиенту сразу открывает «Где взять?»
  $('#ing-core').addEventListener('click', (e) => {
    if (e.target.closest('svg') === $('#ing-core').firstElementChild) return;
    if ($('#ing-core').classList.contains('miss')) pop.hidden = !pop.hidden;
  });
  // лаб: щелчок по значку ядра — «ядро найдено»
  let found = false;
  $('#ing-core').firstElementChild.addEventListener('click', () => {
    found = !found;
    pop.hidden = true;
    const row = $('#ing-core');
    row.classList.toggle('miss', !found);
    row.querySelector('.hv').innerHTML = `<b>${found ? 1 : 0}</b> / 1`;
    row.querySelector('.ok').outerHTML = icon(found ? 'check' : 'cross', 'ok');
    $('#where-core').hidden = found;
    const go = $('#bench-go');
    go.disabled = !found;
    go.classList.toggle('amber', found);
    go.innerHTML = `${found ? '' : icon('lock', 's20')}Собрать<kbd>Enter</kbd>`;
    $('#bench-why').innerHTML = found ? 'Свободный слот: 1<br>займёт 2 ч' : 'Не хватает:<br>простое ядро';
  });
}

/* ---------- карта ---------- */
const LOCS = {
  sub: {
    name: 'Старая подстанция', sub: 'Окраина · проект «Энергосеть»', threat: 2,
    facts: [['Машины', `<span class="elite" title="элита">${icon('golem')}</span>${icon('mower')}`], ['Ресурсы', `${icon('copper')}${icon('capacitor')}`],
      ['Коллекция', `<span class="coll"><i class="got"></i><i></i><i></i><i></i><i></i></span>&nbsp;1/5`], ['Задания', '2 из 6']],
    side: [['backpack', 'Здесь лежит рюкзак'], ['sun', 'До ночи 12 мин']], key: 'Собраться', amber: true,
    pic: '58% 46%', tasks: [[1, 'Найти вход в трансформаторную'], [1, 'Отключить сирену'], [0, 'Взломать ретранслятор'], [0, 'Победить трансформаторного голема']],
  },
  vil: {
    name: 'Заброшенный посёлок', sub: 'Окраина · проект «Умный посёлок»', threat: 2,
    facts: [['Машины', `${icon('mower')}${icon('workers')}`], ['Ресурсы', `${icon('seed')}${icon('board')}`],
      ['Коллекция', `<span class="coll"><i></i><i></i><i></i><i></i><i></i></span>&nbsp;0/5`], ['Задания', '0 из 5']],
    side: [['wave', 'Сюжет ведёт сюда'], ['sun', 'До ночи 12 мин']], key: 'Собраться', amber: true,
  },
  les: {
    name: 'Лесополоса', sub: 'Окраина · своя локация', threat: 0,
    facts: [['Работники', `${icon('saw')}${icon('saw')}${icon('watering')}`], ['Заряд', 'у огородника — меньше суток'],
      ['Событие', `${icon('diamond')} упавший дрон · ещё 1 ч 20 мин`]],
    side: [['battery', '<b>✓</b> Взять батареи: 1']], key: 'Поехать', amber: true, pic: '30% 30%', picTag: 'своя локация',
  },
  dump: {
    name: 'Свалка техники', sub: 'Окраина · своя локация', threat: 0,
    facts: [['Работники', `${icon('magnet')}${icon('battery-x')}`], ['Встал', 'разборщик: нужна батарея']],
    side: [['battery', '<b>✓</b> Взять батареи: 1']], key: 'Поехать', amber: true,
  },
  bunker: {
    name: 'Бункер гражданской обороны', sub: 'Окраина · бункер 1-го тира', threat: 3,
    facts: [['Босс', 'Смотритель'], ['Ключ-карты', `${icon('keycard')} 2`], ['Состояние', `${icon('door')} полон · сброс в 05:00`]],
    side: [['friends', 'Позвать можно у кард-ридера']], key: 'В лобби', amber: true,
  },
  coal: {
    name: 'Угольный разрез', sub: 'Окраина · путь закрыт', threat: 2,
    facts: [['Путь', 'расчистить спуск'], ['Нужно', `${icon('stone')}10/10 ${icon('planks')}20/20 ${icon('iron')}5/5`]],
    side: [['check', 'Всего хватает']], key: 'Построить путь', amber: true,
  },
  home: { name: 'Убежище', sub: 'Твой дом', threat: 0, facts: [['Сейчас', 'урожай и 1 вещь у верстака']], side: [], key: 'Домой', amber: true },
  anya: { name: 'Убежище Ани', sub: 'Друг · в сети', threat: 0, facts: [['Сегодня', `${icon('shovel')} клады: 10 · полив: 1`], ['Хотелка', `${icon('wire')}${icon('seed')}`]], side: [['friends', 'Подарить · Обмен']], key: 'В гости', amber: true },
  vanya: { name: 'Убежище Вани', sub: 'Друг · не в сети', threat: 0, facts: [['Сегодня', `${icon('shovel')} клады: 4`]], side: [], key: 'В гости', amber: true },
};
function renderLoc(id) {
  const L = LOCS[id] || LOCS.sub;
  const g = $(`#mapsvg [data-loc="${id}"]`);
  let mini = '';
  if (g) {
    const c = g.cloneNode(true);
    c.removeAttribute('transform');
    c.querySelectorAll('.hit,.sel-ring,.walker').forEach((n) => n.remove());
    mini = `<svg class="token-mini mapsvg mini" viewBox="-36 -36 72 72">${c.outerHTML}</svg>`;
  }
  const skulls = L.threat ? `<div class="threat">${[1, 2, 3, 4, 5].map((i) => icon('skull', 's16' + (i > L.threat ? ' off' : ''))).join('')}<span>угроза ${L.threat}</span></div>` : '';
  const pic = L.pic ? `<div class="loc-pic only-pc" style="background-position:${L.pic}"><span class="tag">${L.picTag || 'снимок разведки'}</span></div>` : '';
  const tasks = L.tasks ? `<div class="loc-tasks only-pc"><div class="lbl-sec">Задания локации</div>${L.tasks.map(([ok, t]) => `<div class="ltask${ok ? ' done' : ''}">${icon(ok ? 'check' : 'tasks', 's20')}<span>${t}</span></div>`).join('')}</div>` : '';
  $('#loc-card').innerHTML = `${pic}
    <div class="lhead">${mini}<div><h3>${L.name}</h3><small>${L.sub}</small>${skulls}</div></div>
    <div class="facts">${L.facts.map(([k, v]) => `<span class="lbl-sec" style="margin:0">${k}</span><span class="row">${v}</span>`).join('')}</div>
    <div class="side">${L.side.map(([ic, t]) => `<span class="line">${icon(ic)}${t}</span>`).join('')}
      <button class="key${L.amber ? ' amber' : ''}">${L.key}<kbd>Enter</kbd></button></div>${tasks}`;
  $('#loc-sheet').hidden = false;
  // кольцо выбора
  $$('#mapsvg .sel-ring').forEach((n) => n.remove());
  if (g && !g.classList.contains('obst')) {
    const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    ring.setAttribute('class', 'sel-ring');
    ring.setAttribute('r', g.dataset.loc === 'anya' || g.dataset.loc === 'vanya' ? '30' : '40');
    g.insertBefore(ring, g.querySelector('.hit'));
  }
}
function initMap() {
  // насечки корпоративной печати по внешнему кольцу
  const C = [1180, 280];
  let d = '';
  for (let a = 152; a <= 208; a += 2) {
    const r1 = 1080, r2 = a % 10 === 0 ? 1100 : 1090, t = (a * Math.PI) / 180;
    d += `M${(C[0] + r1 * Math.cos(t)).toFixed(1)} ${(C[1] + r1 * Math.sin(t)).toFixed(1)}L${(C[0] + r2 * Math.cos(t)).toFixed(1)} ${(C[1] + r2 * Math.sin(t)).toFixed(1)}`;
  }
  $('#map-ticks').innerHTML = `<path d="${d}" class="ringl"/>`;
  $$('#mapsvg [data-loc]').forEach((g) => g.addEventListener('click', (e) => { e.stopPropagation(); renderLoc(g.dataset.loc); }));
  $('#mapsvg').addEventListener('click', () => { if (stage.dataset.device === 'phone') $('#loc-sheet').hidden = !$('#loc-sheet').hidden; });
  $('#legend-btn').addEventListener('click', () => { $('#legend').hidden = !$('#legend').hidden; });
  const ring = (dash, col = 'var(--amber)') => `<svg viewBox="-14 -14 28 28" width="26" height="26"><circle r="10" fill="none" stroke="#1E1A17" stroke-width="6"/><circle r="10" fill="none" stroke="${col}" stroke-width="3" pathLength="100" stroke-dasharray="${dash} 100" transform="rotate(-90)"/><circle r="6" fill="#F4F1E8" stroke="#1E1A17" stroke-width="2"/></svg>`;
  const LEG = [
    [icon('mast', 's24'), 'Ретранслятор Надзора — не зачищена'],
    [icon('arc', 's24'), 'Свет Опекуна — своя локация'],
    [`<svg viewBox="0 0 26 26" width="26" height="26"><circle cx="13" cy="13" r="11" fill="url(#fog-pat)" stroke="#8FA59C" stroke-dasharray="3 3"/></svg>`, 'Туман — закрыта'],
    [icon('build', 's24'), 'Завал пульсирует — путь можно открыть'],
    [ring(100), 'Работник трудится'],
    [ring(40), 'Заряд кончится за сутки'],
    [icon('battery-x', 's24'), 'Работник встал'],
    [icon('diamond', 's24'), 'Событие · кольцо — сколько осталось'],
    [icon('door', 's24'), 'Бункер полон · лампа горит'],
    [icon('backpack', 's24'), 'Здесь рюкзак павшего героя'],
    [icon('wave', 's24'), 'Сюжет ведёт сюда'],
    [icon('skull', 's24'), 'Угроза 1–5'],
    [icon('lock', 's24'), 'Ворота периметра'],
    [icon('house', 's24'), 'Убежище: своё и друзей'],
  ];
  $('#legend-body').innerHTML = LEG.map(([i, t]) => `<span style="display:flex;align-items:center;gap:8px">${i}${t}</span>`).join('');
  renderLoc('sub');
}

/* ---------- уведомления ---------- */
const TOASTS = [
  { ico: 'build', text: 'Плавильня построена. Строитель свободен' },
  { opekun: true, text: '…до заката… <i class="q">‥</i> меньше часа…' },
  { ico: 'check', text: 'Задание выполнено: первые доски', strip: 'var(--ready)' },
  { friend: 'var(--p2)', text: 'Грядки политы. Помощь: Ваня' },
];
const dotsSVG = () => {
  let s = '';
  for (let y = 0; y < 5; y++) for (let x = 0; x < 12; x++) s += `<circle cx="${3 + x * 5.1}" cy="${3 + y * 5}" r="1.7" data-x="${x}" data-y="${y}"/>`;
  return s;
};
function toastHTML(t) {
  if (t.opekun) return `<div class="opekun enter"><span class="sig">${icon('arc', 'nosil')}<svg class="dots" viewBox="0 0 62 26" data-dots>${dotsSVG()}</svg></span><span>${t.text}</span></div>`;
  const lead = t.friend ? `<span class="portrait" style="--ps:30px;--pc:${t.friend}">${icon('hero')}</span>` : icon(t.ico);
  const st = t.strip || t.friend || '#C9BBA6';
  return `<div class="toast plate enter"><span class="strip v" style="background:${st};box-shadow:none;animation:none"></span>${lead}${t.text}</div>`;
}
let toastI = 0;
function cycleToast() {
  const slot = $('#toast-slot');
  if (slot) slot.innerHTML = toastHTML(TOASTS[toastI % TOASTS.length]);
  // в вылазке: Опекун предупреждает о закате, тост то появляется, то уходит
  const os = $('#opekun-slot');
  if (os) os.innerHTML = toastI % 3 === 2 ? '' : toastHTML({ opekun: true, text: '…до заката… меньше часа… уходи к убежищу…' });
  toastI++;
}
function animateDots() {
  const tt = performance.now() / 420;
  $$('.screen.on svg[data-dots]').forEach((svg) => {
    if (!svg.firstChild) svg.innerHTML = dotsSVG();
    svg.querySelectorAll('circle').forEach((c) => {
      const x = +c.dataset.x, y = +c.dataset.y;
      const h = 2 + Math.round(1.6 * Math.sin(x * 0.9 + tt) * Math.sin(x * 0.37 - tt * 0.6));
      const on = Math.abs(y - 2) <= Math.abs(h - 2) && !(x === 7 && Math.sin(tt * 3) > 0.6);
      c.classList.toggle('on', on);
    });
  });
}

/* ---------- набор ---------- */
const lum = (hex) => {
  const v = hex.replace('#', '').match(/../g).map((h) => parseInt(h, 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
};
const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const COLORS = [
  ['#2B2724', 'Пластина', 'фон окон и панелей'], ['#3A332D', 'Клавиша', 'приподнятое'], ['#201C19', 'Ячейка', 'утопленное'],
  ['#1E1A17', 'Контур', 'как у моделей'], ['#F2EADC', 'Текст', 'основной'], ['#C9BBA6', 'Текст 2', 'второстепенный'],
  ['#A39684', 'Текст 3', 'подписи'], ['#FFB547', 'Янтарь', 'Опекун, своё, главное действие'], ['#FF2E4D', 'Красный', 'Надзор, опасность — заливки'],
  ['#FF5A6E', 'Красный текст', 'надписи об опасности'], ['#7CC6F2', 'Голубой', 'информация, ток, сюжет'], ['#4FC3A1', 'Готово', 'всегда с галочкой'],
  ['#B98CFF', 'Событие', 'всегда ромб'], ['#8E857B', 'Встал', 'с перечёркнутой батареей'],
  ['#B9703F', 'Тир I', 'железо · квадрат'], ['#8DB0D2', 'Тир II', 'сталь · восьмиугольник'], ['#9A8BE0', 'Тир III', 'титан · ромб'], ['#FFF3DD', 'Тир IV', 'сплав ядра · круг'],
  ['#6FC3FF', 'Игрок 1', 'голубой'], ['#A8E063', 'Игрок 2', 'салатовый'], ['#C39BFF', 'Игрок 3', 'фиолетовый'], ['#F4F1EA', 'Игрок 4', 'белый'],
];
function renderKit() {
  $('#kit-colors').innerHTML = COLORS.map(([hex, name, what]) => {
    const dark = lum(hex) < 0.08;
    const r = dark ? cr('#F2EADC', hex) : cr(hex, '#2B2724');
    const label = dark ? 'текст на нём' : 'на пластине';
    return `<div class="sw"><div class="c" style="background:${hex}"></div><div class="d"><span class="cr${r < 4.5 ? ' bad' : ''}">${r.toFixed(1)}</span><b>${name}</b><code>${hex}</code><br>${what}<br><span style="color:var(--text-3)">${label}</span></div></div>`;
  }).join('');
  $('#kit-icons').innerHTML = Object.keys(ICONS).map((k) => `<div class="kit-item">${icon(k)}<span>${k}</span></div>`).join('');
  const B = [['ready', 'crate', 'готово · тап — забрать', 'check'], ['harvest', 'potato', 'урожай · провести пальцем'], ['stop', 'battery-x', 'встал · тап — зарядить'],
    ['sleep', 'sleep', 'мастер без дела'], ['build', 'build', 'стройка · кольцо прогресса'], ['miss', 'coal', 'не хватает · тап — где взять', 'minus']];
  $('#kit-bubbles').innerHTML = B.map(([k, ic, t, m]) => `<div class="kit-item" style="width:110px"><div class="onbg world" style="width:100px;height:86px;position:relative;padding:0">
    <button class="bubble" data-kind="${k}" style="--x:50%;--y:86%;animation:none">${icon(ic)}${m ? `<span class="bmark${m === 'minus' ? ' minus' : ''}">${icon(m)}</span>` : ''}</button></div>${t}</div>`).join('');
  buildBubbles($('#kit-bubbles'));
}

/* ---------- состояние лаборатории ---------- */
const state = { s: 'home', d: innerWidth < 1000 ? 'phone' : 'pc', t: 'day', f: 'fit', v: 'none' };
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  for (const k of ['s', 'd', 't', 'f', 'v']) if (p.get(k)) state[k] = p.get(k);
}
function writeHash() {
  history.replaceState(null, '', '#' + new URLSearchParams(state).toString());
}
function apply() {
  stage.dataset.device = state.d;
  stage.dataset.time = state.t;
  $$('.screen').forEach((s) => s.classList.toggle('on', s.dataset.screen === state.s));
  viewport.className = state.v === 'none' ? '' : 'v-' + state.v;
  $$('#opt-screen button').forEach((b) => b.classList.toggle('on', b.dataset.v === state.s));
  for (const [id, k] of [['#opt-device', 'd'], ['#opt-time', 't'], ['#opt-fit', 'f'], ['#opt-vision', 'v']]) {
    $$(id + ' button').forEach((b) => b.classList.toggle('on', b.dataset.v === state[k]));
  }
  applyPlates();
  fit();
  writeHash();
  if (state.s === 'map' && state.d === 'pc') $('#loc-sheet').hidden = false;
}
function fit() {
  const w = state.d === 'phone' ? 812 : 1280, h = state.d === 'phone' ? 375 : 800;
  const roomy = innerWidth >= w + 40 && innerHeight >= h + 40;
  const pad = roomy ? 40 : 0;
  stage.classList.toggle('bare', !roomy);
  let s = Math.min((innerWidth - pad) / w, (innerHeight - pad) / h);
  if (state.f === '1') s = Math.min(1, s);
  else s = Math.min(s, 2);
  stage.style.setProperty('--scale', s.toFixed(4));
}
function go(s) { state.s = s; apply(); }

function initLab() {
  $('#opt-screen').innerHTML = SCREENS.map(([v, n], i) => `<button data-v="${v}">${n}<span>${i + 1}</span></button>`).join('');
  $$('#opt-screen button').forEach((b) => b.addEventListener('click', () => go(b.dataset.v)));
  for (const [id, k] of [['#opt-device', 'd'], ['#opt-time', 't'], ['#opt-fit', 'f'], ['#opt-vision', 'v']]) {
    $$(id + ' button').forEach((b) => b.addEventListener('click', () => { state[k] = b.dataset.v; apply(); }));
  }
  const lab = $('#lab');
  $('#lab-tab').addEventListener('click', () => lab.classList.toggle('open'));
  $('#lab-close').addEventListener('click', () => lab.classList.remove('open'));
  document.addEventListener('click', (e) => {
    const t = e.target.closest('[data-goto]');
    if (t && stage.contains(t)) go(t.dataset.goto);
  });
  // клавиши — физические (e.code), раскладка не важна, как в игре
  addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const c = e.code;
    if (/^Digit[1-7]$/.test(c)) go(SCREENS[+c.slice(5) - 1][0]);
    else if (c === 'KeyT') { state.d = state.d === 'phone' ? 'pc' : 'phone'; apply(); }
    else if (c === 'KeyD') { state.t = state.t === 'day' ? 'night' : 'day'; apply(); }
    else if (c === 'KeyV') { const o = ['none', 'prot', 'deut', 'trit', 'gray']; state.v = o[(o.indexOf(state.v) + 1) % o.length]; apply(); }
    else if (c === 'KeyL') lab.classList.toggle('open');
    else if (c === 'KeyM') go('map');
    else if (c === 'KeyI') go('storage');
    else if (c === 'KeyP') go('bench');
    else if (c === 'Escape') { if (lab.classList.contains('open')) lab.classList.remove('open'); else go('home'); }
  });
  addEventListener('resize', fit);
  addEventListener('hashchange', () => { readHash(); apply(); });
}

/* ---------- запуск ---------- */
$('#notify-ui').innerHTML = $('.home-ui').innerHTML;
renderInv(0);
initMap();
renderKit();
hydrateIcons();
buildBubbles();
initBench();
initLab();
readHash();
apply();
cycleToast();
setInterval(cycleToast, 3800);
setInterval(animateDots, 140);
