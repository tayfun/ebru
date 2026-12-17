#!/usr/bin/env python3
"""likeness.py: tools for a fast render -> judge -> iterate loop on a painting drawn by a web page.

Subcommands: render, variants, crop, sheet, metrics, prompt, record, note, status.  See SKILL.md beside this file."""
import argparse, base64, json, os, random, statistics, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.abspath(__file__)

# ---------------------------------------------------------------- render
INIT = """window.__q=[];window.requestAnimationFrame=f=>{window.__q.push(f);return 0};window.__t=1000;
window.__pump=n=>{for(let i=0;i<n;i++){const q=window.__q;window.__q=[];window.__t+=33.34;for(const f of q)f(window.__t);}}"""
# fast path: nothing is drawn while the replay runs, and a pause is cut short once the water is still and no drop is spreading
RUN = """window.__fast=(on)=>{ if(on){ window.__keep={render,waveStep,drawPaintGL,drawPaint,uploadPaint}; render=()=>{}; waveStep=()=>{}; drawPaintGL=()=>true; drawPaint=()=>{}; uploadPaint=()=>{}; }
  else if(window.__keep){ ({render,waveStep,drawPaintGL,drawPaint,uploadPaint}=window.__keep); window.__keep=null; paintDirty=true; if(typeof restDirty!=='undefined') restDirty=true; } };
window.__run=(ms,skip)=>{ const t0=performance.now(); let n=0; if(window.__g0===undefined) window.__g0=null;
  while(replay && performance.now()-t0<ms){ if(skip && !replay.pts && !replay.settle && replay.wait>0 && !fluidActive && !growing.length && !script.length) replay.wait=0;
    if(window.__g0===null && replay.i>=0) window.__g0=performance.now(); __pump(1); n++; }
  return {done:!replay,n,i:replay?replay.i:-1,steps:replay?replay.d.steps.length:0}; }"""

def render_one(a):
    from playwright.sync_api import sync_playwright
    t00 = time.time()
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome', headless=True, args=['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=gl-egl'])
        pg = b.new_page(viewport={'width': a.vw, 'height': a.vh}, device_scale_factor=a.dsf)
        logs = []
        pg.on('pageerror', lambda e: logs.append('ERR ' + str(e)))
        pg.add_init_script(INIT)
        pg.goto('file://' + os.path.abspath(a.html))
        pg.evaluate('__pump(5)'); pg.evaluate(RUN)
        if a.pre: pg.evaluate(open(a.pre).read())
        if a.part:        # a part on its own: the expression gives the steps of a throwaway replay
            pg.evaluate("REPLAYS.push({name:'__part',about:'',palette:%d,seed:%d,ground:%s,steps:(%s)})" % (a.palette, a.seed, 'true' if a.ground else 'false', a.part))
            name = '__part'
        else: name = a.replay
        idx = pg.evaluate('REPLAYS.findIndex(d=>d.name===%s)' % json.dumps(name))
        if idx < 0: sys.exit('no replay named ' + name)
        fast = not a.faithful
        t0 = time.time(); pg.evaluate('__fast(%s); startReplay(%d); __pump(2)' % ('true' if fast else 'false', idx))
        frames = 0; done = False
        while not done and time.time() - t0 < a.timeout:
            r = pg.evaluate('__run(1500,%s)' % ('true' if fast else 'false')); frames += r['n']; done = r['done']
        tsim = time.time() - t0
        pg.evaluate('__fast(false); __pump(%d)' % (3 if fast else 90))
        data = pg.evaluate("(()=>{render(0,0);return view.toDataURL('image/png')})()")
        info = pg.evaluate("({W,H,polys:polys.length,verts:totalVerts,ground:null,probe:(typeof __probe!=='undefined'?__probe:null)})")
        s = 0.9 * min(info['W'] / 1000, info['H'] / 620)
        b.close()
    open(a.out, 'wb').write(base64.b64decode(data.split(',')[1]))
    if a.sheetbox:    # crop given on the replay's virtual 1000 x 620 sheet
        from PIL import Image
        x0, y0, x1, y1 = [float(v) for v in a.sheetbox.split(',')]
        mp = lambda x, y: ((info['W'] / 2 + (x - 500) * s) * a.dsf, (info['H'] / 2 + (y - 310) * s) * a.dsf)
        (X0, Y0), (X1, Y1) = mp(x0, y0), mp(x1, y1)
        Image.open(a.out).crop((int(X0), int(Y0), int(X1), int(Y1))).save(a.out)
    if a.fit or a.trim: fit(a.out, a.out, a.fit, a.trim)
    print(json.dumps({'out': a.out, 'ok': done, 'frames': frames, 'sim_s': round(tsim, 1), 'total_s': round(time.time() - t00, 1), 'polys': info['polys'], 'errors': logs[:5], **({'probe': info['probe']} if info.get('probe') is not None else {})}), flush=True)
    return 0 if done and not logs else 1

