"use strict";
(() => {
  const element = id => document.getElementById(id);
  const source = JSON.parse(element("point-data").textContent);
  const canvas = element("plot");
  const context = canvas.getContext("2d", {alpha: false});
  const identity = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  const rawIndex = new Map(source.raw.ids.map((id, i) => [id, i]));
  const axisNames = ["x", "y", "z"];
  const views = {};
  const initialYaw = -.20, initialElevation = .98;
  let mode = "raw", selected, hovered = -1, frameRequest = 0;
  let width = 1, height = 1, pixelRatio = 1;
  let yaw = initialYaw, elevation = initialElevation, zoom = 1, center, span;
  let panX = 0, panY = 0, screenX, screenY, depth, visible = [];

  function makeView(data, basis) {
    // The display basis is orthonormal. Table readouts always come from data.xyz.
    const coords = data.xyz.map(p => [0, 1, 2].map(j =>
      p[0] * basis[0][j] + p[1] * basis[1][j] + p[2] * basis[2][j]));
    const sorted = [0, 1, 2].map(j => coords.map(p => p[j]).sort((a, b) => a - b));
    function box(fraction) {
      const k = Math.floor((coords.length - 1) * fraction);
      const limits = sorted.map(values => [values[k], values[values.length - 1 - k]]);
      return {center: limits.map(([a, b]) => (a + b) / 2),
        span: Math.max(1e-7, Math.hypot(...limits.map(([a, b]) => b - a)))};
    }
    return {data, basis, coords, core: box(.012), all: box(0),
      index: new Map(data.ids.map((id, i) => [id, i])),
      colors: data.ids.map(id => {
        const rgb = source.raw.rgb[rawIndex.get(id)];
        return "rgb(" + rgb.map(v => Math.round(45 + .82 * v)).join(",") + ")";
      })};
  }
  views.raw = makeView(source.raw, source.raw.viewBasis || identity);
  if (source.aligned) views.aligned = makeView(source.aligned, identity);
  element("frame-aligned").disabled = !views.aligned;

  function scene() { return views[mode]; }
  function scale() { return Math.min(width * .88, height * 1.37) * zoom / span; }
  function projectVector(x, y, z, c, s, ce, se) {
    const horizontal = -s * x + c * y;
    return [c * x + s * y, horizontal * se + z * ce, -horizontal * ce + z * se];
  }
  function drawAxes(c, s, ce, se) {
    const ox = 41, oy = height - 40;
    const colors = ["#ff9b8e", "#8ed7ad", "#8dc8fe"];
    context.lineWidth = 1.7;
    context.font = "11px Consolas, monospace";
    for (let i = 0; i < 3; i++) {
      const v = projectVector(...scene().basis[i], c, s, ce, se);
      const ex = ox + 23 * v[0], ey = oy - 23 * v[1];
      context.strokeStyle = context.fillStyle = colors[i];
      context.beginPath(); context.moveTo(ox, oy); context.lineTo(ex, ey); context.stroke();
      context.fillText(axisNames[i].toUpperCase(), ex + 3, ey - 2);
    }
  }
  function ring(i, active) {
    if (i === undefined || i < 0) return;
    const x = screenX[i], y = screenY[i];
    if (x < 0 || y < 0 || x > width || y > height) return;
    context.strokeStyle = active ? "#ffbd63" : "#d1fae5";
    context.lineWidth = active ? 2 : 1.4;
    context.beginPath(); context.arc(x, y, active ? 7 : 5, 0, 2 * Math.PI); context.stroke();
    if (active) {
      context.fillStyle = "#ffbd63"; context.fillRect(x - 1.5, y - 1.5, 3, 3);
    }
  }
  function draw() {
    frameRequest = 0;
    const view = scene(), factor = scale();
    const c = Math.cos(yaw), s = Math.sin(yaw), ce = Math.cos(elevation), se = Math.sin(elevation);
    context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    context.fillStyle = "#111f28"; context.fillRect(0, 0, width, height);
    visible = [];
    for (let i = 0; i < view.coords.length; i++) {
      const p = view.coords[i], x = p[0] - center[0], y = p[1] - center[1], z = p[2] - center[2];
      const horizontal = -s * x + c * y;
      screenX[i] = width / 2 + panX + factor * (c * x + s * y);
      screenY[i] = height / 2 + panY - factor * (horizontal * se + z * ce);
      depth[i] = -horizontal * ce + z * se;
      if (screenX[i] >= -2 && screenX[i] <= width + 2 && screenY[i] >= -2 && screenY[i] <= height + 2) visible.push(i);
    }
    // Orthographic projection with distant points painted first.
    visible.sort((a, b) => depth[a] - depth[b]);
    const size = Math.min(3, 1.7 + .35 * Math.sqrt(zoom));
    for (const i of visible) {
      context.fillStyle = view.colors[i];
      context.fillRect(screenX[i] - size / 2, screenY[i] - size / 2, size, size);
    }
    drawAxes(c, s, ce, se);
    ring(hovered, false); ring(view.index.get(selected), true);
  }
  function paint() { if (!frameRequest) frameRequest = requestAnimationFrame(draw); }
  function reset(top = false, all = false) {
    const box = all ? scene().all : scene().core;
    center = box.center.slice(); span = box.span; zoom = 1; panX = panY = 0;
    yaw = top ? 0 : initialYaw; elevation = top ? Math.PI / 2 : initialElevation;
    if (all) {
      // The full bounding sphere fits at every viewport aspect ratio.
      zoom = .88 * Math.min(width, height) / Math.min(width * .88, height * 1.37);
    }
    hovered = -1; paint();
  }
  function startPoint(view) {
    let best = Infinity, id = view.data.ids[0];
    for (let i = 0; i < view.coords.length; i++) {
      const p = view.coords[i], v = view.data.ids[i];
      if (views.aligned && !views.aligned.index.has(v)) continue;
      const distance = Math.hypot(...p.map((n, j) => n - view.core.center[j]));
      if (distance < best) { best = distance; id = v; }
    }
    return id;
  }
  function updatePanel() {
    const view = scene(), i = view.index.get(selected), j = rawIndex.get(selected);
    element("selected-id").textContent = "#" + selected;
    element("coord-frame").textContent = (mode === "raw" ? "COLMAP 原始座標" : "長方形分段對齊座標") + " · 相對單位";
    axisNames.forEach((name, k) => {
      const label = element("coord-" + name);
      label.textContent = view.data.xyz[i][k].toFixed(6);
      label.title = String(view.data.xyz[i][k]);
    });
    element("observations").textContent = source.raw.observations[j] + " 次";
    const error = source.raw.error[j];
    element("error").textContent = error === null ? "未記錄" : error.toFixed(3) + " px";
    const segment = views.aligned?.index.get(selected);
    element("leg").textContent = segment === undefined ? "—" : "第 " + source.aligned.leg[segment] + " 段";
    paint();
  }
  function switchView(name, requested) {
    if (!views[name]) return;
    mode = name;
    const view = scene(), previous = requested || selected;
    selected = view.index.has(previous) ? previous : startPoint(view);
    element("frame-raw").setAttribute("aria-pressed", String(mode === "raw"));
    element("frame-aligned").setAttribute("aria-pressed", String(mode === "aligned"));
    element("point-count").textContent = view.data.ids.length.toLocaleString("zh-TW") + " 個點";
    element("message").textContent = previous && previous !== selected
      ? "點號 " + previous + " 僅收錄於原始模型，目前選取 #" + selected + "。" : "";
    screenX = new Float64Array(view.data.ids.length);
    screenY = new Float64Array(view.data.ids.length);
    depth = new Float64Array(view.data.ids.length);
    reset(); updatePanel();
  }
  function focusSelected() {
    center = scene().coords[scene().index.get(selected)].slice();
    span = scene().core.span; zoom = 2.6; panX = panY = 0; hovered = -1; paint();
  }
  function zoomBy(factor, x = width/2, y = height/2) {
    const next = Math.min(600, Math.max(.012, zoom * factor));
    const ratio = next / zoom;
    panX = (panX + width/2 - x) * ratio + x - width/2;
    panY = (panY + height/2 - y) * ratio + y - height/2;
    zoom = next; hovered = -1; paint();
  }
  function pick(x, y) {
    let best = -1, distance = 8 * 8;
    // Prefer the frontmost dot when projected positions coincide.
    for (let j = visible.length - 1; j >= 0; j--) {
      const i = visible[j], dx = screenX[i] - x, dy = screenY[i] - y;
      const d = dx * dx + dy * dy;
      if (d < distance - .05) { best = i; distance = d; }
    }
    return best;
  }
  const pointers = new Map();
  let down, moved = false;
  function xy(event) {
    const box = canvas.getBoundingClientRect();
    return [event.clientX - box.left, event.clientY - box.top];
  }
  canvas.addEventListener("pointerdown", event => {
    if (event.button !== 0 && event.button !== 1) return;
    const p = xy(event);
    pointers.set(event.pointerId, p); canvas.setPointerCapture(event.pointerId);
    if (pointers.size === 1) { down = p; moved = false; } else { moved = true; }
    canvas.focus({preventScroll:true}); event.preventDefault();
  });
  canvas.addEventListener("pointermove", event => {
    const p = xy(event), previous = pointers.get(event.pointerId);
    if (!previous) {
      if (!pointers.size) {
        const i = pick(...p);
        if (hovered !== i) { hovered = i; paint(); }
        canvas.title = i < 0 ? "" : "點號 " + scene().data.ids[i];
      }
      return;
    }
    pointers.set(event.pointerId, p);
    if (pointers.size > 1) {
      const other = [...pointers.entries()].find(([id]) => id !== event.pointerId)[1];
      const before = Math.hypot(previous[0]-other[0], previous[1]-other[1]);
      if (before > 1) zoomBy(Math.hypot(p[0]-other[0], p[1]-other[1])/before,
        (p[0]+other[0])/2, (p[1]+other[1])/2);
      return;
    }
    if (!moved && Math.hypot(p[0]-down[0], p[1]-down[1]) < 3) return;
    moved = true; hovered = -1;
    const dx = p[0]-previous[0], dy = p[1]-previous[1];
    if (event.shiftKey || event.buttons === 4) { panX += dx; panY += dy; }
    else { yaw -= dx * .008; elevation = Math.max(-Math.PI/2, Math.min(Math.PI/2, elevation + dy * .008)); }
    paint();
  });
  canvas.addEventListener("pointerup", event => {
    if (!pointers.has(event.pointerId)) return;
    pointers.delete(event.pointerId);
    if (!moved) {
      if (frameRequest) { cancelAnimationFrame(frameRequest); draw(); }
      const i = pick(...xy(event));
      if (i >= 0) {
        selected = scene().data.ids[i]; element("message").textContent = ""; updatePanel();
      }
    }
  });
  canvas.addEventListener("pointercancel", event => { pointers.delete(event.pointerId); moved = true; });
  canvas.addEventListener("pointerleave", () => { if (hovered !== -1) { hovered = -1; paint(); } });
  canvas.addEventListener("wheel", event => {
    const delta = event.deltaY * (event.deltaMode === 1 ? 16 : 1);
    zoomBy(Math.exp(-Math.max(-400, Math.min(400, delta))*.0016), ...xy(event));
    event.preventDefault();
  }, {passive:false});
  canvas.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") yaw -= .12;
    else if (event.key === "ArrowRight") yaw += .12;
    else if (event.key === "ArrowUp") elevation = Math.min(Math.PI/2, elevation+.12);
    else if (event.key === "ArrowDown") elevation = Math.max(-Math.PI/2, elevation-.12);
    else if (["+", "="].includes(event.key)) zoomBy(1.25);
    else if (event.key === "-") zoomBy(.8);
    else return;
    hovered = -1; event.preventDefault(); paint();
  });
  element("frame-raw").onclick = () => switchView("raw");
  element("frame-aligned").onclick = () => switchView("aligned");
  element("view-top").onclick = () => reset(true);
  element("view-orbit").onclick = () => reset();
  element("view-all").onclick = () => reset(false, true);
  element("zoom-in").onclick = () => zoomBy(1.35);
  element("zoom-out").onclick = () => zoomBy(1 / 1.35);
  element("focus-point").onclick = focusSelected;
  element("search-form").onsubmit = event => {
    event.preventDefault();
    const id = element("point-id").value.trim().replace(/^0+(?=\d)/,"");
    if (!/^\d+$/.test(id) || !rawIndex.has(id)) {
      element("message").textContent = id ? "模型中找不到這個點號。" : "請輸入數字點號。";
      return;
    }
    const revealRaw = !scene().index.has(id);
    if (revealRaw) switchView("raw", id);
    selected = id; focusSelected(); updatePanel();
    element("message").textContent = revealRaw ? "此點收錄於原始模型，已切換並聚焦。" : "已聚焦點號 " + id + "。";
  };
  element("copy-point").onclick = async () => {
    const values = scene().data.xyz[scene().index.get(selected)].join(", ");
    try {
      if (!navigator.clipboard) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(values);
      element("message").textContent = "已複製此點的 X、Y、Z。";
    } catch { element("message").textContent = "可選取以下完整座標複製：" + values; }
  };
  function resize() {
    const box = canvas.getBoundingClientRect();
    width = Math.max(1,box.width); height = Math.max(1,box.height);
    pixelRatio = Math.min(2,window.devicePixelRatio || 1);
    canvas.width = Math.round(width * pixelRatio); canvas.height = Math.round(height * pixelRatio);
    paint();
  }
  switchView("raw");
  resize(); new ResizeObserver(resize).observe(canvas);
})();
