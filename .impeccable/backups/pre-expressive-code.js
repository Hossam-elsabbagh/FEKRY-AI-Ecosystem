var __defProp = Object.defineProperty;
var __defProps = Object.defineProperties;
var __getOwnPropDescs = Object.getOwnPropertyDescriptors;
var __getOwnPropSymbols = Object.getOwnPropertySymbols;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __propIsEnum = Object.prototype.propertyIsEnumerable;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __spreadValues = (a, b) => {
  for (var prop in b || (b = {}))
    if (__hasOwnProp.call(b, prop))
      __defNormalProp(a, prop, b[prop]);
  if (__getOwnPropSymbols)
    for (var prop of __getOwnPropSymbols(b)) {
      if (__propIsEnum.call(b, prop))
        __defNormalProp(a, prop, b[prop]);
    }
  return a;
};
var __spreadProps = (a, b) => __defProps(a, __getOwnPropDescs(b));
(async () => {
  const page = await figma.getNodeByIdAsync("0:1"), home = await figma.getNodeByIdAsync("4:45"), light = await figma.getNodeByIdAsync("5:2891");
  if (!page || page.type !== "PAGE" || !home || home.type !== "FRAME" || !light || light.type !== "FRAME") throw Error("Required frames missing");
  await figma.setCurrentPageAsync(page);
  figma.showUI('<body style="background:#080d22;color:#dbfaff;padding:24px;font:14px system-ui">Refining glass reflections, primary actions and typography\u2026</body>', { width: 460, height: 140 });
  const fonts = await figma.listAvailableFontsAsync(), bold = fonts.find((f) => f.fontName.family === "Inter" && /^Semi ?Bold$/i.test(f.fontName.style)), medium = fonts.find((f) => f.fontName.family === "Inter" && f.fontName.style === "Medium");
  if (bold) await figma.loadFontAsync(bold.fontName);
  if (medium) await figma.loadFontAsync(medium.fontName);
  const report = { primaryButtons: 0, glassLayers: 0, headings: 0, mutatedNodeIds: [], reactionChanges: [] };
  const before = new Map(page.findAll((n) => "reactions" in n && n.reactions.length).map((n) => [n.id, JSON.stringify(n.reactions)]));
  const rgb = (h) => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 }), solid = (h) => ({ type: "SOLID", color: rgb(h) });
  const gradient = (a, b, oa = 1, ob = 1) => ({ type: "GRADIENT_LINEAR", gradientTransform: [[0.8, 0.6, 0], [-0.6, 0.8, 0.3]], gradientStops: [{ position: 0, color: __spreadProps(__spreadValues({}, rgb(a)), { a: oa }) }, { position: 1, color: __spreadProps(__spreadValues({}, rgb(b)), { a: ob }) }] });
  const targets = page.findAll();
  for (const n of targets) {
    if (n.type === "ELLIPSE" && n.name.startsWith("Cosmic crystal / ")) {
      n.fills = n.fills.map((p) => p.type === "IMAGE" ? __spreadProps(__spreadValues({}, p), { scaleMode: "CROP", imageTransform: [[0.86, 0, 0.07], [0, 0.86, 0.07]] }) : p);
      report.mutatedNodeIds.push(n.id);
    }
    if ("fills" in n && Array.isArray(n.fills) && n.fills.length === 2 && n.fills[0].type === "GRADIENT_LINEAR" && n.fills[1].type === "SOLID") {
      n.fills = [n.fills[1], n.fills[0]];
      report.glassLayers++;
      report.mutatedNodeIds.push(n.id);
    }
    if (n.type === "TEXT" && n.fontName !== figma.mixed && n.fontName.family === "Inter") {
      if ((n.name === "Display" || n.name === "Title") && bold) {
        n.fontName = bold.fontName;
        n.fontSize = n.name === "Display" ? 28 : 22;
        n.lineHeight = { unit: "PERCENT", value: 125 };
        n.letterSpacing = { unit: "PERCENT", value: -2 };
        report.headings++;
        report.mutatedNodeIds.push(n.id);
      } else if (n.name === "Label" && medium) {
        n.fontName = medium.fontName;
        report.mutatedNodeIds.push(n.id);
      }
    }
    if (n.type === "COMPONENT" && ["3:416", "3:420"].includes(n.id) || n.type === "INSTANCE" && n.name.startsWith("Action / ")) {
      const main = n.type === "INSTANCE" ? await n.getMainComponentAsync() : n;
      if (!main || !["3:416", "3:420"].includes(main.id)) continue;
      n.fills = [gradient("#633CE8", "#4B27B8")];
      n.strokes = [gradient("#DBFAFF", "#A36BFF", 0.45, 0.15)];
      n.strokeWeight = 1;
      n.strokeAlign = "INSIDE";
      n.cornerRadius = 18;
      n.effects = [{ type: "DROP_SHADOW", color: __spreadProps(__spreadValues({}, rgb("#633CE8")), { a: 0.22 }), offset: { x: 0, y: 6 }, radius: 18, spread: 0, visible: true, blendMode: "NORMAL" }];
      report.primaryButtons++;
      report.mutatedNodeIds.push(n.id);
      for (const t of n.findAllWithCriteria({ types: ["TEXT"] })) {
        const f = t.fontName;
        if (f !== figma.mixed) await figma.loadFontAsync(f);
        t.fills = [solid("#FFFFFF")];
        report.mutatedNodeIds.push(t.id);
      }
    }
  }
  for (const [id, value] of before) {
    const n = await figma.getNodeByIdAsync(id);
    if (!n || !("reactions" in n) || JSON.stringify(n.reactions) !== value) report.reactionChanges.push(id);
  }
  report.reactions = before.size;
  page.selection = [home, light];
  figma.viewport.scrollAndZoomIntoView([home, light]);
  figma.showUI('<body style="background:#080d22;color:#dbfaff;padding:24px;font:14px system-ui"><h2>Glass polish complete</h2><pre>' + JSON.stringify({ primaryButtons: report.primaryButtons, glassLayers: report.glassLayers, headings: report.headings, reactions: report.reactions, reactionChanges: report.reactionChanges.length }, null, 2) + '</pre><button id="dark">Review dark Home</button> <button id="light">Review light Home</button><script>document.getElementById("dark").onclick=()=>parent.postMessage({pluginMessage:"dark"},"*");document.getElementById("light").onclick=()=>parent.postMessage({pluginMessage:"light"},"*");<\/script></body>', { width: 460, height: 350 });
  figma.ui.onmessage = (m) => {
    const n = m === "light" ? light : home;
    page.selection = [n];
    figma.viewport.scrollAndZoomIntoView([n]);
    figma.closePlugin();
  };
})().catch((e) => figma.showUI("<pre>" + String(e.stack || e).replace(/</g, "&lt;") + "</pre>", { width: 600, height: 400 }));
