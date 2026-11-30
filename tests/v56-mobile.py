"""v56 QA: WebKit 390×844, касания и колесо. Месяц растворяется у краёв, шапка всегда докручивается
(отпускание, бросок с инерцией, колесо) и кнопки не видны вместе, смена тренера без скачка,
анимация упражнения без рукопожатия и дольше, второй ученик только когда это сказано. Кадры и видео — в папку screens (v56-*)."""
import sys, json, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
root = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[1])
shots = Path(sys.argv[2] if len(sys.argv) > 2 else '/workspace/tennis-coach-v1/screens'); shots.mkdir(parents=True, exist_ok=True)
OWNER = "try{localStorage.setItem('tennis_coach_device_owner','coach_ilya')}catch(e){}"
SEED = r"""() => {
  const names = ['Игорь Петров','Маша Соколова','Даня Орлов','Лиза Миронова','Артём Белов','Соня Котова','Глеб Жуков','Вера Лосева'];
  store.students = names.map((n, i) => normalizeStudent({ id: 's' + i, name: n, age: String(20 + i), level: 'Средний', hand: 'right', priority: 'Стабильность бэкхенда.' }));
  store.groups = [];
  const today = dateISO();
  const co = [{ id: 'coach_ilya', name: 'Илья' }, { id: 'coach_ilona', name: 'Илона' }];
  const mk = (id, shift, s, c, notes, summary) => normalizePlan({ id, kind: 'note', status: 'done', date: isoShift(today, -shift), time: '18:00',
    studentId: s.id, studentIds: [s.id], actualStudentIds: [s.id], groupIds: [], coaches: [co[c]], goal: notes, notes,
    sections: { ...emptySections(), main: [snapshotExercise(seedExercises[5]), snapshotExercise(seedExercises[9])] }, summary });
  store.plans = [];
  for (let i = 0; i < 12; i += 1) store.plans.push(mk('p' + i, i * 2, store.students[i % 8], i % 2, 'Кросс справа и подача с первым ударом. Закончили приёмом в центр.',
    { success: 'Стабильный кросс справа, ровнее по глубине, меньше ошибок в сетку.', difficulty: 'Второй мяч после подачи — поздно встаёт в стойку.', next: 'Подача + первый удар в угол, потом игра на счёт до 7.' }));
  persist();
}"""
fails = []
def check(ok, msg):
    print(('OK  ' if ok else 'FAIL') + ' ' + msg)
    if not ok: fails.append(msg)

def frames(pg, name, n=6, gap=60):
    for i in range(n):
        pg.screenshot(path=str(shots / f'v56-{name}-{i}.png'))
        pg.wait_for_timeout(gap)

TOUCH = """(o) => { const el = document.elementFromPoint(o.x, o.y) || document.body;
  const t = { identifier: 1, target: el, clientX: o.x, clientY: o.y, pageX: o.x, pageY: o.y + scrollY };
  const ev = new Event(o.type, { bubbles: true, cancelable: true });
  const list = o.type === 'touchend' ? [] : [t];
  Object.defineProperty(ev, 'touches', { value: list }); Object.defineProperty(ev, 'targetTouches', { value: list }); Object.defineProperty(ev, 'changedTouches', { value: [t] });
  el.dispatchEvent(ev); }"""


FRAME = """() => { const t = document.querySelector('.section-head .view-title'), a = document.querySelector('.main>.section-head .head-actions'), b = document.getElementById('mini-bar');
  const vis = (n) => { if (!n) return 0; const cs = getComputedStyle(n); if (cs.visibility === 'hidden') return 0; const r = n.getBoundingClientRect(); const bar = b.getBoundingClientRect();
    const shown = Math.max(0, r.bottom - Math.max(r.top, +cs.opacity < 1 || +getComputedStyle(b).opacity > 0.05 ? bar.bottom : 0)); return shown > 0.5 ? +cs.opacity : 0; };
  return { y: Math.round(scrollY), p: miniMetrics ? +miniMetrics.p.toFixed(3) : -1, big: vis(a), title: +getComputedStyle(t).opacity, mini: +getComputedStyle(b).opacity,
    bigBottom: a ? Math.round(a.getBoundingClientRect().bottom) : null, barBottom: Math.round(b.getBoundingClientRect().bottom) }; }"""