def fit(src, dst, ref=None, trim=0.0, box=None):
    """trim a paper border (fraction of height, top and bottom), crop the middle to the reference's aspect, then an optional fractional box"""
    from PIL import Image
    im = Image.open(src).convert('RGB'); w, h = im.size; m = int(h * trim); im = im.crop((0, m, w, h - m)); w, h = im.size
    if ref:
        rw, rh = Image.open(ref).size; cw = min(w, int(h * rw / rh)); ch = min(h, int(cw * rh / rw))
        im = im.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)); w, h = im.size
    if box:
        x0, y0, x1, y1 = [float(v) for v in box.split(',')]; im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    im.save(dst)

# ---------------------------------------------------------------- variants (a tournament round)
def variants(a):
    spec = json.load(open(a.spec)); os.makedirs(a.run, exist_ok=True); base = open(a.html).read(); jobs = []
    for name, v in spec.items():
        src = base
        for old, new in v.get('patch', []):
            if src.count(old) != 1: sys.exit('variant %s: patch anchor found %d times, wanted 1: %r' % (name, src.count(old), old[:70]))
            src = src.replace(old, new)
        html = os.path.join(a.run, name + '.html'); open(html, 'w').write(src)
        out = os.path.join(a.run, name + '.png')
        cmd = [sys.executable, HERE, 'render', '--html', html, '--out', out, '--dsf', str(a.dsf), '--vw', str(a.vw), '--vh', str(a.vh), '--trim', str(a.trim), '--palette', str(a.palette), '--seed', str(a.seed), '--timeout', str(a.timeout)]
        for k in ('replay', 'part', 'fit', 'sheetbox'):
            val = v.get(k, getattr(a, k))
            if val: cmd += ['--' + k, val]
        pre = v.get('pre', a.pre)
        if pre: cmd += ['--pre', pre]
        if a.ground: cmd.append('--ground')
        if a.faithful: cmd.append('--faithful')
        jobs.append((name, cmd))
    t0 = time.time()
    def go(j):
        r = subprocess.run(j[1], capture_output=True, text=True); return j[0], r.returncode, (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1]
    with ThreadPoolExecutor(a.jobs) as ex:
        for name, rc, line in ex.map(go, jobs): print(name, 'ok' if rc == 0 else 'FAILED', line, flush=True)
    print('round rendered in %.1fs' % (time.time() - t0))

