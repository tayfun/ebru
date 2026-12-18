// --pre file for likeness.py render: records every needle stroke, so a replay can be checked for needling that does nothing.
// The render's JSON then carries "probe": one entry per replay step that moves the needle, keyed by step, with its reach R, length,
// move (the furthest any of the picture's paint moved in one frame), idle (how many px of the stroke moved no paint at all),
// head and tail (the idle px at its start and at its end), and from (the step's needle and its first and last points).
// A stroke with move under 3 px can't be seen to do anything; one with a long idle head or tail is seen stirring bare water.
// Interior passes inside a broad drop also show as idle: the paint moves but its edges, which the probe measures, stay put.
(() => {
window.__probe = {}; const orig = needleDrag;
needleDrag = function (qx, qy, path, R) {
  const r = (typeof replay !== 'undefined') ? replay : null, step = r ? r.i : -1;
  const snap = polys.map(p => p.fig ? [Float32Array.from(p.x.subarray(0, p.n)), Float32Array.from(p.y.subarray(0, p.n))] : null);
  const out = orig(qx, qy, path, R);
  let m = 0; polys.forEach((p, q) => { const s = snap[q]; if (!s) return; for (let v = 0; v < p.n; v++) { const d = Math.hypot(p.x[v] - s[0][v], p.y[v] - s[1][v]); if (d > m) m = d; } });
  let len = 0, x = qx, y = qy; for (let i = 0; i < path.length; i += 2) { len += Math.hypot(path[i] - x, path[i + 1] - y); x = path[i]; y = path[i + 1]; }
  let e = __probe[step];
  if (!e) { const st = r && r.d.steps[step]; e = __probe[step] = { step, R, len: 0, move: 0, idle: 0, head: -1, tail: 0, from: st && st.pts ? [st.needle, st.pts[0].map(Math.round), st.pts[st.pts.length - 1].map(Math.round)] : null }; }
  e.len += len; e.move = Math.max(e.move, m);
  if (m < 0.15) { e.idle += len; e.tail += len; } else { if (e.head < 0) e.head = e.len - len; e.tail = 0; }
  return out;
};
})(); 0;