def watch(pg, ms, tag=None, every=34):
    out = []
    t = 0
    while t < ms:
        out.append(pg.evaluate(FRAME))
        if tag and len(out) % 3 == 1: pg.screenshot(path=str(shots / f'v56-{tag}-{len(out):02d}.png'))
        pg.wait_for_timeout(every); t += every
    return out

with sync_playwright() as p:
    browser = p.webkit.launch()
    vid = shots / 'v56-video'
    shutil.rmtree(vid, ignore_errors=True)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                              locale='ru-RU', timezone_id='Europe/Moscow', record_video_dir=str(vid), record_video_size={'width': 390, 'height': 844})
    pg = ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script(OWNER)
    pg.goto(Path(root, 'index.html').as_uri()); pg.wait_for_timeout(500)
    pg.evaluate(SEED); pg.evaluate('render()'); pg.wait_for_timeout(400)

    # 1. месяц: палец ведёт месяц, название мягко растворяется у краёв
    pg.tap('.nav-item[data-view="calendar"]'); pg.wait_for_timeout(250)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(150)
    v = pg.evaluate("(() => { const r = document.getElementById('cal-view').getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + 80 }; })()")
    mask = pg.evaluate("getComputedStyle(document.getElementById('cal-title')).webkitMaskImage || getComputedStyle(document.getElementById('cal-title')).maskImage")
    check('gradient' in (mask or ''), f'month title has a soft edge mask ({(mask or "")[:60]})')
    pg.evaluate(TOUCH, {'type': 'touchstart', 'x': v['x'], 'y': v['y']})
    for k in range(1, 8):
        pg.evaluate(TOUCH, {'type': 'touchmove', 'x': v['x'] - 22 * k, 'y': v['y'] + 1}); pg.wait_for_timeout(16)
    pg.screenshot(path=str(shots / 'v56-month-drag.png'))
    drag = pg.evaluate("""() => { const b = document.getElementById('cal-title').getBoundingClientRect(), nav = document.querySelector('.cal-nav').getBoundingClientRect();
      const tms = [...document.querySelectorAll('#cal-title .cal-tm')].map((n) => ({ t: n.textContent, op: +getComputedStyle(n).opacity, l: Math.round(n.getBoundingClientRect().left), r: Math.round(n.getBoundingClientRect().right) }));
      return { tms, boxR: Math.round(b.right), navL: Math.round(nav.left) }; }""")
    check(drag['boxR'] <= drag['navL'] and 0 < drag['tms'][1]['op'] < 1 and 0 < drag['tms'][2]['op'] < 1, f'mid-swipe: outgoing and incoming titles both partly faded, title box ends before «Сегодня»/arrows {drag}')
    pg.evaluate(TOUCH, {'type': 'touchend', 'x': v['x'] - 154, 'y': v['y'] + 1})
    for i in range(6):
        pg.screenshot(path=str(shots / f'v56-month-release-{i}.png')); pg.wait_for_timeout(50)
    pg.wait_for_timeout(400)
    after = pg.evaluate("""() => { const b = document.getElementById('cal-title').getBoundingClientRect(), nav = document.querySelector('.cal-nav').getBoundingClientRect();
      const shown = [...document.querySelectorAll('#cal-title .cal-tm')].filter((n) => +getComputedStyle(n).opacity > 0.05 && n.getBoundingClientRect().right > b.left + 2 && n.getBoundingClientRect().left < b.right - 2);
      return { n: shown.length, text: shown.map((n) => n.textContent).join('|'), boxR: Math.round(b.right), navL: Math.round(nav.left), today: !document.getElementById('cal-today').hidden }; }""")
    pg.screenshot(path=str(shots / 'v56-month-after.png'))
    check(after['n'] == 1 and after['boxR'] <= after['navL'], f'after the swipe one title, no doubled year, «Сегодня» beside it {after}')
    del after
    # стрелкой — середина перехода
    pg.tap('.cal-arrow.is-next')
    mids = []
    for i in range(8):
        mids.append(pg.evaluate("[...document.querySelectorAll('#cal-title .cal-tm')].map((n) => +(+getComputedStyle(n).opacity).toFixed(2))"))
        if i == 1: pg.screenshot(path=str(shots / 'v56-month-arrow-mid.png'))
        pg.wait_for_timeout(16)
    check(any(sum(1 for o in m_ if 0.05 < o < 0.95) >= 1 for m_ in mids), f'arrow: titles crossfade while sliding {mids[:4]}')
    pg.wait_for_timeout(500)
    pg.tap('#cal-today'); pg.wait_for_timeout(600)

    # 2. шапка «Тренировки»: отпускание на полпути, бросок с инерцией, колесо
    pg.tap('.nav-item[data-view="training"]'); pg.wait_for_timeout(250)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(250)
    m = pg.evaluate("(() => { measureMiniBar(); return { start: Math.max(0, miniMetrics.top - miniMetrics.barH - 4), h: miniMetrics.h }; })()")
    allf = []
    def drag_release(direction, base, frac, tag):
        pg.evaluate(f'window.scrollTo(0, {base})'); pg.wait_for_timeout(300)
        pg.evaluate(TOUCH, {'type': 'touchstart', 'x': 200, 'y': 520})
        for k in range(1, 7):
            pg.evaluate(TOUCH, {'type': 'touchmove', 'x': 200, 'y': 520 - direction * 6 * k})
            pg.evaluate(f'window.scrollTo(0, {base + direction * m["h"] * frac * k / 6})'); pg.wait_for_timeout(16)
        held = pg.evaluate(FRAME)
        pg.evaluate(TOUCH, {'type': 'touchend', 'x': 200, 'y': 520 - direction * 36})
        fr = watch(pg, 800, tag)
        return held, fr
    for direction, frac, tag in [(1, 0.45, 'header-release-collapse'), (-1, 0.45, 'header-release-expand'), (1, 0.8, 'header-release-late')]:
        base = m['start'] if direction > 0 else m['start'] + m['h']
        held, fr = drag_release(direction, base, frac, tag)
        allf += [held] + fr
        last = fr[-1]
        want = 1 if direction > 0 else 0
        check(0 < held['p'] < 1 and last['p'] == want, f'{tag}: released at p={held["p"]} → settles at p={last["p"]} (want {want}), y={last["y"]}')
        if want == 1: check(last['big'] == 0 and (last['bigBottom'] or 0) <= last['barBottom'] + 1, f'{tag}: big button fully gone {last}')
    # бросок: палец отпущен с разгоном, дальше страница едет по инерции и сама затихает посреди перехода
    y = float(m['start']) - 8
    pg.evaluate(f'window.scrollTo(0, {y})'); pg.wait_for_timeout(300)
    pg.evaluate(TOUCH, {'type': 'touchstart', 'x': 200, 'y': 600})
    for k in range(1, 4):
        y += m['h'] * 0.08; pg.evaluate(TOUCH, {'type': 'touchmove', 'x': 200, 'y': 600 - 20 * k}); pg.evaluate(f'window.scrollTo(0, {y})'); pg.wait_for_timeout(16)
    pg.evaluate(TOUCH, {'type': 'touchend', 'x': 200, 'y': 540})
    step = m['h'] * 0.07
    while step > 0.6:  # инерция: прокрутка продолжается и плавно гаснет без пальца
        y += step; step *= 0.8; pg.evaluate(f'window.scrollTo(0, {y})'); pg.wait_for_timeout(16)
    fr = watch(pg, 900, 'header-fling')
    allf += fr
    check(fr[-1]['p'] in (0, 1), f'after a fling with momentum the header settles fully p={fr[-1]["p"]} (stopped at y={round(y)})')
    # колесо / трекпад: настоящие события wheel (в мобильном WebKit колесо недоступно — отдельное окно той же ширины)
    c2 = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, locale='ru-RU', timezone_id='Europe/Moscow')
    p2 = c2.new_page(); p2.on('pageerror', lambda e: errs.append(str(e))); p2.add_init_script(OWNER)
    p2.goto(Path(root, 'index.html').as_uri()); p2.wait_for_timeout(500); p2.evaluate(SEED); p2.evaluate('render()'); p2.wait_for_timeout(400)
    p2.evaluate("(() => { measureMiniBar(); window.scrollTo(0, Math.max(0, miniMetrics.top - miniMetrics.barH - 4) - 6); })()"); p2.wait_for_timeout(400)
    p2.mouse.move(200, 500)
    held = p2.evaluate(FRAME)
    for _ in range(40):
        p2.mouse.wheel(0, 2); p2.wait_for_timeout(18)
        held = p2.evaluate(FRAME)
        if held['p'] > 0.3: break
    fr = watch(p2, 900, 'header-wheel')
    allf += [held] + fr
    check(0 < held['p'] < 1 and fr[-1]['p'] in (0, 1), f'wheel scroll that stops mid-way (p={held["p"]}) settles p={fr[-1]["p"]} y={fr[-1]["y"]}')
    c2.close()
    both = [f for f in allf if f['big'] > 0.05 and f['mini'] > 0.05]
    check(not both, f'big and small button never visible together ({len(allf)} frames, {len(both)} bad) {both[:2]}')

    # 3. фильтр тренера: без пустого списка и без скачка высоты, крупная кнопка на месте
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(400)
    seg = pg.locator('.coach-seg.is-filter')
    seg.scroll_into_view_if_needed(); pg.wait_for_timeout(300)
    pg.evaluate('window.scrollTo(0, 0)'); pg.wait_for_timeout(400)
    LIST = """() => { const b = document.getElementById('sess-list'); const r = b.getBoundingClientRect();
      const fresh = [...b.children].filter((n) => !n.classList.contains('sess-ghost')), g = b.querySelector('.sess-ghost');
      const op = (n) => n ? +getComputedStyle(n).opacity : 0;
      return { h: Math.round(r.height), n: fresh.length, newOp: fresh.length ? op(fresh[0]) : 0, ghostOp: op(g), big: +getComputedStyle(document.querySelector('.main>.section-head .head-actions')).opacity, y: Math.round(scrollY) }; }"""
    REC = "(() => { window.__fr = []; const L = (" + LIST + "); const t0 = performance.now(); const f = () => { window.__fr.push({ ...L(), t: performance.now() }); if (performance.now() - t0 < 520) requestAnimationFrame(f); }; requestAnimationFrame(f); })()"
    for name in ('Илья', 'Илона', 'Все'):
        pg.evaluate(REC)
        pg.locator('.coach-seg.is-filter .coach-opt', has_text=name).tap()
        pg.wait_for_timeout(650)
        fr = pg.evaluate('window.__fr')
        # шаг высоты на кадр 60 Гц
        jumps = [round(abs(fr[i + 1]['h'] - fr[i]['h']) * 16.7 / max(1, fr[i + 1]['t'] - fr[i]['t'])) for i in range(len(fr) - 1)]
        empty = [f for f in fr if f['newOp'] + f['ghostOp'] < 0.6]
        check(not empty and max(jumps) < 90, f'coach «{name}»: crossfade, no empty moment, height changes smoothly (h {fr[0]["h"]}→{fr[-1]["h"]}, {len(fr)} frames, max step {max(jumps)}px, steps {jumps[:8]}, empty {len(empty)})')
        check(fr[-1]['big'] == 1, f'coach «{name}»: «Записать занятие» still shown at the top {fr[-1]}')
    for name in ('Илона', 'Все'):  # кадры середины перехода — отдельным проходом, чтобы съёмка не мешала замеру
        pg.locator('.coach-seg.is-filter .coach-opt', has_text=name).tap()
        for i in range(4):
            pg.screenshot(path=str(shots / f'v56-coach-{name}-{i}.png')); pg.wait_for_timeout(20)
        pg.wait_for_timeout(500)
    pg.screenshot(path=str(shots / 'v56-coach-after.png'))

    # 4–5. анимация упражнения: без рукопожатия, дольше; второй ученик только когда сказано
    INST = "[...animInsts].find(x=>x.el.isConnected && x.el.closest('#overlay'))"
    RUN = f"""() => {{ const i = {INST}; if (!i || !i.run) return null; const r = i.run;
      const kids = r.cast.filter((t) => t.c.role !== 'coach').length, coach = r.cast.some((t) => t.c.role === 'coach');
      const shake = r.cast.some((t) => t.ev.some((e) => e.type === 'shake'));
      const reps = r.hits.filter((h) => r.tracks[h.by] && r.tracks[h.by].c.role !== 'coach').length;
      return {{ kids, coach, shake, reps, hits: r.hits.length, drill: Math.round((r.tBench - r.tDrill) / 100) / 10, first: Math.round(r.tDrill), phase: i.phase }}; }}"""
    def show(eid, tag, wait=1200):
        pg.evaluate(f"closeModal()"); pg.wait_for_timeout(500)
        pg.evaluate(f"openExercise('{eid}', {{ source: 'library' }})"); pg.wait_for_timeout(900)
        pg.evaluate("(() => { const c = document.querySelector('#overlay .court-anim'); if (c) c.scrollIntoView({ block: 'center' }); })()"); pg.wait_for_timeout(wait)
        pg.screenshot(path=str(shots / f'v56-anim-{tag}.png'))
        return pg.evaluate(RUN)
    stock = show('rz03', 'stock-rz03')
    check(stock and not stock['shake'] and stock['first'] == 0 and stock['reps'] >= 5, f'stock drill: no handshake, starts on positions, longer drill {stock}')
    pg.evaluate("(() => { store.exerciseOverrides = store.exerciseOverrides || {}; store.exerciseOverrides.rz03 = { ...(store.exerciseOverrides.rz03 || {}), brief: 'Ученик играет кроссом справа, тренер отвечает в ту же диагональ.' }; persist(); })()")
    ed = show('rz03', 'edited-rz03')
    check(ed and ed['coach'] and ed['kids'] == 1 and not ed['shake'], f'edited builtin (stock setup says «в группе — ученики в парах»): coach + one student {ed}')
    pg.wait_for_timeout(2500); pg.screenshot(path=str(shots / 'v56-anim-edited-rz03-later.png'))
    pg.evaluate("(() => { store.exerciseOverrides.rz03 = { ...store.exerciseOverrides.rz03, brief: 'Ученики в парах играют кросс друг с другом с задней линии.', setup: 'Двое учеников у задних линий друг напротив друга.' }; persist(); })()")
    pair = show('rz03', 'edited-pairs')
    check(pair and pair['kids'] == 2, f'description says «в парах … друг с другом»: two students {pair}')
    own = pg.evaluate("""() => { const e = { id: 'own_v56', title: 'Кросс справа', brief: 'Ученик играет форхенд кроссом, тренер отвечает.', setup: 'Ученик у задней линии справа.', steps: '1. Форхенд кроссом.\\n2. Возврат в центр.', format: 'С тренером', stage: 'live', level: 'Любой', minutes: 8, players: '1', stroke: 'Форхенд' };
      store.customExercises.push(e); persist(); return e.id; }""")
    mine = show(own, 'own')
    check(mine and mine['coach'] and mine['kids'] == 1 and not mine['shake'], f'own new exercise: coach + one student, no handshake {mine}')
    # тап = повтор, тоже без рукопожатия
    pg.evaluate(f"(() => {{ const i = {INST}; i.t = i.runT0 + i.run.tEnd + 50; }})()"); pg.wait_for_timeout(400)
    pg.click('#overlay .court-anim'); pg.wait_for_timeout(300)
    rp = pg.evaluate(RUN)
    check(rp and rp['phase'] == 'run' and not rp['shake'], f'tap replays without handshake {rp}')
    pg.evaluate("(() => { delete store.exerciseOverrides.rz03; store.customExercises = store.customExercises.filter((e) => e.id !== 'own_v56'); persist(); closeModal(); })()")
    pg.wait_for_timeout(500)

    check(not errs, f'no page errors {errs}')
    ctx.close()
    vids = sorted(vid.glob('*.webm'))
    if vids:
        vids[-1].rename(shots / 'v56-walkthrough.webm')
    shutil.rmtree(vid, ignore_errors=True)
    browser.close()
print('FAILS:', len(fails))
sys.exit(1 if fails else 0)