# ---------------------------------------------------------------- sheet: reference and candidates side by side, candidates in shuffled order
def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    names = list(a.cands); order = names[:]
    if not a.keep_order: random.Random(a.shuffle).shuffle(order)
    labels = [chr(65 + i) for i in range(len(order))]; H = a.height; pad = 14; top = 46
    ims = [('REF', Image.open(a.ref).convert('RGB'))] + [(l, Image.open(n).convert('RGB')) for l, n in zip(labels, order)]
    if a.box:
        x0, y0, x1, y1 = [float(v) for v in a.box.split(',')]
        ims = [(l, im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))) for l, im in ims]
    ims = [(l, im.resize((max(1, round(im.width * H / im.height)), H), Image.LANCZOS)) for l, im in ims]
    W = sum(im.width for _, im in ims) + pad * (len(ims) + 1); out = Image.new('RGB', (W, H + top + pad), 'white'); d = ImageDraw.Draw(out); x = pad
    try: font = ImageFont.load_default(size=30)
    except TypeError: font = ImageFont.load_default()
    for l, im in ims: out.paste(im, (x, top)); d.text((x + 4, 6), l, fill='black', font=font); x += im.width + pad
    out.save(a.out); mp = dict(zip(labels, order)); json.dump(mp, open(a.out + '.json', 'w'), indent=1)
    print(json.dumps({'sheet': a.out, 'map': mp}))

# ---------------------------------------------------------------- metrics: what can be measured without a judge
def metrics(a):
    import numpy as np
    from PIL import Image
    def lab(path, size):
        im = Image.open(path).convert('RGB').resize(size, Image.LANCZOS); c = np.asarray(im, float) / 255
        c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
        xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1, 1.089])
        f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
        return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
    rw, rh = Image.open(a.ref).size; size = (256, round(256 * rh / rw)); R = lab(a.ref, size); h, w = R.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]; ring = (xx < w * .1) | (xx > w * .9) | (yy < h * .08) | (yy > h * .92)
    def parts(L):
        bg = np.median(L[ring], 0); de = np.linalg.norm(L - bg, axis=-1); fg = de > max(a.min_de, np.percentile(de[ring], 99) * 1.5)
        gy, gx = np.gradient(L[..., 0]); ys, xs = np.nonzero(fg)
        box = [xs.min() / w, ys.min() / h, xs.max() / w, ys.max() / h] if len(xs) else [0, 0, 0, 0]
        return dict(bg=bg, fg=fg, contrast=L[..., 0][ring].std(), detail=np.hypot(gx, gy)[ring].mean(), area=fg.mean(), box=box)
    P = parts(R); pts = R[P['fg']]; k = min(a.k, max(1, len(pts)))
    cen = [pts[np.argmin(np.linalg.norm(pts - np.median(pts, 0), axis=1))]]          # k-means on the reference's subject colours, farthest-point start
    for _ in range(k - 1): cen.append(pts[np.argmax(np.min([np.linalg.norm(pts - c, axis=1) for c in cen], 0))])
    cen = np.array(cen)
    for _ in range(12):
        lab_ = np.argmin(np.linalg.norm(pts[:, None] - cen[None], axis=2), 1); cen = np.array([pts[lab_ == i].mean(0) if (lab_ == i).any() else cen[i] for i in range(k)])
    def clusters(L, fg):
        l = np.argmin(np.linalg.norm(L[:, :, None] - cen[None, None], axis=3), 2); out = []
        for i in range(k):
            m = fg & (l == i); ys, xs = np.nonzero(m)
            out.append(dict(area=m.mean(), cx=xs.mean() / w if len(xs) else -1, cy=ys.mean() / h if len(xs) else -1, col=np.median(L[m], 0) if len(xs) else np.zeros(3)))
        return out
    RC = clusters(R, P['fg']); res = []
    def rgb(c):
        fy = (c[0] + 16) / 116; f = np.array([fy + c[1] / 500, fy, fy - c[2] / 200]); xyz = np.where(f ** 3 > 0.008856, f ** 3, (f - 16 / 116) / 7.787) * np.array([0.9505, 1, 1.089])
        l = xyz @ np.array([[3.2406, -0.9689, 0.0557], [-1.5372, 1.8758, -0.2040], [-0.4986, 0.0415, 1.0570]]); l = np.clip(l, 0, 1)
        return '#%02x%02x%02x' % tuple(int(round(255 * v)) for v in np.where(l > 0.0031308, 1.055 * l ** (1 / 2.4) - 0.055, 12.92 * l))
    for cand in a.cands:
        C = lab(cand, size); Q = parts(C); CC = clusters(C, Q['fg']); iou = (P['fg'] & Q['fg']).sum() / max(1, (P['fg'] | Q['fg']).sum())
        rows = [('ground colour dE', 0, np.linalg.norm(P['bg'] - Q['bg']), rgb(P['bg']) + ' -> ' + rgb(Q['bg'])),
                ('ground contrast (L std)', P['contrast'], Q['contrast'], ''), ('ground fine detail', P['detail'], Q['detail'], ''),
                ('subject area %', 100 * P['area'], 100 * Q['area'], ''), ('subject overlap IoU', 1, iou, ''),
                ('subject box', 0, max(abs(p - q) for p, q in zip(P['box'], Q['box'])), ' '.join('%.2f' % v for v in P['box']) + ' -> ' + ' '.join('%.2f' % v for v in Q['box']))]
        for i, (r, c) in enumerate(zip(RC, CC)):
            rows.append(('colour %d %s area %%' % (i, rgb(r['col'])), 100 * r['area'], 100 * c['area'], 'dE %.0f (%s), centre moved %.2f' % (np.linalg.norm(r['col'] - c['col']), rgb(c['col']), np.hypot(r['cx'] - c['cx'], r['cy'] - c['cy']))))
        print('== ' + cand); [print('  %-30s ref %7.2f  cand %7.2f  %s' % r) for r in rows]
        res.append({'cand': cand, 'iou': round(float(iou), 3), 'ground_dE': round(float(rows[0][2]), 1)})
    print(json.dumps(res))

