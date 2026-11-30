// v56: месяц растворяется у краёв, шапка докручивается до конца, смена тренера без скачка,
// анимация упражнения без рукопожатия и дольше, второй ученик — только когда это сказано в описании.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('path');
const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
const sw = fs.readFileSync(path.join(__dirname, '../sw.js'), 'utf8');
const script = html.split('<script>')[1].split('</script>')[0].split('\nrestoreDraft();')[0];

function app() {
  const storage = new Map();
  const node = { addEventListener() {} };
  const context = vm.createContext({
    window: node, document: { ...node, getElementById: () => node, querySelectorAll: () => [], querySelector: () => null }, navigator: {},
    confirm: () => true, clearTimeout() {},
    localStorage: { getItem: (k) => storage.get(k) ?? null, setItem: (k, v) => storage.set(k, v), removeItem: (k) => storage.delete(k) }
  });
  const run = (code) => vm.runInContext(code, context);
  run(script);
  return { run, read: (code) => JSON.parse(run('JSON.stringify(' + code + ')')) };
}
const a = app();
const cast = (e) => a.read(`(() => { const ch = choreoFallback(${JSON.stringify(e)}); return ch ? ch.cast.map((c) => c.role) : null; })()`);

test('v56: version bump', () => {
  assert.match(sw, /VERSION = 'v56-20261130'/);
  assert.match(html, /sw\.js\?v=56/);
});

test('v56: month title dissolves at the edges and titles crossfade while sliding', () => {
  assert.match(html, /\.cal-head \.cal-title\{[^}]*mask-image:linear-gradient\(90deg,transparent 0,#000 14px/);
  const body = html.slice(html.indexOf('function calTitleMove'), html.indexOf('function calData'));
  assert.match(body, /m\.style\.opacity = clip\(1 - off \/ 0\.7, 0, 1\)/);
  assert.match(html, /<span class="cal-tm"\$\{d \? ' aria-hidden="true" style="opacity:0"' : ''\}>/);
});

test('v56: the header range covers the big button, it fades out before the small one shows, the snap always finishes', () => {
  const m = html.slice(html.indexOf('function measureMiniBar'), html.indexOf("window.addEventListener('resize', () => requestAnimationFrame(measureMiniBar));"));
  assert.match(m, /h: Math\.max\(r\.height, hb - r\.top \+ 4\)/);
  assert.match(m, /const a = reduceMotion\(\) \? \(p >= 0\.9 \? 0 : 1\) : clip\(1 - p \* 2, 0, 1\)/);
  assert.match(m, /clip\(\(p - 0\.5\) \/ 0\.5, 0, 1\)/);
  assert.match(m, /addEventListener\('scrollend'/);
  assert.match(m, /if \(end > maxY \+ 1\) return start;/);
  assert.match(m, /MINI\.t = setTimeout\(miniSnap, 580\)/);
});

test('v56: coach filter swaps the list with a crossfade and a smooth height change', () => {
  const sw2 = html.slice(html.indexOf('function sessListSwap'), html.indexOf('/* v20: тихое пустое состояние */'));
  assert.match(sw2, /duration: 350, easing: FOLD_EASE/);
  assert.match(sw2, /\{ height: h0 \+ 'px' \}, \{ height: h1 \+ 'px' \}/);
  assert.match(html, /updateSessList\(\{ swap: true \}\);\n\}/);
  assert.match(html, /case 'sess-filter': sessFilter = t\.value \|\| ''; updateSessList\(\{ swap: true \}\); break;/);
});

test('v56: group remarks in brackets do not add a second student; a pair drill does', () => {
  assert.deepEqual(a.read(`animWhoText({ setup: 'Тренер и ученик (в группе — ученики в парах) у линий подачи.' }).replace(/\\s+/g, ' ').trim()`), 'тренер и ученик у линий подачи.');
  // все стандартные упражнения с такой пометкой после правки описания: тренер и один ученик
  const ids = a.read(`seedExercises.filter((e) => /\\((в группе|в парах)/.test(e.setup || '')).map((e) => e.id)`);
  assert.ok(ids.length >= 10);
  for (const id of ids) {
    const roles = a.read(`(() => { const e = { ...seedExercises.find((x) => x.id === '${id}') }; e.brief += ' Изменено.'; const ch = choreoFallback(e); return ch ? ch.cast.map((c) => c.role) : null; })()`);
    if (!roles) continue;
    assert.equal(roles.filter((r) => r !== 'coach').length, 1, id + ': ' + roles);
    assert.ok(roles.includes('coach'), id + ': тренер на корте');
  }
  // «В группе — по очереди» и «если учеников двое…» — тоже не пара
  assert.deepEqual(cast({ id: 'x1', title: 'Выход к сетке', brief: 'Серия с корзины: подход, удар с лёта, смэш. В группе — по очереди.', setup: 'Тренер с корзиной, ученик на задней линии.', steps: '1. Подход по линии.', format: '' }).sort(), ['coach', 'player']);
  // своё упражнение без слов о паре — тренер и один ученик
  assert.deepEqual(cast({ id: 'x2', title: 'Кросс справа', brief: 'Ученик играет форхенд кроссом.', setup: '', steps: '', format: '' }).sort(), ['coach', 'player']);
  // прямо сказано: в парах, друг с другом — два ученика
  assert.deepEqual(cast({ id: 'x3', title: 'Рали', brief: 'Ученики в парах играют кросс друг с другом.', setup: '', steps: '', format: '' }), ['player', 'player']);
  assert.equal(cast({ id: 'x4', title: 'Рали', brief: 'Тренер набрасывает, двое учеников играют кросс по очереди.', setup: '', steps: '', format: '' }).filter((r) => r !== 'coach').length, 2);
});

test('v56: no handshake — the scene starts on positions; the drill runs longer before the bench', () => {
  const r = a.read(`seedExercises.map((e) => { const ch = { ...DRILL_CHOREO[e.id] }; ch.court = ch.court || courtKind(e);
    const run = animCompile(ch, false, 'intro', {}), one = animCompile(ch, false, 'intro', { loops: 1 });
    return { id: e.id, shake: run.cast.some((t) => t.ev.some((v) => v.type === 'shake')), atStart: run.cast.every((t) => animDist(animTrackPos(t, 0).p, t.start) < 0.01),
      drill: (run.tBench - run.tDrill) / 1000, one: (one.tBench - one.tDrill) / 1000, loops: animDrillLoops(ch) }; })`);
  for (const x of r) {
    assert.equal(x.shake, false, x.id + ': рукопожатие');
    assert.ok(x.atStart, x.id + ': начинается не с позиций');
    if (x.one < 13) assert.ok(x.loops >= 2 && x.drill > x.one * 1.8, x.id + ': короткая серия не повторена ' + JSON.stringify(x));
  }
  const med = r.map((x) => x.drill).sort((p, q) => p - q)[Math.floor(r.length / 2)];
  assert.ok(med >= 15 && med <= 26, 'медиана длины упражнения ' + med);
  // своё упражнение: заметно больше повторов, чем раньше (было 3)
  const own = a.read(`(() => { const ch = choreoFallback({ id: 'x5', title: 'Кросс справа', brief: 'Ученик играет форхенд кроссом, тренер отвечает.', setup: '', steps: '', format: '' }); ch.court = 'full';
    const run = animCompile(ch, false, 'intro', {}); return run.ball.filter((b) => b.k === 'arc' && (b.a[1] - NET_Y) * (b.b[1] - NET_Y) < 0).length; })()`);
  assert.ok(own >= 10, 'перелётов через сетку ' + own);
});
