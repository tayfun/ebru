// --pre file for likeness.py render: records every needle stroke, so a replay can be checked for strokes that do nothing.
// The render's JSON then carries "probe": one entry per stroke with its replay step, reach R, start, length and move, the furthest any of the
// picture's paint was moved by it.  A stroke that moves paint less than 3 px can't be seen to do anything.  Use it on a --part without the ground.
(() => {
window.__probe = []; let cur = null;
const orig = needleDrag;
needleDrag = function (qx, qy, path, R) {
  const step = (typeof replay !== 'undefined' && replay) ? replay.i : -1;
  if (!cur || cur.step !== step) { cur = { step, R, sx: qx, sy: qy, len: 0, move: 0, from: (() => { try { const st = replay.d.steps[step]; return st && st.pts ? [st.needle, st.pts[0].map(Math.round), st.pts[st.pts.length - 1].map(Math.round), st.pts.length] : null; } catch (e) { return null; } })() }; __probe.push(cur); }
  let x = qx, y = qy; for (let i = 0; i < path.length; i += 2) { cur.len += Math.hypot(path[i] - x, path[i + 1] - y); x = path[i]; y = path[i + 1]; }
  const snap = polys.map(p => p.fig ? Array.from(p.x.subarray(0, p.n)).concat(Array.from(p.y.subarray(0, p.n))) : null);
  const out = orig(qx, qy, path, R);
  polys.forEach((p, q) => { const s = snap[q]; if (!s || s.length !== 2 * p.n) return; for (let v = 0; v < p.n; v++) { const d = Math.hypot(p.x[v] - s[v], p.y[v] - s[p.n + v]); if (d > cur.move) cur.move = d; } });
  return out;
};
})(); 0;