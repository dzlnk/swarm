// Rysuje drzewo GUI z preview.luau w Chromium. Układ liczony tak jak w Roblox (UDim2, UIScale, listy, siatki).
const fs = require('fs'), path = require('path');
const [, , json, out, repo] = process.argv;
const { chromium } = require('playwright');
const sheets = {};
for (const f of fs.readdirSync(repo + '/assets/gui/sheets')) sheets[f.replace('.png', '')] = 'data:image/png;base64,' + fs.readFileSync(repo + '/assets/gui/sheets/' + f).toString('base64');
const f64 = p => fs.readFileSync(p).toString('base64');
const fonts = ['' + (process.env.GUI_FONTS || '/tmp/fonts') + '/Fredoka%5Bwdth,wght%5D.ttf', '' + (process.env.GUI_FONTS || '/tmp/fonts') + '/Montserrat%5Bwght%5D.ttf'];

function page(scene, sheets) {
  const W = scene.width, H = scene.height, stage = document.getElementById('stage');
  stage.innerHTML = ''; stage.className = scene.background;
  (function fix(n) { if (!Array.isArray(n.children)) n.children = []; n.children.forEach(fix); })({ children: scene.guis });
  const kid = (n, c) => n.children.find(x => x.class === c);
  const rgb = (c, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
  const vis = n => n.props.Visible !== false && n.props.Size;
  const meas = document.createElement('canvas').getContext('2d');
  const WEIGHT = { Thin: 100, ExtraLight: 200, Light: 300, Regular: 400, Medium: 500, SemiBold: 600, Bold: 700, ExtraBold: 800, Heavy: 900 };
  function font(p) {
    const f = p.FontFace || {}; const one = f.family === 'FredokaOne';
    return { css: one ? 'Fredoka' : f.family === 'Montserrat' ? 'Montserrat' : 'sans-serif', w: one ? 700 : WEIGHT[f.weight] || 400 };
  }
  const ctxScale = n => n.children.filter(c => c.class === 'UIScale').reduce((a, c) => a * c.props.Scale, 1);
  function grad(g, base) { // UIGradient -> css
    const cs = g.props.Color || [[0, [255, 255, 255]], [1, [255, 255, 255]]], ts = g.props.Transparency || [[0, 0], [1, 0]];
    const at = t => { let i = 0; while (i < ts.length - 2 && ts[i + 1][0] < t) i++; const a = ts[i], b = ts[i + 1] || a; return b[0] === a[0] ? a[1] : a[1] + (b[1] - a[1]) * Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); };
    const col = t => { let i = 0; while (i < cs.length - 2 && cs[i + 1][0] < t) i++; const a = cs[i], b = cs[i + 1] || a, k = b[0] === a[0] ? 0 : Math.min(1, Math.max(0, (t - a[0]) / (b[0] - a[0]))); return a[1].map((v, j) => v + (b[1][j] - v) * k); };
    const stops = [...new Set([...cs.map(c => c[0]), ...ts.map(c => c[0])])].sort((a, b) => a - b);
    return `linear-gradient(${90 + (g.props.Rotation || 0)}deg,${stops.map(t => { const c = col(t); return `rgba(${c.map((v, j) => Math.round(v * base[j] / 255)).join(',')},${1 - at(t)}) ${t * 100}%`; }).join(',')})`;
  }
  function constrain(n, w, h, s) {
    const sc = kid(n, 'UISizeConstraint');
    if (sc) { w = Math.min(Math.max(w, sc.props.MinSize[0] * s), sc.props.MaxSize[0] * s); h = Math.min(Math.max(h, sc.props.MinSize[1] * s), sc.props.MaxSize[1] * s); }
    const ar = kid(n, 'UIAspectRatioConstraint');
    if (ar) { const r = ar.props.AspectRatio; if (w / h > r) w = h * r; else h = w / r; }
    return [w, h];
  }
  const ud = (u, full, s) => u[0] * full + u[1] * s;
  function layoutChildren(n, x, y, w, h, s) {
    const pad = kid(n, 'UIPadding'); let px = 0, py = 0, pw = w, ph = h;
    if (pad) { const q = pad.props; px = ud(q.PaddingLeft, w, s); py = ud(q.PaddingTop, h, s); pw = w - px - ud(q.PaddingRight, w, s); ph = h - py - ud(q.PaddingBottom, h, s); }
    let kids = n.children.filter(c => c.props.Size && c.props.AnchorPoint);
    const list = kid(n, 'UIListLayout'), grid = kid(n, 'UIGridLayout'), res = new Map();
    const size = c => constrain(c, ud(c.props.Size.slice(0, 2), pw, s), ud(c.props.Size.slice(2), ph, s), s);
    const own = ctxScale; // UIScale skaluje też sam obiekt wokół AnchorPoint
    if (list || grid) {
      const L = (list || grid).props;
      const order = kids.filter(vis).map((c, i) => [c, i]).sort((a, b) => L.SortOrder === 'Name' ? a[0].name.localeCompare(b[0].name) : a[0].props.LayoutOrder - b[0].props.LayoutOrder || a[1] - b[1]).map(a => a[0]);
      const al = (k, free) => k === 'Center' ? free / 2 : k === 'Right' || k === 'Bottom' ? free : 0;
      if (list) {
        const hor = L.FillDirection === 'Horizontal', gap = ud(L.Padding, hor ? pw : ph, s), items = order.map(c => { const k = own(c), z = size(c); return [c, z[0] * k, z[1] * k, k]; });
        const lines = [[]]; let used = 0;
        for (const it of items) { const m = hor ? it[1] : it[2]; if (L.Wraps && lines.at(-1).length && used + m > (hor ? pw : ph) + .5) { lines.push([]); used = 0; } lines.at(-1).push(it); used += m + gap; }
        const cross = lines.map(l => Math.max(0, ...l.map(i => hor ? i[2] : i[1]))), total = cross.reduce((a, b) => a + b, 0) + gap * (lines.length - 1);
        let c0 = al(hor ? L.VerticalAlignment : L.HorizontalAlignment, (hor ? ph : pw) - total);
        lines.forEach((l, i) => {
          const len = l.reduce((a, it) => a + (hor ? it[1] : it[2]), 0) + gap * Math.max(0, l.length - 1);
          let m = al(hor ? L.HorizontalAlignment : L.VerticalAlignment, (hor ? pw : ph) - len);
          for (const it of l) { const cr = c0 + al(hor ? L.VerticalAlignment : L.HorizontalAlignment, cross[i] - (hor ? it[2] : it[1])); res.set(it[0], hor ? [x + px + m, y + py + cr, it[1], it[2], s * it[3]] : [x + px + cr, y + py + m, it[1], it[2], s * it[3]]); m += (hor ? it[1] : it[2]) + gap; }
          c0 += cross[i] + gap;
        });
      } else {
        const cw = ud(L.CellSize.slice(0, 2), pw, s), ch = ud(L.CellSize.slice(2), ph, s), gx = ud(L.CellPadding.slice(0, 2), pw, s), gy = ud(L.CellPadding.slice(2), ph, s);
        let cols = Math.max(1, Math.floor((pw + gx + .5) / (cw + gx))); if (L.FillDirectionMaxCells > 0) cols = Math.min(cols, L.FillDirectionMaxCells);
        const rows = Math.ceil(order.length / cols), y0 = al(L.VerticalAlignment, ph - rows * (ch + gy) + gy);
        order.forEach((c, i) => { const r = Math.floor(i / cols), inRow = Math.min(cols, order.length - r * cols), x0 = al(L.HorizontalAlignment, pw - inRow * (cw + gx) + gx), k = own(c); const z = constrain(c, cw, ch, s); res.set(c, [x + px + x0 + (i % cols) * (cw + gx) + (z[0] - z[0] * k) * c.props.AnchorPoint[0], y + py + y0 + r * (ch + gy) + (z[1] - z[1] * k) * c.props.AnchorPoint[1], z[0] * k, z[1] * k, s * k]); });
      }
    } else for (const c of kids) {
      const k = own(c), z = size(c), cw = z[0] * k, ch = z[1] * k, p = c.props;
      res.set(c, [x + px + ud(p.Position.slice(0, 2), pw, s) - p.AnchorPoint[0] * cw, y + py + ud(p.Position.slice(2), ph, s) - p.AnchorPoint[1] * ch, cw, ch, s * k]);
    }
    return kids.map((c, i) => [c, i]).sort((a, b) => a[0].props.ZIndex - b[0].props.ZIndex || a[1] - b[1]).map(a => [a[0], res.get(a[0])]).filter(a => a[1]);
  }
  const layer = (parent, css) => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;box-sizing:border-box;' + css; parent.appendChild(d); return d; };
  const problems = [];
  function draw(n, box, parent, ox, oy, trail) {
    const p = n.props; if (p.Visible === false) return;
    const [x, y, w, h, s] = box, where = trail + '.' + n.name;
    const el = layer(parent, `left:${x - ox}px;top:${y - oy}px;width:${w}px;height:${h}px;${p.Rotation ? `transform:rotate(${p.Rotation}deg);` : ''}${n.class === 'CanvasGroup' ? `opacity:${1 - (p.GroupTransparency || 0)};` : ''}`);
    el.title = where;
    const corner = kid(n, 'UICorner'), r = corner ? Math.min(ud(corner.props.CornerRadius, Math.min(w, h), s), Math.min(w, h) / 2) : 0;
    const g = kid(n, 'UIGradient'), strokes = n.children.filter(c => c.class === 'UIStroke' && c.props.Enabled !== false), isText = p.Text !== undefined;
    for (const st of strokes) if (!isText || st.props.ApplyStrokeMode === 'Border') {
      const t = st.props.Thickness * s, sg = kid(st, 'UIGradient'), q = 1 - st.props.Transparency;
      if (sg) layer(el, `inset:${-t}px;border-radius:${r ? r + t : 2 * s}px;padding:${t}px;background:${grad(sg, st.props.Color)};opacity:${q};-webkit-mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);`);
      else layer(el, `inset:0;border-radius:${r || 0.01}px;box-shadow:0 0 0 ${t}px ${rgb(st.props.Color, q)};`);
    }
    if (p.BackgroundTransparency < 1) layer(el, `inset:0;border-radius:${r}px;opacity:${1 - p.BackgroundTransparency};background:${g ? grad(g, p.BackgroundColor3) : rgb(p.BackgroundColor3)};`);
    if (p.Image && p.Image.startsWith('sheet:')) {
      const name = p.Image.slice(6), im = sheets[name], off = p.ImageRectOffset || [0, 0], rs = p.ImageRectSize && p.ImageRectSize[0] ? p.ImageRectSize : [im.w, im.h];
      let iw = w, ih = h; if (p.ScaleType === 'Fit') { const k = Math.min(w / rs[0], h / rs[1]); iw = rs[0] * k; ih = rs[1] * k; } else if (p.ScaleType === 'Crop') { const k = Math.max(w / rs[0], h / rs[1]); iw = rs[0] * k; ih = rs[1] * k; }
      const clip = layer(el, `inset:0;overflow:hidden;border-radius:${r}px;opacity:${1 - p.ImageTransparency};`);
      let bg; if (p.ScaleType === 'Tile') { iw = w; ih = h; bg = `0 0 / ${ud(p.TileSize.slice(0, 2), w, s)}px ${ud(p.TileSize.slice(2), h, s)}px repeat`; } else { const kx = iw / rs[0], ky = ih / rs[1]; bg = `${-off[0] * kx}px ${-off[1] * ky}px / ${im.w * kx}px ${im.h * ky}px no-repeat`; }
      const white = p.ImageColor3.every(v => v === 255), pos = `left:${(w - iw) / 2}px;top:${(h - ih) / 2}px;width:${iw}px;height:${ih}px;`;
      if (window.EXPORT) { // do Figmy: gotowy obrazek zamiast masek CSS
        const key = [p.Image, off, rs, p.ImageColor3, p.ScaleType === 'Tile' ? [w, h, p.TileSize] : 0].join(), Z = 2;
        if (!EXPORT[key]) {
          const c = document.createElement('canvas'), k = c.getContext('2d'), tile = p.ScaleType === 'Tile';
          c.width = tile ? Math.max(1, Math.round(w)) : Math.min(rs[0], 300); c.height = tile ? Math.max(1, Math.round(h)) : Math.round(c.width * rs[1] / rs[0]);
          if (tile) { const tw = ud(p.TileSize.slice(0, 2), w, s), th = ud(p.TileSize.slice(2), h, s); for (let yy = 0; yy < h; yy += th) for (let xx = 0; xx < w; xx += tw) k.drawImage(im.el, xx, yy, tw, th); }
          else k.drawImage(im.el, off[0], off[1], rs[0], rs[1], 0, 0, c.width, c.height);
          if (!white) { const a = document.createElement('canvas'); a.width = c.width; a.height = c.height; a.getContext('2d').drawImage(c, 0, 0); k.globalCompositeOperation = 'multiply'; k.fillStyle = rgb(p.ImageColor3); k.fillRect(0, 0, c.width, c.height); k.globalCompositeOperation = 'destination-in'; k.drawImage(a, 0, 0); }
          EXPORT[key] = c.toDataURL('image/png');
        }
        const e = document.createElement('img'); e.src = EXPORT[key]; e.style.cssText = 'position:absolute;' + pos; clip.appendChild(e);
      } else layer(clip, pos + (white ? `background:url(${im.src}) ${bg};` : `background:url(${im.src}) ${bg},${rgb(p.ImageColor3)};background-blend-mode:multiply;-webkit-mask:url(${im.src}) ${bg};`));
    }
    if (n.class === 'ViewportFrame') layer(el, `inset:8%;border:2px dashed #fff8;border-radius:8px;color:#fff;font:12px sans-serif;display:grid;place-items:center;`).textContent = '3D';
    if (isText && p.Text !== '' && p.TextTransparency < 1) {
      const f = font(p), LH = 1.2, words = p.RichText ? p.Text.replace(/<[^>]+>/g, '') : p.Text;
      const width = (t, z) => { meas.font = `${f.w} ${z}px ${f.css}, "Noto Color Emoji"`; return meas.measureText(t).width; };
      const lines = z => { let c = 0; for (const par of words.split('\n')) { let cur = ''; c++; if (!p.TextWrapped) continue; for (const wd of par.split(' ')) { const t = cur ? cur + ' ' + wd : wd; if (cur && width(t, z) > w) { c++; cur = wd; } else cur = t; if (width(wd, z) > w + 1) return 999; } } return c; };
      let z = p.TextSize * s;
      if (p.TextScaled) { z = Math.min(100 * s, h / LH); while (z > 2 && lines(z) * z * LH > h + .5) z -= .5; if (z < 9 && w > 0) problems.push(`mały napis ${z.toFixed(1)} px "${words.slice(0, 30)}" ${where}`); }
      else { const need = lines(z) * z * LH; if (need > h + 2) problems.push(`napis nie mieści się (${Math.round(need)} > ${Math.round(h)} px) "${words.slice(0, 40)}" ${where}`); if (z < 10) problems.push(`mały napis ${z.toFixed(1)} px "${words.slice(0, 30)}" ${where}`); }
      const st = strokes.find(c => c.props.ApplyStrokeMode === 'Contextual'), xa = { Left: 'flex-start', Right: 'flex-end' }[p.TextXAlignment] || 'center', ya = { Top: 'flex-start', Bottom: 'flex-end' }[p.TextYAlignment] || 'center';
      const t = layer(el, `inset:0;display:flex;justify-content:${xa};align-items:${ya};opacity:${1 - p.TextTransparency};`), sp = document.createElement('span');
      sp.style.cssText = `font:${f.w} ${z}px/${LH} ${f.css},"Noto Color Emoji";color:${rgb(p.TextColor3)};white-space:${p.TextWrapped ? 'pre-wrap' : 'pre'};text-align:${(p.TextXAlignment || 'center').toLowerCase()};max-width:${p.TextWrapped ? w + 1 : 1e4}px;${st ? `-webkit-text-stroke:${2 * st.props.Thickness * s}px ${rgb(st.props.Color, 1 - st.props.Transparency)};paint-order:stroke fill;` : ''}${g ? `background:${grad(g, p.TextColor3)};-webkit-background-clip:text;color:transparent;` : ''}`;
      if (p.RichText) sp.innerHTML = p.Text.replace(/<font color="([^"]+)">/g, '<span style="color:$1">').replace(/<\/font>/g, '</span>'); else sp.textContent = p.Text;
      t.appendChild(sp);
    }
    const scroll = n.class === 'ScrollingFrame', clip = scroll || p.ClipsDescendants;
    const inner = clip ? layer(el, `inset:0;overflow:hidden;border-radius:${r}px;`) : el;
    let cx = x, cy = y, cw = w, ch = h;
    if (scroll) { cw = Math.max(w, ud(p.CanvasSize.slice(0, 2), w, s)); ch = Math.max(h, ud(p.CanvasSize.slice(2), h, s)); cy -= Math.min(p.CanvasPosition[1] * 1, ch - h); if (ch > h + 1) layer(inner, `right:1px;top:${(y - cy) / ch * h}px;width:${p.ScrollBarThickness * s}px;height:${h * h / ch}px;background:#bec4d6;border-radius:9px;z-index:99;`); }
    for (const [c, b] of layoutChildren(n, cx, cy, cw, ch, s)) {
      draw(c, b, inner, x, y, where);
      if ((c.class === 'TextButton' || c.class === 'ImageButton') && c.props.Visible && !scroll && c.name !== 'Dim' && (b[0] < -1 || b[1] < -1 || b[0] + b[2] > W + 1 || b[1] + b[3] > H + 1)) problems.push(`przycisk poza ekranem ${where}.${c.name}`);
    }
  }
  for (const gui of scene.guis.sort((a, b) => a.props.DisplayOrder - b.props.DisplayOrder)) for (const [c, b] of layoutChildren(gui, 0, 0, W, H, 1)) draw(c, b, stage, 0, 0, gui.name);
  return problems;
}
(async () => {
  const b = await chromium.launch(), scenes = JSON.parse(fs.readFileSync(json));
  const pg = await b.newPage({ viewport: { width: 1280, height: 720 } });
  await pg.setContent(`<style>@font-face{font-family:Fredoka;font-weight:300 700;src:url(data:font/ttf;base64,${f64(fonts[0])})}@font-face{font-family:Montserrat;font-weight:100 900;src:url(data:font/ttf;base64,${f64(fonts[1])})}body{margin:0}#stage{position:relative;overflow:hidden;width:100vw;height:100vh}
  .lobby{background:linear-gradient(#58b8ff 0 38%,#8a5f45 38% 46%,#5cc83e 46%)}.run{background:linear-gradient(#e08a5a 0 35%,#6b5a78 35% 55%,#4a4d58 55%)}</style><b style="font-family:Fredoka">a</b><b style="font-family:Montserrat">a</b><div id=stage></div>`);
  await pg.evaluate(() => Promise.all(['700 20px Fredoka', '900 20px Montserrat', '800 20px Montserrat'].map(f => document.fonts.load(f))));
  const im = await pg.evaluate(async s => { window.S = {}; for (const k in s) { const i = new Image(); i.src = s[k]; await i.decode(); S[k] = { src: s[k], w: i.width, h: i.height, el: i }; } }, sheets);
  await pg.addScriptTag({ content: page.toString() }); await pg.evaluate(() => document.querySelectorAll('body>b').forEach(e => e.remove()));
  const screens = [];
  for (const s of scenes) {
    await pg.setViewportSize({ width: s.width, height: s.height });
    const problems = await pg.evaluate(s => page(s, S), s), file = path.join(out, `${s.scene}-${s.width}x${s.height}.png`);
    await pg.waitForTimeout(50); await pg.screenshot({ path: file }); console.log(file);
    if (process.env.EXPORT) screens.push(await pg.evaluate(([s, name]) => { window.EXPORT = window.EXPORT || {}; page(s, S); const st = document.getElementById('stage'); const h = `<section class="screen ${s.background}" data-name="${name}" style="position:relative;overflow:hidden;width:${s.width}px;height:${s.height}px;margin-bottom:60px">${st.innerHTML}</section>`; window.EXPORT_KEEP = 1; const E = window.EXPORT; window.EXPORT = E; return h; }, [s, s.scene]));
    [...new Set(problems)].forEach(p => console.log('  uwaga: ' + p));
  }
  if (process.env.EXPORT) fs.writeFileSync(process.env.EXPORT, `<!doctype html><meta charset=utf-8><style>${await pg.evaluate(() => document.querySelector('style').textContent)}</style><body style="margin:0;background:#22242e">${screens.join('')}</body>`);
  await b.close();
})();
