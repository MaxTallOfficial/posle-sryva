// Код, который исполняется внутри песочницы до кода мода.
// Убирает недетерминированное (Math.random, eval), даёт `mod.on` и собирает `api` для каждого вызова.
// Хост знает только три функции: __hooks (список крючков), __call (вызов крючка) и __rng (зерно убежища снаружи).
export const PRELUDE = String.raw`
'use strict';
(function () {
  const G = globalThis;
  const parse = JSON.parse, str = JSON.stringify, keys = Object.keys;
  const fix = (name, value) => Object.defineProperty(G, name, { value, writable: false, configurable: false, enumerable: false });
  const rng = G.__rng;
  delete G.__rng;
  const nope = (what) => function () { throw new Error(what + ' запрещено в моде: случайность — api.random()'); };
  Object.defineProperty(Math, 'random', { value: nope('Math.random'), writable: false, configurable: false });
  delete G.eval;
  const hooks = Object.create(null);
  const HOOK = /^(before|after|action):[\w.:\-]{1,48}$/;
  const mod = Object.freeze({
    on(name, fn) {
      if (typeof name !== 'string' || !HOOK.test(name)) throw new Error('крючок «' + String(name) + '»: ждём before:/after:/action:<имя>');
      if (typeof fn !== 'function') throw new Error('крючок «' + name + '»: нужна функция');
      if (hooks[name]) throw new Error('крючок «' + name + '» уже есть');
      hooks[name] = fn;
    },
  });
  const isId = (k) => typeof k === 'string' && k.length > 0 && k.length <= 48 && /^[\w.:\-]+$/.test(k);
  const isN = (n) => Number.isSafeInteger(n) && n > 0;
  function makeApi(st) {
    const storage = Object.freeze({
      count(k) { return isId(k) ? (st.storage[k] || 0) : 0; },
      add(k, n) {
        if (!isId(k) || !isN(n)) throw new Error('storage.add: нужен ключ и целое > 0');
        st.storage[k] = (st.storage[k] || 0) + n;
      },
      take(k, n) {
        if (!isId(k) || !isN(n)) throw new Error('storage.take: нужен ключ и целое > 0');
        const have = st.storage[k] || 0;
        if (have < n) return false;
        if (have === n) delete st.storage[k]; else st.storage[k] = have - n;
        return true;
      },
    });
    const credits = Object.freeze({
      get() { return st.credits; },
      add(n) { if (!isN(n)) throw new Error('credits.add: целое > 0'); st.credits += n; },
      take(n) { if (!isN(n)) throw new Error('credits.take: целое > 0'); if (st.credits < n) return false; st.credits -= n; return true; },
    });
    const marks = Object.freeze({
      get(k) { return isId(k) ? st.marks[k] : undefined; },
      set(k, v) {
        if (!isId(k)) throw new Error('marks.set: плохой ключ');
        if (v === undefined || v === null) { delete st.marks[k]; return; }
        if (!['number', 'string', 'boolean'].includes(typeof v)) throw new Error('marks.set: число, строка или да/нет');
        st.marks[k] = v;
      },
    });
    return Object.freeze({
      storage, credits, marks,
      get data() { return st.data; },
      set data(v) { st.data = v; },
      random() { return rng(); },
    });
  }
  fix('mod', mod);
  fix('__hooks', function () { return keys(hooks).join('\n'); });
  fix('__call', function (name, evJson, stJson) {
    const fn = hooks[name];
    if (!fn) return str({ none: true });
    const ev = parse(evJson);
    const st = parse(stJson);
    const out = fn(ev, makeApi(st));
    const res = { st, ev };
    if (out && typeof out === 'object' && typeof out.cancel === 'string') res.cancel = out.cancel;
    return str(res);
  });
})();
`