# ---------------------------------------------------------------- judge prompt, record, stop rule
PROMPTS = {
 'pair': "Which candidate is closer to the reference at a glance, A or B? Decide on overall likeness, not on rendering polish.",
 'rank': "Rank the candidates from closest to the reference to furthest.",
 'score': "Score candidate A's likeness to the reference from 0 to 10 (5 = same subject and layout but clearly a different picture, 7.5 = a viewer would take it for a copy made in another medium, 9 = hard to tell apart).",
}
ENDS = {'pair': 'WINNER: A or WINNER: B', 'rank': 'RANK: letters closest first, comma separated, e.g. RANK: C,A,B', 'score': 'SCORE: a number with one decimal'}
def prompt(a):
    out = ["You are judging how closely computer-made candidates resemble a reference picture.", "Open this image: " + os.path.abspath(a.sheet), "It shows the reference on the left, labelled REF, then the candidates, labelled with letters. Ignore any signature, paper edge or label.", PROMPTS[a.mode]]
    if a.focus: out.append("Judge only this aspect: " + a.focus + ".")
    led = os.path.join(a.run, 'ledger.md') if a.run else None
    if led and os.path.exists(led): out.append("These points are already settled. Do not raise them again and do not count them against a candidate:\n" + open(led).read().strip())
    out.append("Then give at most three differences that separate the best candidate from the reference, most important first, each one specific and checkable (where, what, by how much).")
    out.append("End with exactly one line in this form: " + ENDS[a.mode]); print('\n\n'.join(out))

def record(a):
    os.makedirs(a.run, exist_ok=True); path = os.path.join(a.run, 'rounds.jsonl'); rounds = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    e = {'round': len(rounds) + 1, 'champion': a.champion, 'challengers': a.challengers, 'winner': a.winner, 'scores': a.scores, 'note': a.note}
    open(path, 'a').write(json.dumps(e) + '\n'); status(a)
def note(a):
    os.makedirs(a.run, exist_ok=True); open(os.path.join(a.run, 'ledger.md'), 'a').write('- ' + a.text.strip() + '\n'); print(open(os.path.join(a.run, 'ledger.md')).read())
