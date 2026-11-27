// @ts-nocheck
// DapurVision UI/UX & Prototype Builder (untuk Figma Web via plugin Scripter)
// Tekan Play (▶) di atas untuk membuat 5 frame editable + layer terpisah + sambungan Prototype.

await (async () => {
  if (figma.currentPage.loadAsync) {
    await figma.currentPage.loadAsync();
  }

  const C = {
    bgPage: { r: 250 / 255, g: 251 / 255, b: 249 / 255 },
    bgSurface: { r: 1, g: 1, b: 1 },
    bgSage: { r: 237 / 255, g: 244 / 255, b: 239 / 255 },
    inkPrimary: { r: 19 / 255, g: 34 / 255, b: 26 / 255 },
    inkSecondary: { r: 67 / 255, g: 86 / 255, b: 75 / 255 },
    borderSubtle: { r: 212 / 255, g: 224 / 255, b: 216 / 255 },
    borderControl: { r: 94 / 255, g: 115 / 255, b: 102 / 255 },
    brand: { r: 23 / 255, g: 89 / 255, b: 64 / 255 },
    brandTint: { r: 227 / 255, g: 240 / 255, b: 232 / 255 },
    brandInk: { r: 18 / 255, g: 71 / 255, b: 51 / 255 },
    clay: { r: 156 / 255, g: 66 / 255, b: 33 / 255 },
    clayBg: { r: 251 / 255, g: 240 / 255, b: 234 / 255 },
    clayBorder: { r: 215 / 255, g: 168 / 255, b: 149 / 255 },
    white: { r: 1, g: 1, b: 1 },
    videoDark: { r: 19 / 255, g: 34 / 255, b: 26 / 255 },
    ytRed: { r: 220 / 255, g: 38 / 255, b: 38 / 255 }
  };

  function solid(color) {
    return [{ type: "SOLID", color: { r: color.r, g: color.g, b: color.b } }];
  }

  // Ambil imageHash dari layer DapurVision-Logo yang sudah terunggah di kanvas
  let logoHash = "";
  let strayLogoNode = null;
  for (const child of figma.currentPage.children) {
    if (child.name.indexOf("DapurVision-Logo") !== -1) {
      strayLogoNode = child;
    }
    if ("fills" in child && Array.isArray(child.fills)) {
      for (const f of child.fills) {
        if (f && f.type === "IMAGE" && f.imageHash && !logoHash) {
          logoHash = f.imageHash;
        }
      }
    }
    if (!logoHash && "findAll" in child) {
      const inner = child.findAll((n) => "fills" in n && Array.isArray(n.fills));
      for (const n of inner) {
        if ("fills" in n && Array.isArray(n.fills)) {
          for (const f of n.fills) {
            if (f && f.type === "IMAGE" && f.imageHash && !logoHash) {
              logoHash = f.imageHash;
            }
          }
        }
      }
    }
  }
  if (!logoHash && figma.getImageByHash) {
    try {
      const known = figma.getImageByHash("65ab0f81b2cba961a9c2a43141c294d158f02a59");
      if (known) logoHash = "65ab0f81b2cba961a9c2a43141c294d158f02a59";
    } catch (_) {}
  }

  // Muat font (Geist dengan fallback otomatis ke Inter)
  const available = await figma.listAvailableFontsAsync();
  const hasFont = (family, style) =>
    available.some((f) => f.fontName.family === family && f.fontName.style === style);
  const pickFont = (candidates) => {
    for (const c of candidates) {
      if (hasFont(c.family, c.style)) return c;
    }
    return { family: "Inter", style: "Regular" };
  };

  const fonts = {
    regular: pickFont([
      { family: "Geist", style: "Regular" },
      { family: "Plus Jakarta Sans", style: "Regular" },
      { family: "Inter", style: "Regular" }
    ]),
    medium: pickFont([
      { family: "Geist", style: "Medium" },
      { family: "Plus Jakarta Sans", style: "Medium" },
      { family: "Inter", style: "Medium" },
      { family: "Inter", style: "Regular" }
    ]),
    semibold: pickFont([
      { family: "Geist", style: "SemiBold" },
      { family: "Geist", style: "Semi Bold" },
      { family: "Plus Jakarta Sans", style: "SemiBold" },
      { family: "Inter", style: "Semi Bold" },
      { family: "Inter", style: "Bold" }
    ]),
    bold: pickFont([
      { family: "Geist", style: "Bold" },
      { family: "Plus Jakarta Sans", style: "Bold" },
      { family: "Inter", style: "Bold" }
    ]),
    mono: pickFont([
      { family: "Geist Mono", style: "Medium" },
      { family: "Geist Mono", style: "Regular" },
      { family: "JetBrains Mono", style: "Medium" },
      { family: "Roboto Mono", style: "Medium" },
      { family: "Inter", style: "Medium" }
    ])
  };

  const loadedSet = new Set();
  for (const f of [fonts.regular, fonts.medium, fonts.semibold, fonts.bold, fonts.mono]) {
    const k = f.family + "::" + f.style;
    if (!loadedSet.has(k)) {
      loadedSet.add(k);
      await figma.loadFontAsync(f);
    }
  }

  // Buat koleksi variabel warna lokal DapurVision Tokens
  try {
    if (figma.variables) {
      const cols = figma.variables.getLocalVariableCollectionsAsync
        ? await figma.variables.getLocalVariableCollectionsAsync()
        : figma.variables.getLocalVariableCollections();
      const exists = cols.some((c) => c.name === "DapurVision Tokens");
      if (!exists) {
        const col = figma.variables.createVariableCollection("DapurVision Tokens");
        const modeId = col.modes[0].modeId;
        const tokenDefs = [
          ["bg/page", C.bgPage],
          ["bg/surface", C.bgSurface],
          ["bg/sage", C.bgSage],
          ["ink/primary", C.inkPrimary],
          ["ink/secondary", C.inkSecondary],
          ["brand/primary", C.brand],
          ["brand/tint", C.brandTint],
          ["brand/ink", C.brandInk],
          ["border/subtle", C.borderSubtle],
          ["border/control", C.borderControl],
          ["accent/clay", C.clay]
        ];
        for (const td of tokenDefs) {
          const v = figma.variables.createVariable(td[0], col, "COLOR");
          v.setValueForMode(modeId, td[1]);
        }
      }
    }
  } catch (_) {}

  function boxFrame(name, dir, o) {
    const f = figma.createFrame();
    f.name = name;
    f.layoutMode = dir;
    f.primaryAxisSizingMode = o.primarySizing || "AUTO";
    f.counterAxisSizingMode = o.counterSizing || "AUTO";
    f.primaryAxisAlignItems = o.primaryAlign || "MIN";
    f.counterAxisAlignItems = o.counterAlign || "MIN";
    f.itemSpacing = o.gap !== undefined ? o.gap : 0;
    f.paddingTop = o.pt !== undefined ? o.pt : o.py !== undefined ? o.py : o.p !== undefined ? o.p : 0;
    f.paddingBottom = o.pb !== undefined ? o.pb : o.py !== undefined ? o.py : o.p !== undefined ? o.p : 0;
    f.paddingLeft = o.pl !== undefined ? o.pl : o.px !== undefined ? o.px : o.p !== undefined ? o.p : 0;
    f.paddingRight = o.pr !== undefined ? o.pr : o.px !== undefined ? o.px : o.p !== undefined ? o.p : 0;
    f.fills = o.fills !== undefined ? o.fills : [];
    if (o.stroke) {
      f.strokes = solid(o.stroke);
      f.strokeWeight = 1;
      if (o.dash) f.dashPattern = o.dash;
    }
    if (o.radius !== undefined) f.cornerRadius = o.radius;
    f.clipsContent = Boolean(o.clip);
    if (o.shadow) {
      f.effects = [
        {
          type: "DROP_SHADOW",
          color: { r: 19 / 255, g: 34 / 255, b: 26 / 255, a: 0.14 },
          offset: { x: 0, y: 14 },
          radius: 36,
          spread: 0,
          visible: true,
          blendMode: "NORMAL"
        }
      ];
    }
    return f;
  }

  function place(parent, child, hMode, vMode) {
    parent.appendChild(child);
    if (hMode) child.layoutSizingHorizontal = hMode;
    if (vMode) child.layoutSizingVertical = vMode;
    return child;
  }

  function addText(parent, layerName, content, font, size, color, opts) {
    const o = opts || {};
    const t = figma.createText();
    t.name = layerName;
    t.fontName = font;
    t.fontSize = size;
    t.characters = content;
    t.fills = solid(color);
    if (o.lineHeight) t.lineHeight = { unit: "PERCENT", value: o.lineHeight };
    if (o.letterSpacing) t.letterSpacing = { unit: "PERCENT", value: o.letterSpacing };
    if (o.align) t.textAlignHorizontal = o.align;
    if (o.underline) t.textDecoration = "UNDERLINE";
    parent.appendChild(t);
    if (o.fillWidth) {
      t.layoutSizingHorizontal = "FILL";
      t.textAutoResize = "HEIGHT";
    } else if (o.fixedWidth) {
      t.resize(o.fixedWidth, t.height);
      t.textAutoResize = "HEIGHT";
    }
    return t;
  }

  function addDivider(parent, name) {
    const r = figma.createRectangle();
    r.name = name;
    r.resize(100, 1);
    r.fills = solid(C.borderSubtle);
    place(parent, r, "FILL", "FIXED");
    return r;
  }

  function addButton(parent, name, label, variant, small) {
    const isPrimary = variant === "primary" || variant === "primaryBlock";
    const isDanger = variant === "danger";
    const b = boxFrame(name, "HORIZONTAL", {
      primaryAlign: "CENTER",
      counterAlign: "CENTER",
      px: small ? 14 : 20,
      py: small ? 9 : 12,
      gap: 8,
      radius: 8,
      fills: isPrimary ? solid(C.brand) : solid(C.bgSurface),
      stroke: isPrimary ? null : isDanger ? C.clayBorder : C.borderControl
    });
    place(parent, b, variant === "primaryBlock" ? "FILL" : "HUG", "HUG");
    addText(
      b,
      "Button Label",
      label,
      fonts.semibold,
      small ? 13 : 14,
      isPrimary ? C.white : isDanger ? C.clay : C.inkPrimary
    );
    return b;
  }

  function addBadge(parent, name, text, tone) {
    const fills = tone === "yolo" ? solid(C.brand) : solid(C.brandTint);
    const tc = tone === "yolo" ? C.white : C.brandInk;
    const bg = boxFrame(name, "HORIZONTAL", { px: 9, py: 4, radius: 4, fills: fills });
    place(parent, bg, "HUG", "HUG");
    addText(bg, "Badge Label", text, fonts.mono, 12, tc);
    return bg;
  }

  function addChip(parent, label, active) {
    const ch = boxFrame("Chip / " + label, "HORIZONTAL", {
      px: 12,
      py: 9,
      radius: 8,
      fills: active ? solid(C.brand) : solid(C.bgSurface),
      stroke: active ? C.brand : C.borderControl
    });
    place(parent, ch, "HUG", "HUG");
    addText(ch, "Chip Label", label, fonts.medium, 13, active ? C.white : C.inkPrimary);
    return ch;
  }

  function addHeader(screen, activeKey) {
    const wrap = boxFrame("Site Header", "VERTICAL", { fills: solid(C.bgSurface) });
    place(screen, wrap, "FILL", "HUG");

    const inner = boxFrame("Header Container", "HORIZONTAL", {
      primaryAlign: "SPACE_BETWEEN",
      counterAlign: "CENTER",
      px: 160,
      py: 12
    });
    inner.resize(1440, 64);
    inner.primaryAxisSizingMode = "FIXED";
    inner.counterAxisSizingMode = "FIXED";
    place(wrap, inner, "FILL", "FIXED");

    // Brand: Logo Image & Brand Name Text adalah 2 layer objek yang berdiri sendiri
    const brand = boxFrame("Brand Link", "HORIZONTAL", { counterAlign: "CENTER", gap: 10, py: 4 });
    place(inner, brand, "HUG", "HUG");

    const logoLayer = figma.createRectangle();
    logoLayer.name = "Logo Image";
    logoLayer.resize(48, 27);
    let logoApplied = false;
    if (logoHash) {
      try {
        logoLayer.fills = [{ type: "IMAGE", imageHash: logoHash, scaleMode: "FIT" }];
        logoApplied = true;
      } catch (_) {}
    }
    if (!logoApplied) {
      logoLayer.fills = solid(C.brand);
      logoLayer.cornerRadius = 6;
    }
    place(brand, logoLayer, "FIXED", "FIXED");

    addText(brand, "Brand Name Text", "DapurVision", fonts.bold, 19, C.inkPrimary, {
      letterSpacing: -3
    });

    const nav = boxFrame("Main Navigation", "HORIZONTAL", { counterAlign: "CENTER", gap: 6 });
    place(inner, nav, "HUG", "HUG");

    const tabMap = new Map();
    const tabDefs = [
      ["beranda", "Beranda"],
      ["analisis", "Analisis Bahan"],
      ["resep", "Resep"]
    ];
    for (const td of tabDefs) {
      const isAct = td[0] === activeKey;
      const tab = boxFrame("Nav Tab / " + td[1], "HORIZONTAL", {
        counterAlign: "CENTER",
        px: 14,
        py: 10,
        radius: 8,
        fills: isAct ? solid(C.brandTint) : []
      });
      place(nav, tab, "HUG", "HUG");
      addText(
        tab,
        "Tab Label",
        td[1],
        isAct ? fonts.semibold : fonts.medium,
        14,
        isAct ? C.brandInk : C.inkSecondary
      );
      tabMap.set(td[0], tab);
    }

    const loginBtn = addButton(inner, "Button / Masuk", "Masuk", "primary", true);
    addDivider(wrap, "Header Bottom Border");

    return {
      brand: brand,
      tabBeranda: tabMap.get("beranda"),
      tabAnalisis: tabMap.get("analisis"),
      tabResep: tabMap.get("resep"),
      loginBtn: loginBtn
    };
  }

  function makeScreen(name, xPos) {
    const s = boxFrame(name, "VERTICAL", { fills: solid(C.bgPage), clip: true });
    s.resize(1440, 920);
    s.primaryAxisSizingMode = "AUTO";
    s.counterAxisSizingMode = "FIXED";
    s.x = xPos;
    s.y = 0;
    figma.currentPage.appendChild(s);
    return s;
  }

  // Hapus node upload mentah sementara jika ada agar kanvas bersih
  if (strayLogoNode) {
    strayLogoNode.remove();
  }

  let startX = 0;
  for (const ch of figma.currentPage.children) {
    const r = ch.x + ch.width + 240;
    if (r > startX) startX = r;
  }
  const STEP_X = 1620;

  // 1. BERANDA
  const s1 = makeScreen("01 - Beranda", startX);
  const nav1 = addHeader(s1, "beranda");
  const s1Body = boxFrame("Main Content", "VERTICAL", { px: 160, pt: 56, pb: 96, gap: 48 });
  place(s1, s1Body, "FILL", "HUG");

  const heroCopy = boxFrame("Hero Copy Container", "VERTICAL", { gap: 18 });
  heroCopy.resize(680, 100);
  heroCopy.counterAxisSizingMode = "FIXED";
  place(s1Body, heroCopy, "FIXED", "HUG");
  addText(heroCopy, "Hero Heading H1", "Ada bahan apa di dapurmu hari ini?", fonts.semibold, 48, C.inkPrimary, {
    fillWidth: true,
    lineHeight: 114,
    letterSpacing: -3
  });
  addText(
    heroCopy,
    "Hero Subtitle",
    "Unggah foto bahan makanan yang tersedia, periksa atau koreksi daftar bahannya, lalu temukan resep rumahan yang sesuai tanpa mencari satu per satu.",
    fonts.regular,
    17,
    C.inkSecondary,
    { fillWidth: true, lineHeight: 160 }
  );
  const heroAct = boxFrame("Hero Actions", "HORIZONTAL", { pt: 8, gap: 12 });
  place(heroCopy, heroAct, "HUG", "HUG");
  const s1StartBtn = addButton(heroAct, "Button / Mulai analisis bahan", "Mulai analisis bahan", "primary", false);

  addDivider(s1Body, "Hero Divider");

  const wfSec = boxFrame("Section / Cara Kerja", "VERTICAL", { gap: 24 });
  place(s1Body, wfSec, "FILL", "HUG");
  const wfHead = boxFrame("Section Header", "HORIZONTAL", {
    primaryAlign: "SPACE_BETWEEN",
    counterAlign: "CENTER"
  });
  place(wfSec, wfHead, "FILL", "HUG");
  addText(wfHead, "Section Title", "Cara kerja", fonts.semibold, 22, C.inkPrimary, { letterSpacing: -2 });
  addText(
    wfHead,
    "Section Note",
    "Rekomendasi resep muncul otomatis setelah bahan di foto berhasil dikenali.",
    fonts.regular,
    14,
    C.inkSecondary
  );

  const wfRow = boxFrame("Workflow Steps Row", "HORIZONTAL", { gap: 24 });
  place(wfSec, wfRow, "FILL", "HUG");
  for (const st of [
    ["01", "Unggah foto", "Ambil atau pilih foto bahan di meja dapur dengan pencahayaan jelas."],
    ["02", "Kenali dan koreksi", "YOLOv8 mendeteksi bahan pada foto, dan kamu bisa menambah atau mengubah hasilnya."],
    ["03", "Terima resep otomatis", "Setelah bahan dikenali, sistem menampilkan resep yang cocok beserta filter waktu dan kesulitan."]
  ]) {
    const c = boxFrame("Step " + st[0], "VERTICAL", { gap: 14 });
    place(wfRow, c, "FILL", "HUG");
    addDivider(c, "Step Top Line");
    const r = boxFrame("Step Content", "HORIZONTAL", { gap: 14, pt: 4 });
    place(c, r, "FILL", "HUG");
    addText(r, "Step Number", st[0], fonts.mono, 15, C.brandInk);
    const copy = boxFrame("Step Copy", "VERTICAL", { gap: 6 });
    place(r, copy, "FILL", "HUG");
    addText(copy, "Step Heading", st[1], fonts.semibold, 16, C.inkPrimary, { fillWidth: true });
    addText(copy, "Step Description", st[2], fonts.regular, 14, C.inkSecondary, {
      fillWidth: true,
      lineHeight: 155
    });
  }

  // 2. ANALISIS BAHAN
  const s2 = makeScreen("02 - Analisis Bahan", startX + STEP_X);
  const nav2 = addHeader(s2, "analisis");
  const s2Body = boxFrame("Main Content", "VERTICAL", { px: 160, pt: 36, pb: 64, gap: 22 });
  place(s2, s2Body, "FILL", "HUG");

  const s2BackBtn = addButton(s2Body, "Button / Kembali ke beranda", "← Kembali ke beranda", "outline", true);
  const s2Head = boxFrame("Page Header", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "MAX" });
  place(s2Body, s2Head, "FILL", "HUG");
  const s2TitleCol = boxFrame("Header Copy", "VERTICAL", { gap: 8 });
  place(s2Head, s2TitleCol, "HUG", "HUG");
  addText(s2TitleCol, "Page Heading H1", "Unggah bahan yang kamu punya", fonts.semibold, 38, C.inkPrimary, {
    letterSpacing: -3
  });
  addText(
    s2TitleCol,
    "Page Subtitle",
    "Pastikan bahan terlihat jelas dan tidak saling bertumpuk agar mudah dikenali.",
    fonts.regular,
    15,
    C.inkSecondary
  );
  addBadge(s2Head, "Status / Server Active", "YOLOv8 + AI siap (Gemini)", "mint");

  const s2Grid = boxFrame("Analysis 2-Column Grid", "HORIZONTAL", { gap: 24 });
  place(s2Body, s2Grid, "FILL", "HUG");

  const leftP = boxFrame("Panel / Foto Bahan", "VERTICAL", {
    p: 24,
    gap: 18,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  place(s2Grid, leftP, "FILL", "HUG");
  const lpHead = boxFrame("Panel Header", "HORIZONTAL", {
    primaryAlign: "SPACE_BETWEEN",
    counterAlign: "CENTER"
  });
  place(leftP, lpHead, "FILL", "HUG");
  addText(lpHead, "Panel Title", "Foto bahan", fonts.semibold, 20, C.inkPrimary);
  addText(lpHead, "Action / Hapus foto", "Hapus foto", fonts.semibold, 13, C.brandInk, { underline: true });

  const drop = boxFrame("Dropzone / Preview Frame", "VERTICAL", {
    primaryAlign: "CENTER",
    counterAlign: "CENTER",
    px: 28,
    py: 48,
    gap: 12,
    radius: 14,
    fills: solid(C.bgSage),
    stroke: C.borderControl,
    dash: [6, 5]
  });
  place(leftP, drop, "FILL", "HUG");
  addText(drop, "Dropzone Title", "Area foto masih kosong", fonts.semibold, 15, C.inkPrimary);
  addText(
    drop,
    "Dropzone Hint",
    "Seret foto ke sini atau pilih file JPG / PNG dari perangkatmu.",
    fonts.regular,
    13,
    C.inkSecondary,
    { align: "CENTER", fixedWidth: 320, lineHeight: 150 }
  );
  addButton(drop, "Button / Pilih foto", "Pilih foto", "outline", true);

  const yoloCtrl = boxFrame("YOLO Controls", "VERTICAL", { gap: 8 });
  place(leftP, yoloCtrl, "FILL", "HUG");
  const s2YoloBtn = addButton(yoloCtrl, "Button / Analisis dengan YOLOv8", "Analisis bahan dengan YOLOv8", "primaryBlock", false);
  addText(
    yoloCtrl,
    "YOLO Helper Hint",
    "Klik tombol di atas untuk mendeteksi bahan dan langsung membuat resep dengan AI.",
    fonts.regular,
    13,
    C.inkSecondary,
    { fillWidth: true }
  );

  const rightP = boxFrame("Panel / Bahan Terdeteksi", "VERTICAL", {
    p: 24,
    gap: 16,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  place(s2Grid, rightP, "FILL", "HUG");
  const rpHead = boxFrame("Panel Header", "HORIZONTAL", {
    primaryAlign: "SPACE_BETWEEN",
    counterAlign: "CENTER"
  });
  place(rightP, rpHead, "FILL", "HUG");
  addText(rpHead, "Panel Title", "Bahan yang terdeteksi", fonts.semibold, 20, C.inkPrimary);
  const rpMeta = boxFrame("Header Meta", "HORIZONTAL", { counterAlign: "CENTER", gap: 10 });
  place(rpHead, rpMeta, "HUG", "HUG");
  addText(rpMeta, "Action / Kosongkan", "Kosongkan", fonts.semibold, 13, C.brandInk, { underline: true });
  addBadge(rpMeta, "Count Badge", "3 bahan", "mint");

  const ingList = boxFrame("Ingredient List (Bounded)", "VERTICAL", { gap: 8 });
  place(rightP, ingList, "FILL", "HUG");
  for (const it of [
    ["Bayam", "YOLOv8 96%"],
    ["Wortel", "YOLOv8 94%"],
    ["Tomat", "YOLOv8 91%"]
  ]) {
    const row = boxFrame("Row / " + it[0], "HORIZONTAL", {
      primaryAlign: "SPACE_BETWEEN",
      counterAlign: "CENTER",
      px: 12,
      py: 8,
      radius: 8,
      fills: solid(C.bgSage),
      stroke: C.borderSubtle
    });
    place(ingList, row, "FILL", "HUG");
    const inf = boxFrame("Ingredient Info", "HORIZONTAL", { counterAlign: "CENTER", gap: 8 });
    place(row, inf, "HUG", "HUG");
    addText(inf, "Ingredient Name", it[0], fonts.semibold, 14, C.inkPrimary);
    addBadge(inf, "Source Badge", it[1], "yolo");
    const acts = boxFrame("Row Actions", "HORIZONTAL", { gap: 6 });
    place(row, acts, "HUG", "HUG");
    addButton(acts, "Button / Ubah " + it[0], "Ubah", "outline", true);
    addButton(acts, "Button / Hapus " + it[0], "Hapus", "danger", true);
  }

  addDivider(rightP, "Form Divider");
  const mBox = boxFrame("Manual Input Group", "VERTICAL", { gap: 8 });
  place(rightP, mBox, "FILL", "HUG");
  addText(mBox, "Field Label", "Tambah bahan secara manual", fonts.semibold, 13, C.inkPrimary);
  const mRow = boxFrame("Input + Button Row", "HORIZONTAL", { gap: 8 });
  place(mBox, mRow, "FILL", "HUG");
  const inpMock = boxFrame("Text Input / Nama Bahan", "HORIZONTAL", {
    counterAlign: "CENTER",
    px: 12,
    py: 11,
    radius: 8,
    fills: solid(C.bgSurface),
    stroke: C.borderControl
  });
  place(mRow, inpMock, "FILL", "HUG");
  addText(inpMock, "Placeholder Text", "Contoh: tomat, wortel, bayam", fonts.regular, 14, C.inkSecondary);
  addButton(mRow, "Button / Tambah", "Tambah", "outline", false);

  const qWrap = boxFrame("Quick Picks Group", "VERTICAL", { gap: 8 });
  place(rightP, qWrap, "FILL", "HUG");
  addText(qWrap, "Quick Picks Label", "Pilih cepat bahan umum", fonts.regular, 13, C.inkSecondary);
  const qRow1 = boxFrame("Quick Chips Row 1", "HORIZONTAL", { gap: 8 });
  place(qWrap, qRow1, "FILL", "HUG");
  ["Tomat", "Wortel", "Bayam", "Telur", "Kentang"].forEach((nm, idx) => addChip(qRow1, nm, idx < 3));
  const qRow2 = boxFrame("Quick Chips Row 2", "HORIZONTAL", { gap: 8 });
  place(qWrap, qRow2, "FILL", "HUG");
  ["Tahu", "Tempe", "Kol", "Brokoli", "Ayam"].forEach((nm) => addChip(qRow2, nm, false));

  addDivider(rightP, "Footer Divider");
  const rpFoot = boxFrame("Workspace Footer", "VERTICAL", { gap: 12 });
  place(rightP, rpFoot, "FILL", "HUG");
  const s2GenBtn = addButton(rpFoot, "Button / Buat rekomendasi resep", "Buat rekomendasi resep", "primaryBlock", false);

  // 3. REKOMENDASI RESEP
  const s3 = makeScreen("03 - Rekomendasi Resep", startX + STEP_X * 2);
  const nav3 = addHeader(s3, "resep");
  const s3Body = boxFrame("Main Content", "VERTICAL", { px: 160, pt: 36, pb: 64, gap: 22 });
  place(s3, s3Body, "FILL", "HUG");

  const s3BackBtn = addButton(s3Body, "Button / Kembali ke analisis bahan", "← Kembali ke analisis bahan", "outline", true);
  const s3Head = boxFrame("Page Header", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "MAX" });
  place(s3Body, s3Head, "FILL", "HUG");
  const s3TitleCol = boxFrame("Header Copy", "VERTICAL", { gap: 6 });
  place(s3Head, s3TitleCol, "HUG", "HUG");
  addText(s3TitleCol, "Page Heading H1", "Resep yang cocok untuk bahanmu", fonts.semibold, 38, C.inkPrimary, {
    letterSpacing: -3
  });
  addText(s3TitleCol, "Active Ingredients Summary", "Bahan aktif: Bayam, Wortel, Tomat", fonts.regular, 15, C.inkSecondary);
  addText(
    s3TitleCol,
    "AI Provider Readout",
    "Dihasilkan otomatis oleh gemini / gemini-3.5-flash-lite",
    fonts.mono,
    12,
    C.inkSecondary
  );

  const s3HeadBtns = boxFrame("Header Actions", "HORIZONTAL", { gap: 10 });
  place(s3Head, s3HeadBtns, "HUG", "HUG");
  addButton(s3HeadBtns, "Button / Buat ulang resep", "Buat ulang resep", "outline", true);
  const s3KoreksiBtn = addButton(s3HeadBtns, "Button / Koreksi bahan", "Koreksi bahan", "outline", true);

  const s3Layout = boxFrame("Recipes Sidebar + Grid", "HORIZONTAL", { gap: 24 });
  place(s3Body, s3Layout, "FILL", "HUG");

  const fSide = boxFrame("Sidebar / Filter Resep", "VERTICAL", {
    p: 20,
    gap: 18,
    radius: 14,
    fills: solid(C.bgSage),
    stroke: C.borderSubtle
  });
  fSide.resize(260, 100);
  fSide.counterAxisSizingMode = "FIXED";
  place(s3Layout, fSide, "FIXED", "HUG");

  const fHead = boxFrame("Filter Header", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "CENTER" });
  place(fSide, fHead, "FILL", "HUG");
  addText(fHead, "Filter Title", "Filter resep", fonts.semibold, 18, C.inkPrimary);
  addText(fHead, "Action / Reset", "Reset", fonts.semibold, 13, C.brandInk, { underline: true });

  const fg1 = boxFrame("Group / Kriteria", "VERTICAL", { gap: 10 });
  place(fSide, fg1, "FILL", "HUG");
  addText(fg1, "Group Legend", "Kriteria", fonts.semibold, 14, C.inkPrimary);
  for (const ci of [
    ["Bahan utama tersedia", true],
    ["Waktu di bawah 30 menit", false],
    ["Mudah dibuat", false],
    ["Hanya resep tersimpan", false]
  ]) {
    const cr = boxFrame("Check / " + ci[0], "HORIZONTAL", { counterAlign: "CENTER", gap: 10, py: 4 });
    place(fg1, cr, "FILL", "HUG");
    const bx = boxFrame("Checkbox Box", "HORIZONTAL", {
      primaryAlign: "CENTER",
      counterAlign: "CENTER",
      radius: 4,
      fills: ci[1] ? solid(C.brand) : solid(C.bgSurface),
      stroke: ci[1] ? C.brand : C.borderControl
    });
    bx.resize(18, 18);
    bx.primaryAxisSizingMode = "FIXED";
    bx.counterAxisSizingMode = "FIXED";
    place(cr, bx, "FIXED", "FIXED");
    if (ci[1]) addText(bx, "Check Mark", "✓", fonts.bold, 11, C.white);
    addText(cr, "Checkbox Label", ci[0], fonts.regular, 14, C.inkPrimary);
  }

  addDivider(fSide, "Filter Divider");
  const fg2 = boxFrame("Group / Bahan Tambahan", "VERTICAL", { gap: 8 });
  place(fSide, fg2, "FILL", "HUG");
  addText(fg2, "Group Legend", "Bahan tambahan di dapur", fonts.semibold, 14, C.inkPrimary);
  const pr1 = boxFrame("Pantry Row 1", "HORIZONTAL", { gap: 8 });
  place(fg2, pr1, "FILL", "HUG");
  addChip(pr1, "Garam", true);
  addChip(pr1, "Bawang", true);
  const pr2 = boxFrame("Pantry Row 2", "HORIZONTAL", { gap: 8 });
  place(fg2, pr2, "FILL", "HUG");
  addChip(pr2, "Minyak", true);
  addChip(pr2, "Kecap", false);
  addChip(pr2, "Cabai", false);

  const s3Right = boxFrame("Recipes Content Area", "VERTICAL", { gap: 18 });
  place(s3Layout, s3Right, "FILL", "HUG");
  const tb = boxFrame("Recipes Toolbar", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "CENTER" });
  place(s3Right, tb, "FILL", "HUG");
  const sInp = boxFrame("Search Input", "HORIZONTAL", {
    counterAlign: "CENTER",
    px: 14,
    py: 11,
    radius: 8,
    fills: solid(C.bgSurface),
    stroke: C.borderControl
  });
  sInp.resize(320, 42);
  sInp.primaryAxisSizingMode = "FIXED";
  sInp.counterAxisSizingMode = "FIXED";
  place(tb, sInp, "FIXED", "FIXED");
  addText(sInp, "Search Placeholder", "Cari resep atau bahan...", fonts.regular, 14, C.inkSecondary);
  addText(tb, "Result Count", "Menampilkan 3 resep", fonts.regular, 14, C.inkSecondary);

  const cardsRow = boxFrame("Recipe Cards Grid", "HORIZONTAL", { gap: 20 });
  place(s3Right, cardsRow, "FILL", "HUG");
  const cardOpenButtons = [];
  for (const rc of [
    ["Sayur Bening Bayam Wortel", "Kecocokan 100% (3/3 bahan)", "20 menit, Mudah, 3 porsi"],
    ["Tumis Bayam Tomat Bawang", "Kecocokan 100% (2/2 bahan)", "15 menit, Mudah, 2 porsi"],
    ["Sup Wortel Tomat Rumahan", "Kecocokan 100% (2/2 bahan)", "25 menit, Mudah, 3 porsi"]
  ]) {
    const rCard = boxFrame("Recipe Card / " + rc[0], "VERTICAL", {
      p: 16,
      gap: 14,
      radius: 14,
      fills: solid(C.bgSurface),
      stroke: C.borderSubtle
    });
    place(cardsRow, rCard, "FILL", "HUG");
    const slot = boxFrame("Empty Photo Slot", "VERTICAL", {
      primaryAlign: "CENTER",
      counterAlign: "CENTER",
      py: 54,
      px: 16,
      radius: 10,
      fills: solid(C.bgSage),
      stroke: C.borderSubtle
    });
    place(rCard, slot, "FILL", "HUG");
    addText(slot, "Slot Label", "Foto hidangan belum tersedia", fonts.regular, 13, C.inkSecondary);
    const cb = boxFrame("Card Body", "VERTICAL", { gap: 8 });
    place(rCard, cb, "FILL", "HUG");
    addBadge(cb, "Match Badge", rc[1], "mint");
    addText(cb, "Recipe Title", rc[0], fonts.semibold, 17, C.inkPrimary, { fillWidth: true, lineHeight: 130 });
    addText(cb, "Recipe Meta", rc[2], fonts.regular, 13, C.inkSecondary, { fillWidth: true });
    cardOpenButtons.push(addButton(rCard, "Button / Lihat resep", "Lihat resep", "primaryBlock", true));
  }

  // 4. DETAIL RESEP (3 KOLOM SEJAJAR RATA ATAS-BAWAH + VIDEO YOUTUBE)
  const s4 = makeScreen("04 - Detail Resep", startX + STEP_X * 3);
  const nav4 = addHeader(s4, "resep");
  const s4Body = boxFrame("Main Content", "VERTICAL", { px: 160, pt: 36, pb: 64, gap: 24 });
  place(s4, s4Body, "FILL", "HUG");

  const s4NavRow = boxFrame("Detail Top Actions", "HORIZONTAL", {
    primaryAlign: "SPACE_BETWEEN",
    counterAlign: "CENTER"
  });
  place(s4Body, s4NavRow, "FILL", "HUG");
  const s4BackBtn = addButton(s4NavRow, "Button / Kembali ke daftar resep", "← Kembali ke daftar resep", "outline", true);
  addButton(s4NavRow, "Button / Simpan resep", "Simpan resep", "outline", true);

  const s4Grid = boxFrame("Detail 3-Column Grid", "HORIZONTAL", { gap: 24 });
  place(s4Body, s4Grid, "FILL", "HUG");

  const col1 = boxFrame("Column 1 / Ringkasan & Video", "VERTICAL", { primaryAlign: "SPACE_BETWEEN", gap: 16 });
  place(s4Grid, col1, "FILL", "HUG");
  const c1Top = boxFrame("Summary Top", "VERTICAL", { gap: 14 });
  place(col1, c1Top, "FILL", "HUG");
  addBadge(c1Top, "Match Badge", "Kecocokan 100% (3 dari 3 bahan utama)", "mint");
  addText(c1Top, "Recipe Title H1", "Sayur Bening Bayam Wortel", fonts.semibold, 36, C.inkPrimary, {
    fillWidth: true,
    lineHeight: 114,
    letterSpacing: -3
  });
  addText(
    c1Top,
    "Recipe Subtitle",
    "Sayur bening segar dengan irisan wortel manis, tomat, dan aroma bawang rumahan.",
    fonts.regular,
    15,
    C.inkSecondary,
    { fillWidth: true, lineHeight: 155 }
  );
  const mGrid = boxFrame("Meta Specs Row", "HORIZONTAL", { gap: 10 });
  place(c1Top, mGrid, "FILL", "HUG");
  for (const m of [
    ["Durasi", "20 menit"],
    ["Porsi", "3 porsi"],
    ["Tingkat", "Mudah"]
  ]) {
    const mb = boxFrame("Meta / " + m[0], "VERTICAL", {
      px: 12,
      py: 10,
      gap: 3,
      radius: 8,
      fills: solid(C.bgSurface),
      stroke: C.borderSubtle
    });
    place(mGrid, mb, "FILL", "HUG");
    addText(mb, "Meta Label", m[0], fonts.regular, 12, C.inkSecondary);
    addText(mb, "Meta Value", m[1], fonts.semibold, 14, C.inkPrimary);
  }

  const ytPanel = boxFrame("Panel / Video Tutorial YouTube", "VERTICAL", {
    p: 16,
    gap: 12,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  place(col1, ytPanel, "FILL", "HUG");
  const ytHead = boxFrame("Video Header", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "CENTER" });
  place(ytPanel, ytHead, "FILL", "HUG");
  addText(ytHead, "Video Section Title", "Video tutorial YouTube", fonts.semibold, 15, C.inkPrimary);
  const ytExtLink = addText(ytHead, "Link / Buka di YouTube", "Buka di YouTube ↗", fonts.semibold, 13, C.brandInk, {
    underline: true
  });
  const ytPlayer = boxFrame("YouTube 16:9 Player", "VERTICAL", {
    primaryAlign: "CENTER",
    counterAlign: "CENTER",
    py: 48,
    px: 20,
    radius: 10,
    fills: solid(C.videoDark)
  });
  place(ytPanel, ytPlayer, "FILL", "HUG");
  const playBtn = boxFrame("YouTube Play Button", "HORIZONTAL", {
    primaryAlign: "CENTER",
    counterAlign: "CENTER",
    px: 20,
    py: 11,
    radius: 12,
    fills: solid(C.ytRed)
  });
  place(ytPlayer, playBtn, "HUG", "HUG");
  addText(playBtn, "Play Icon", "▶", fonts.bold, 16, C.white);
  addText(
    ytPanel,
    "Video Caption",
    "Sayur Bayam Wortel Bening Ala Dapur Diizah (Dapur Diza)",
    fonts.regular,
    13,
    C.inkSecondary,
    { fillWidth: true, lineHeight: 145 }
  );

  const col2 = boxFrame("Column 2 / Bahan-bahan", "VERTICAL", {
    primaryAlign: "SPACE_BETWEEN",
    p: 24,
    gap: 18,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  place(s4Grid, col2, "FILL", "HUG");
  const c2Top = boxFrame("Ingredients Top Group", "VERTICAL", { gap: 14 });
  place(col2, c2Top, "FILL", "HUG");
  addText(c2Top, "Section Heading H2", "Bahan-bahan", fonts.semibold, 20, C.inkPrimary);
  const sWrap = boxFrame("Ingredients Spec List", "VERTICAL", { gap: 0 });
  place(c2Top, sWrap, "FILL", "HUG");
  const dIngs = [
    ["Bayam segar", "1 ikat sedang"],
    ["Wortel kupas", "1 buah"],
    ["Tomat merah", "1 buah"],
    ["Bawang merah & putih", "4 siung"],
    ["Garam halus", "1 sdt"],
    ["Air bersih", "700 ml"]
  ];
  dIngs.forEach((di, idx) => {
    const sr = boxFrame("Spec Row / " + di[0], "HORIZONTAL", {
      primaryAlign: "SPACE_BETWEEN",
      counterAlign: "CENTER",
      py: 11
    });
    place(sWrap, sr, "FILL", "HUG");
    const li = boxFrame("Name + Status", "HORIZONTAL", { counterAlign: "CENTER", gap: 8 });
    place(sr, li, "HUG", "HUG");
    addText(li, "Ingredient Name", di[0], fonts.medium, 14, C.inkPrimary);
    addBadge(li, "Availability Badge", "Tersedia", "mint");
    addText(sr, "Quantity Text", di[1], fonts.regular, 14, C.inkSecondary);
    if (idx < dIngs.length - 1) addDivider(sWrap, "Row Divider");
  });

  const tipsBox = boxFrame("Box / Tips Dapur", "VERTICAL", {
    p: 14,
    gap: 5,
    radius: 8,
    fills: solid(C.bgSage),
    stroke: C.borderSubtle
  });
  place(col2, tipsBox, "FILL", "HUG");
  addText(tipsBox, "Tips Title", "Tips dapur", fonts.semibold, 14, C.brandInk);
  addText(
    tipsBox,
    "Tips Content",
    "Masukkan daun bayam paling akhir dan masak tidak lebih dari 2 menit agar warna hijaunya tetap segar.",
    fonts.regular,
    13,
    C.inkPrimary,
    { fillWidth: true, lineHeight: 150 }
  );

  const col3 = boxFrame("Column 3 / Langkah Memasak", "VERTICAL", {
    p: 24,
    gap: 12,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  place(s4Grid, col3, "FILL", "HUG");
  addText(col3, "Section Heading H2", "Langkah memasak lengkap", fonts.semibold, 20, C.inkPrimary);
  addText(col3, "Steps Helper Hint", "Klik langkah untuk menandai tahap yang sudah selesai.", fonts.regular, 13, C.inkSecondary, {
    fillWidth: true
  });
  const stWrap = boxFrame("Steps List", "VERTICAL", { gap: 10, pt: 4 });
  place(col3, stWrap, "FILL", "HUG");
  [
    "Petik daun bayam segar dari batangnya lalu cuci bersih di bawah air mengalir. Kupas wortel, iris bulat 0,5 cm, dan belah tomat.",
    "Iris tipis bawang merah dan putih. Tuang 700 ml air ke panci bersih, nyalakan kompor api sedang hingga air mendidih.",
    "Masukkan irisan bawang ke air mendidih, rebus 2 menit sampai harum.",
    "Masukkan wortel terlebih dahulu, rebus 4 sampai 5 menit hingga mulai empuk.",
    "Masukkan daun bayam dan tomat pada api sedang-kecil, aduk perlahan hingga terendam kuah.",
    "Tambahkan 1 sdt garam, koreksi rasa 1 sampai 2 menit hingga bayam layu segar, matikan api dan sajikan."
  ].forEach((tx, idx) => {
    const ns = "0" + (idx + 1);
    const sc = boxFrame("Step " + ns, "HORIZONTAL", {
      px: 12,
      py: 10,
      gap: 12,
      radius: 8,
      fills: solid(C.bgPage),
      stroke: C.borderSubtle
    });
    place(stWrap, sc, "FILL", "HUG");
    addText(sc, "Step Number", ns, fonts.mono, 13, C.brandInk);
    addText(sc, "Step Instruction", tx, fonts.regular, 13, C.inkPrimary, { fillWidth: true, lineHeight: 150 });
  });

  col1.layoutSizingVertical = "FILL";
  col2.layoutSizingVertical = "FILL";

  // 5. MODAL MASUK (OVERLAY)
  const s5 = boxFrame("05 - Modal Masuk (Overlay)", "VERTICAL", {
    p: 24,
    gap: 16,
    radius: 14,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle,
    shadow: true
  });
  s5.resize(440, 100);
  s5.primaryAxisSizingMode = "AUTO";
  s5.counterAxisSizingMode = "FIXED";
  s5.x = startX;
  s5.y = 1040;
  figma.currentPage.appendChild(s5);

  const mHead = boxFrame("Modal Header", "HORIZONTAL", { primaryAlign: "SPACE_BETWEEN", counterAlign: "CENTER" });
  place(s5, mHead, "FILL", "HUG");
  addText(mHead, "Modal Title", "Masuk ke DapurVision", fonts.semibold, 20, C.inkPrimary);
  const mCloseBtn = boxFrame("Button / Close Modal", "HORIZONTAL", {
    primaryAlign: "CENTER",
    counterAlign: "CENTER",
    radius: 8,
    fills: solid(C.bgSurface),
    stroke: C.borderSubtle
  });
  mCloseBtn.resize(40, 40);
  mCloseBtn.primaryAxisSizingMode = "FIXED";
  mCloseBtn.counterAxisSizingMode = "FIXED";
  place(mHead, mCloseBtn, "FIXED", "FIXED");
  addText(mCloseBtn, "Close Icon", "×", fonts.regular, 20, C.inkPrimary);
  addText(
    s5,
    "Modal Description",
    "Masuk dengan nama panggilan untuk menyimpan daftar resep favorit di peramban ini.",
    fonts.regular,
    14,
    C.inkSecondary,
    { fillWidth: true, lineHeight: 150 }
  );
  for (const fl of [
    ["Nama panggilan", "Nama kamu"],
    ["Email", "nama@contoh.com"]
  ]) {
    const fg = boxFrame("Field / " + fl[0], "VERTICAL", { gap: 6 });
    place(s5, fg, "FILL", "HUG");
    addText(fg, "Field Label", fl[0], fonts.semibold, 13, C.inkPrimary);
    const ip = boxFrame("Input Box", "HORIZONTAL", {
      counterAlign: "CENTER",
      px: 12,
      py: 11,
      radius: 8,
      fills: solid(C.bgSurface),
      stroke: C.borderControl
    });
    place(fg, ip, "FILL", "HUG");
    addText(ip, "Placeholder", fl[1], fonts.regular, 14, C.inkSecondary);
  }
  const mAct = boxFrame("Modal Actions", "HORIZONTAL", { primaryAlign: "MAX", counterAlign: "CENTER", pt: 6, gap: 10 });
  place(s5, mAct, "FILL", "HUG");
  const mCancelBtn = addButton(mAct, "Button / Batal", "Batal", "outline", false);
  const mSubmitBtn = addButton(mAct, "Button / Lanjutkan", "Lanjutkan", "primary", false);

  // PROTOTYPE CONNECTIONS
  async function setReaction(node, reactionList) {
    if (!node) return;
    try {
      if (node.setReactionsAsync) {
        await node.setReactionsAsync(reactionList);
      } else {
        node.reactions = reactionList;
      }
    } catch (_) {
      try {
        node.reactions = reactionList;
      } catch (_2) {}
    }
  }

  async function linkTo(src, dst, navMode, dur) {
    await setReaction(src, [
      {
        trigger: { type: "ON_CLICK" },
        actions: [
          {
            type: "NODE",
            destinationId: dst.id,
            navigation: navMode || "NAVIGATE",
            transition: {
              type: navMode === "OVERLAY" ? "DISSOLVE" : "SMART_ANIMATE",
              easing: { type: "EASE_OUT" },
              duration: dur || 0.28
            }
          }
        ]
      }
    ]);
  }

  for (const entry of [
    { sc: s1, nv: nav1 },
    { sc: s2, nv: nav2 },
    { sc: s3, nv: nav3 },
    { sc: s4, nv: nav4 }
  ]) {
    if (entry.sc !== s1) {
      await linkTo(entry.nv.brand, s1, "NAVIGATE", 0.26);
      await linkTo(entry.nv.tabBeranda, s1, "NAVIGATE", 0.26);
    }
    if (entry.sc !== s2) await linkTo(entry.nv.tabAnalisis, s2, "NAVIGATE", 0.26);
    if (entry.sc !== s3) await linkTo(entry.nv.tabResep, s3, "NAVIGATE", 0.26);
    await linkTo(entry.nv.loginBtn, s5, "OVERLAY", 0.22);
  }

  await linkTo(s1StartBtn, s2, "NAVIGATE", 0.3);
  await linkTo(s2BackBtn, s1, "NAVIGATE", 0.26);
  await linkTo(s2YoloBtn, s3, "NAVIGATE", 0.32);
  await linkTo(s2GenBtn, s3, "NAVIGATE", 0.32);
  await linkTo(s3BackBtn, s2, "NAVIGATE", 0.26);
  await linkTo(s3KoreksiBtn, s2, "NAVIGATE", 0.26);
  for (const btn of cardOpenButtons) {
    await linkTo(btn, s4, "NAVIGATE", 0.3);
  }
  await linkTo(s4BackBtn, s3, "NAVIGATE", 0.26);
  await setReaction(ytExtLink, [
    {
      trigger: { type: "ON_CLICK" },
      actions: [
        {
          type: "URL",
          url: "https://www.youtube.com/results?search_query=cara+memasak+resep+sayur+bening+bayam+wortel"
        }
      ]
    }
  ]);

  for (const closeEl of [mCloseBtn, mCancelBtn, mSubmitBtn]) {
    await setReaction(closeEl, [{ trigger: { type: "ON_CLICK" }, actions: [{ type: "CLOSE" }] }]);
  }

  figma.currentPage.flowStartingPoints = [{ nodeId: s1.id, name: "Alur Utama DapurVision" }];
  figma.viewport.scrollAndZoomIntoView([s1, s2, s3, s4, s5]);

  try {
    figma.notify("DapurVision selesai dibuat (5 layar + Prototype)!");
  } catch (_) {}
})();
