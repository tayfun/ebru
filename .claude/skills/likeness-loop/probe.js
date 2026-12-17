// --pre file for likeness.py render: records every needle stroke, so a replay can be checked for strokes through bare water.
// The render's JSON then carries "probe": one entry per stroke with its reach R, start, length, the length that ran through or beside paint (wet),
// and how far it went before it first met paint (firstWet).  Use it on a --part without the ground, so that only the picture's own paint counts.
(() => {
window.__probe = []; let cur = null;
const near = (x, y, R) => { const r2 = R * R; for (const p of polys) { if (x < p.minx - R || x > p.maxx + R || y < p.miny - R || y > p.maxy + R) continue; let ins = false; for (let v = 0, u = p.n - 1; v < p.n; u = v++) { const dx = p.x[v] - x, dy = p.y[v] - y; if (dx * dx + dy * dy < r2) return true; if ((p.y[v] > y) !== (p.y[u] > y) && x < (p.x[u] - p.x[v]) * (y - p.y[v]) / (p.y[u] - p.y[v]) + p.x[v]) ins = !ins; } if (ins) return true; } return false; };
const orig = needleDrag;
needleDrag = function (qx, qy, path, R) {
  if (!cur || Math.hypot(qx - cur.ex, qy - cur.ey) > 0.5 || cur.R !== R) { cur = { R, sx: qx, sy: qy, len: 0, wet: 0, firstWet: -1, ex: qx, ey: qy }; __probe.push(cur); }
  let x = qx, y = qy;
  for (let i = 0; i < path.length; i += 2) { const l = Math.hypot(path[i] - x, path[i + 1] - y); if (near(path[i], path[i + 1], R * 0.8)) { cur.wet += l; if (cur.firstWet < 0) cur.firstWet = cur.len; } cur.len += l; x = path[i]; y = path[i + 1]; }
  cur.ex = x; cur.ey = y;
  return orig(qx, qy, path, R);
};
})(); 0;