def status(a):
    path = os.path.join(a.run, 'rounds.jsonl'); rounds = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    if not rounds: return print('no rounds yet')
    held = 0
    for e in reversed(rounds):
        if e['winner'] == e['champion']: held += 1
        else: break
    for e in rounds: print('round %d: %s vs %s -> %s%s' % (e['round'], e['champion'], ','.join(e['challengers']), e['winner'], ('  median score %.1f of %s' % (statistics.median(e['scores']), e['scores'])) if e['scores'] else ''))
    print('champion: %s, unbeaten for %d round(s)' % (rounds[-1]['winner'], held))
    if held >= a.patience: print('STOP: no challenger has beaten the champion in %d rounds. Report the plateau and its likely cause instead of iterating.' % held)

def main():
    ap = argparse.ArgumentParser(description=__doc__); sub = ap.add_subparsers(dest='cmd', required=True)
    def common(p):
        p.add_argument('--html', required=True); p.add_argument('--replay'); p.add_argument('--part', help='JS expression giving the steps of one part, drawn alone'); p.add_argument('--palette', type=int, default=0); p.add_argument('--seed', type=int, default=1)
        p.add_argument('--ground', action='store_true', help='lay the ground under a --part'); p.add_argument('--pre', help='JS file evaluated before the replay starts'); p.add_argument('--dsf', type=int, default=1); p.add_argument('--vw', type=int, default=1400); p.add_argument('--vh', type=int, default=900)
        p.add_argument('--faithful', action='store_true', help='real pacing and drawing: slow, for the last check'); p.add_argument('--trim', type=float, default=0.0); p.add_argument('--fit', help='reference image whose aspect to crop to'); p.add_argument('--sheetbox', help='x0,y0,x1,y1 on the 1000x620 sheet'); p.add_argument('--timeout', type=int, default=540)
    p = sub.add_parser('render'); common(p); p.add_argument('--out', required=True); p.set_defaults(f=lambda a: sys.exit(render_one(a)))
    p = sub.add_parser('variants'); common(p); p.add_argument('--spec', required=True); p.add_argument('--run', required=True); p.add_argument('--jobs', type=int, default=4); p.set_defaults(f=variants)
    p = sub.add_parser('crop'); p.add_argument('src'); p.add_argument('dst'); p.add_argument('--fit'); p.add_argument('--trim', type=float, default=0.0); p.add_argument('--box'); p.set_defaults(f=lambda a: fit(a.src, a.dst, a.fit, a.trim, a.box))
    p = sub.add_parser('sheet'); p.add_argument('--ref', required=True); p.add_argument('--out', required=True); p.add_argument('--box'); p.add_argument('--height', type=int, default=900); p.add_argument('--shuffle', type=int, default=None); p.add_argument('--keep-order', action='store_true'); p.add_argument('cands', nargs='+'); p.set_defaults(f=sheet)
    p = sub.add_parser('metrics'); p.add_argument('--ref', required=True); p.add_argument('--k', type=int, default=5); p.add_argument('--min-de', type=float, default=22, help='how far from the ground colour a pixel must be to count as subject'); p.add_argument('cands', nargs='+'); p.set_defaults(f=metrics)
    p = sub.add_parser('prompt'); p.add_argument('--mode', choices=list(PROMPTS), required=True); p.add_argument('--sheet', required=True); p.add_argument('--run'); p.add_argument('--focus'); p.set_defaults(f=prompt)
    p = sub.add_parser('record'); p.add_argument('--run', required=True); p.add_argument('--champion', required=True); p.add_argument('--challengers', nargs='*', default=[]); p.add_argument('--winner', required=True); p.add_argument('--scores', nargs='*', type=float, default=[]); p.add_argument('--note', default=''); p.add_argument('--patience', type=int, default=3); p.set_defaults(f=record)
    p = sub.add_parser('note'); p.add_argument('--run', required=True); p.add_argument('text'); p.set_defaults(f=note)
    p = sub.add_parser('status'); p.add_argument('--run', required=True); p.add_argument('--patience', type=int, default=3); p.set_defaults(f=status)
    a = ap.parse_args(); a.f(a)
main()
