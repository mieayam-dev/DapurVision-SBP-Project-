/* Pure YOLOv8 Browser Inference Engine (onnxruntime-web)
 * Runs the user's trained YOLOv8 weights (best.onnx + best_bumbu.onnx)
 * directly in the browser without calling any external Vision AI API.
 */
(() => {
  const ORT_VERSION = "1.20.1";
  const ORT_CDN_BASE = `https://cdn.jsdelivr.net/npm/onnxruntime-web@${ORT_VERSION}/dist/`;
  const CACHE_NAME = "dapurvision-yolo-onnx-v1";

  let manifestCache = null;
  let sessionsCache = null;
  let loadingPromise = null;

  function loadOrtScript() {
    if (window.ort) return Promise.resolve(window.ort);
    return new Promise((resolve, reject) => {
      const existing = document.querySelector('script[data-ort-runtime="true"]');
      if (existing) {
        existing.addEventListener("load", () => resolve(window.ort), { once: true });
        existing.addEventListener("error", () => reject(new Error("Gagal memuat onnxruntime-web.")), {
          once: true
        });
        return;
      }
      const script = document.createElement("script");
      script.src = `${ORT_CDN_BASE}ort.min.js`;
      script.async = true;
      script.dataset.ortRuntime = "true";
      script.onload = () => {
        if (window.ort) resolve(window.ort);
        else reject(new Error("Runtime onnxruntime-web tidak tersedia."));
      };
      script.onerror = () => reject(new Error("Gagal mengunduh onnxruntime-web dari CDN."));
      document.head.appendChild(script);
    });
  }

  async function fetchModelBuffer(url) {
    if (typeof caches !== "undefined") {
      try {
        const cache = await caches.open(CACHE_NAME);
        const cached = await cache.match(url);
        if (cached && cached.ok) {
          return await cached.arrayBuffer();
        }
        const fresh = await fetch(url);
        if (!fresh.ok) {
          throw new Error(`Model ${url} gagal dimuat (HTTP ${fresh.status}).`);
        }
        cache.put(url, fresh.clone()).catch(() => {});
        return await fresh.arrayBuffer();
      } catch {
        // Fallback to direct fetch if Cache Storage is restricted
      }
    }
    const resp = await fetch(url);
    if (!resp.ok) {
      throw new Error(`Model ${url} gagal dimuat (HTTP ${resp.status}).`);
    }
    return await resp.arrayBuffer();
  }

  async function ensureModelsLoaded(onProgress) {
    if (sessionsCache && manifestCache) {
      return { manifest: manifestCache, sessions: sessionsCache };
    }
    if (loadingPromise) {
      return loadingPromise;
    }

    loadingPromise = (async () => {
      if (onProgress) onProgress("Menyiapkan runtime YOLOv8 ONNX...");
      const ort = await loadOrtScript();
      ort.env.wasm.wasmPaths = ORT_CDN_BASE;
      ort.env.wasm.numThreads = 1;
      ort.env.wasm.simd = true;

      const metaResp = await fetch("models/metadata.json", { cache: "no-store" });
      if (!metaResp.ok) {
        throw new Error("File models/metadata.json tidak ditemukan.");
      }
      const manifest = await metaResp.json();
      const loaded = [];

      for (let idx = 0; idx < manifest.models.length; idx += 1) {
        const meta = manifest.models[idx];
        if (onProgress) {
          onProgress(
            `Memuat model YOLOv8 ${idx + 1}/${manifest.models.length} (${meta.name}, ${meta.sizeMB} MB)...`
          );
        }
        const buffer = await fetchModelBuffer(meta.url);
        const session = await ort.InferenceSession.create(buffer, {
          executionProviders: ["wasm"],
          graphOptimizationLevel: "all"
        });
        loaded.push({ meta, session });
      }

      manifestCache = manifest;
      sessionsCache = loaded;
      return { manifest, sessions: loaded };
    })();

    try {
      return await loadingPromise;
    } catch (err) {
      loadingPromise = null;
      throw err;
    }
  }

  function loadImageElement(dataUrl) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve(img);
      img.onerror = () => reject(new Error("Gambar tidak dapat dibaca oleh browser."));
      img.src = dataUrl;
    });
  }

  function preprocessLetterbox(img, imgsz) {
    const origW = img.naturalWidth || img.width;
    const origH = img.naturalHeight || img.height;
    const scale = Math.min(imgsz / origW, imgsz / origH);
    const newW = Math.round(origW * scale);
    const newH = Math.round(origH * scale);
    const padX = Math.floor((imgsz - newW) / 2);
    const padY = Math.floor((imgsz - newH) / 2);

    const canvas = document.createElement("canvas");
    canvas.width = imgsz;
    canvas.height = imgsz;
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.fillStyle = "rgb(114, 114, 114)";
    ctx.fillRect(0, 0, imgsz, imgsz);
    ctx.drawImage(img, padX, padY, newW, newH);

    const rgba = ctx.getImageData(0, 0, imgsz, imgsz).data;
    const area = imgsz * imgsz;
    const input = new Float32Array(3 * area);
    for (let i = 0; i < area; i += 1) {
      const p = i * 4;
      input[i] = rgba[p] / 255.0;
      input[area + i] = rgba[p + 1] / 255.0;
      input[2 * area + i] = rgba[p + 2] / 255.0;
    }

    return { input, origW, origH, scale, padX, padY };
  }

  function computeIoU(a, b) {
    const ix1 = Math.max(a.x1, b.x1);
    const iy1 = Math.max(a.y1, b.y1);
    const ix2 = Math.min(a.x2, b.x2);
    const iy2 = Math.min(a.y2, b.y2);
    const iw = Math.max(0, ix2 - ix1);
    const ih = Math.max(0, iy2 - iy1);
    const inter = iw * ih;
    if (inter <= 0) return 0;
    const areaA = Math.max(0, a.x2 - a.x1) * Math.max(0, a.y2 - a.y1);
    const areaB = Math.max(0, b.x2 - b.x1) * Math.max(0, b.y2 - b.y1);
    const denom = areaA + areaB - inter;
    return denom > 0 ? inter / denom : 0;
  }

  function decodeYoloOutput(tensor, meta, prep, confThreshold, iouThreshold) {
    const dims = tensor.dims;
    const data = tensor.data;
    const channels = dims[1];
    const anchors = dims[2];
    const numClasses = channels - 4;
    const labels = meta.labels || [];
    const { origW, origH, scale, padX, padY } = prep;

    const rawBoxes = [];
    for (let i = 0; i < anchors; i += 1) {
      let bestCls = -1;
      let bestScore = confThreshold;
      for (let c = 0; c < numClasses; c += 1) {
        const score = data[(4 + c) * anchors + i];
        if (score > bestScore) {
          bestScore = score;
          bestCls = c;
        }
      }
      if (bestCls < 0) continue;

      const cx = data[i];
      const cy = data[anchors + i];
      const bw = data[2 * anchors + i];
      const bh = data[3 * anchors + i];

      const x1 = Math.max(0, Math.min(origW, (cx - bw / 2 - padX) / scale));
      const y1 = Math.max(0, Math.min(origH, (cy - bh / 2 - padY) / scale));
      const x2 = Math.max(0, Math.min(origW, (cx + bw / 2 - padX) / scale));
      const y2 = Math.max(0, Math.min(origH, (cy + bh / 2 - padY) / scale));
      if (x2 <= x1 + 1 || y2 <= y1 + 1) continue;

      const label = labels[bestCls] || `Kelas ${bestCls}`;
      rawBoxes.push({ x1, y1, x2, y2, label, conf: bestScore });
    }

    rawBoxes.sort((a, b) => b.conf - a.conf);
    const kept = [];
    for (const box of rawBoxes) {
      const dup = kept.some((k) => {
        const iou = computeIoU(k, box);
        const sameLabel = k.label.toLowerCase() === box.label.toLowerCase();
        return iou > (sameLabel ? iouThreshold : 0.55);
      });
      if (!dup) kept.push(box);
    }
    return kept;
  }

  async function detectDataUrl(photoDataUrl, options = {}) {
    const onProgress = typeof options.onProgress === "function" ? options.onProgress : null;
    const { manifest, sessions } = await ensureModelsLoaded(onProgress);

    const imgsz = manifest.imgsz || 640;
    const confThreshold = options.confThreshold || manifest.confThreshold || 0.40;
    const iouThreshold = options.iouThreshold || manifest.iouThreshold || 0.45;

    if (onProgress) onProgress("Menjalankan deteksi objek YOLOv8...");
    const img = await loadImageElement(photoDataUrl);
    const prep = preprocessLetterbox(img, imgsz);
    const inputTensor = new window.ort.Tensor("float32", prep.input, [1, 3, imgsz, imgsz]);

    const allBoxes = [];
    for (let idx = 0; idx < sessions.length; idx += 1) {
      const { meta, session } = sessions[idx];
      const inputName = session.inputNames[0];
      const results = await session.run({ [inputName]: inputTensor });
      const outputName = session.outputNames[0];
      const decoded = decodeYoloOutput(
        results[outputName],
        meta,
        prep,
        confThreshold,
        iouThreshold
      );
      allBoxes.push(...decoded);
    }

    // Cross-model deduplication (suppress same-class duplicates and conflicting labels on the same object)
    allBoxes.sort((a, b) => b.conf - a.conf);
    const merged = [];
    for (const cand of allBoxes) {
      const dup = merged.some((k) => {
        const iou = computeIoU(k, cand);
        const sameLabel = k.label.toLowerCase() === cand.label.toLowerCase();
        return iou > (sameLabel ? 0.45 : 0.55);
      });
      if (!dup) merged.push(cand);
    }

    const bestByName = new Map();
    const normalizedBoxes = merged.map((b) => {
      const prev = bestByName.get(b.label);
      if (prev === undefined || b.conf > prev) {
        bestByName.set(b.label, b.conf);
      }
      return {
        name: b.label,
        confidence: Number(b.conf.toFixed(4)),
        box_2d: [
          Math.round((b.y1 / prep.origH) * 1000),
          Math.round((b.x1 / prep.origW) * 1000),
          Math.round((b.y2 / prep.origH) * 1000),
          Math.round((b.x2 / prep.origW) * 1000)
        ]
      };
    });

    const detections = Array.from(bestByName.entries())
      .map(([name, confidence]) => ({ name, confidence: Number(confidence.toFixed(4)) }))
      .sort((a, b) => b.confidence - a.confidence);

    const modelLabel = manifest.models.map((m) => m.name).join(" + ");
    return {
      detections,
      boxes: normalizedBoxes,
      annotatedImage: "",
      ignoredNonFoodCount: 0,
      model: `${modelLabel} (ONNX)`,
      detectionEngine: "yolov8-onnx-browser",
      isCustomModel: true
    };
  }

  window.DapurYoloOnnx = {
    detectDataUrl,
    preload: ensureModelsLoaded
  };
})();
