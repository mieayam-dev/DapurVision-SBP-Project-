(() => {
  const {
    QUICK_INGREDIENTS,
    PANTRY_ITEMS,
    normalizeIngredient,
    scoreRecipe
  } = window.DAPURVISION_DATA;

  const STORAGE_KEYS = {
    savedRecipes: "dapurvision_saved_recipes",
    account: "dapurvision_account"
  };

  const state = {
    currentView: "beranda",
    currentRecipeId: null,
    backendOnline: null,
    detectionEngine: "yolov8-local",
    visionConfigured: false,
    lastDetectMode: "vision",
    lastScannedPhoto: "",
    aiConfigured: false,
    aiProvider: null,
    photoFile: null,
    photoDataUrl: "",
    annotatedDataUrl: "",
    showAnnotated: false,
    ingredients: [],
    editingIngredientId: null,
    generatedRecipes: [],
    recipesProviderLabel: "",
    recipesLoading: false,
    recipesError: "",
    recipesStale: false,
    filters: {
      availableOnly: false,
      under30: false,
      easyOnly: false,
      savedOnly: false,
      search: "",
      pantry: new Set(["garam", "bawang", "minyak"])
    },
    savedRecipesMap: {},
    pendingSaveRecipe: null,
    completedSteps: {},
    account: loadAccount()
  };

  const els = {
    views: document.querySelectorAll(".view"),
    navLinks: document.querySelectorAll("[data-nav]"),
    mainNav: document.querySelector(".main-nav"),
    navIndicator: document.getElementById("nav-indicator"),
    mobileMenuBtn: document.getElementById("mobile-menu-btn"),
    mobileDrawer: document.getElementById("mobile-drawer"),
    announcer: document.getElementById("live-announcer"),
    accountBtn: document.getElementById("account-btn"),

    backendStatus: document.getElementById("backend-status"),
    analysisDropzone: document.getElementById("analysis-dropzone"),
    analysisFileInput: document.getElementById("analysis-file-input"),
    previewEmpty: document.getElementById("preview-empty"),
    previewLoaded: document.getElementById("preview-loaded"),
    previewImage: document.getElementById("preview-image"),
    previewFilename: document.getElementById("preview-filename"),
    clearPhotoBtn: document.getElementById("clear-photo-btn"),
    toggleAnnotatedBtn: document.getElementById("toggle-annotated-btn"),
    runVisionBtn: document.getElementById("run-vision-btn"),
    runYoloBtn: document.getElementById("run-yolo-btn"),
    yoloHint: document.getElementById("yolo-hint"),
    analysisLoading: document.getElementById("analysis-loading"),
    analysisSuccess: document.getElementById("analysis-success"),
    analysisSuccessTitle: document.getElementById("analysis-success-title"),
    analysisSuccessDesc: document.getElementById("analysis-success-desc"),
    analysisError: document.getElementById("analysis-error"),
    analysisErrorTitle: document.getElementById("analysis-error-title"),
    analysisErrorDesc: document.getElementById("analysis-error-desc"),
    retryYoloBtn: document.getElementById("retry-yolo-btn"),

    ingredientCount: document.getElementById("ingredient-count"),
    clearIngredientsBtn: document.getElementById("clear-ingredients-btn"),
    ingredientsEmpty: document.getElementById("ingredients-empty"),
    ingredientsList: document.getElementById("ingredients-list"),
    manualForm: document.getElementById("manual-ingredient-form"),
    manualInput: document.getElementById("manual-ingredient-input"),
    manualError: document.getElementById("manual-ingredient-error"),
    quickPicksList: document.getElementById("quick-picks-list"),
    findRecipesBtn: document.getElementById("find-recipes-btn"),

    recipesHeading: document.getElementById("recipes-heading"),
    activeSummary: document.getElementById("active-ingredients-summary"),
    recipesProviderNote: document.getElementById("recipes-provider-note"),
    regenerateRecipesBtn: document.getElementById("regenerate-recipes-btn"),
    recipesLocked: document.getElementById("recipes-locked"),
    recipesLoading: document.getElementById("recipes-loading"),
    recipesAiError: document.getElementById("recipes-ai-error"),
    recipesAiErrorTitle: document.getElementById("recipes-ai-error-title"),
    recipesAiErrorDesc: document.getElementById("recipes-ai-error-desc"),
    retryRecipesBtn: document.getElementById("retry-recipes-btn"),
    recipesLayout: document.getElementById("recipes-layout"),
    filterAvailable: document.getElementById("filter-available"),
    filterUnder30: document.getElementById("filter-under-30"),
    filterEasy: document.getElementById("filter-easy"),
    filterSaved: document.getElementById("filter-saved"),
    pantryFilterList: document.getElementById("pantry-filter-list"),
    resetFiltersBtn: document.getElementById("reset-filters-btn"),
    emptyResetBtn: document.getElementById("empty-reset-btn"),
    recipeSearch: document.getElementById("recipe-search"),
    recipesResultCount: document.getElementById("recipes-result-count"),
    recipesGrid: document.getElementById("recipes-grid"),
    recipesEmpty: document.getElementById("recipes-empty"),

    backToRecipesBtn: document.getElementById("back-to-recipes-btn"),
    saveRecipeBtn: document.getElementById("save-recipe-btn"),
    detailMatchLabel: document.getElementById("detail-match-label"),
    detailTitle: document.getElementById("detail-title"),
    detailSubtitle: document.getElementById("detail-subtitle"),
    detailTime: document.getElementById("detail-time"),
    detailServings: document.getElementById("detail-servings"),
    detailDifficulty: document.getElementById("detail-difficulty"),
    detailYoutubeLink: document.getElementById("detail-youtube-link"),
    detailVideoEmbedWrap: document.getElementById("detail-video-embed-wrap"),
    detailVideoIframe: document.getElementById("detail-video-iframe"),
    detailVideoCaption: document.getElementById("detail-video-caption"),
    detailIngredientsList: document.getElementById("detail-ingredients-list"),
    detailStepsList: document.getElementById("detail-steps-list"),
    detailTipsBox: document.getElementById("detail-tips-box"),
    detailTipsText: document.getElementById("detail-tips-text"),

    loginDialog: document.getElementById("login-dialog"),
    loginTitle: document.getElementById("login-title"),
    closeLoginBtn: document.getElementById("close-login-btn"),
    cancelLoginBtn: document.getElementById("cancel-login-btn"),
    cancelRegisterBtn: document.getElementById("cancel-register-btn"),
    loginFormWrap: document.getElementById("login-form-wrap"),
    authTabLogin: document.getElementById("auth-tab-login"),
    authTabRegister: document.getElementById("auth-tab-register"),
    authNotice: document.getElementById("auth-notice"),
    authServerError: document.getElementById("auth-server-error"),
    loginForm: document.getElementById("login-form"),
    loginUsername: document.getElementById("login-username"),
    loginPassword: document.getElementById("login-password"),
    loginUsernameError: document.getElementById("login-username-error"),
    loginPasswordError: document.getElementById("login-password-error"),
    toggleLoginPassword: document.getElementById("toggle-login-password"),
    loginSubmitBtn: document.getElementById("login-submit-btn"),
    switchToRegisterBtn: document.getElementById("switch-to-register-btn"),
    registerForm: document.getElementById("register-form"),
    regFirstName: document.getElementById("reg-first-name"),
    regLastName: document.getElementById("reg-last-name"),
    regUsername: document.getElementById("reg-username"),
    regPassword: document.getElementById("reg-password"),
    regFirstNameError: document.getElementById("reg-first-name-error"),
    regLastNameError: document.getElementById("reg-last-name-error"),
    regUsernameError: document.getElementById("reg-username-error"),
    regPasswordError: document.getElementById("reg-password-error"),
    toggleRegPassword: document.getElementById("toggle-reg-password"),
    registerSubmitBtn: document.getElementById("register-submit-btn"),
    switchToLoginBtn: document.getElementById("switch-to-login-btn"),
    accountSignedIn: document.getElementById("account-signed-in"),
    accountDisplayName: document.getElementById("account-display-name"),
    accountDisplayUsername: document.getElementById("account-display-username"),
    accountSavedCount: document.getElementById("account-saved-count"),
    accountSavedEmpty: document.getElementById("account-saved-empty"),
    accountSavedList: document.getElementById("account-saved-list"),
    accountOpenSavedPage: document.getElementById("account-open-saved-page"),
    logoutBtn: document.getElementById("logout-btn"),
    doneAccountBtn: document.getElementById("done-account-btn")
  };

  function loadSavedRecipesMap() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.savedRecipes);
      const parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : {};
    } catch {
      return {};
    }
  }

  function persistSavedRecipes() {
    try {
      localStorage.setItem(STORAGE_KEYS.savedRecipes, JSON.stringify(state.savedRecipesMap));
    } catch {
      // Ignore storage quota errors in restricted browsing modes.
    }
  }

  function loadAccount() {
    try {
      const raw = localStorage.getItem(STORAGE_KEYS.account);
      const parsed = raw ? JSON.parse(raw) : null;
      if (parsed && parsed.user && parsed.user.username && parsed.token) {
        return parsed;
      }
      return null;
    } catch {
      return null;
    }
  }

  function persistAccount() {
    try {
      if (state.account) {
        localStorage.setItem(STORAGE_KEYS.account, JSON.stringify(state.account));
      } else {
        localStorage.removeItem(STORAGE_KEYS.account);
      }
    } catch {
      // Ignore storage errors in restricted browsing modes.
    }
  }

  function announce(message) {
    els.announcer.textContent = "";
    requestAnimationFrame(() => {
      els.announcer.textContent = message;
    });
  }

  function capitalize(text) {
    if (!text) return "";
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  function getUserIngredientKeySet() {
    return new Set(state.ingredients.map((item) => normalizeIngredient(item.name)));
  }

  function findRecipeById(id) {
    return (
      state.generatedRecipes.find((r) => r.id === id) ||
      state.savedRecipesMap[id] ||
      null
    );
  }

  function setMobileDrawer(open) {
    els.mobileDrawer.hidden = !open;
    els.mobileMenuBtn.setAttribute("aria-expanded", String(open));
  }

  function updateNavIndicator() {
    if (!els.mainNav || !els.navIndicator) return;
    const activeLink = els.mainNav.querySelector('.nav-link[aria-current="page"]');
    if (!activeLink || els.mainNav.offsetParent === null) {
      els.navIndicator.style.opacity = "0";
      return;
    }
    els.navIndicator.style.width = `${activeLink.offsetWidth}px`;
    els.navIndicator.style.transform = `translateX(${activeLink.offsetLeft}px)`;
    els.navIndicator.style.opacity = "1";
  }

  function navigateTo(viewName, recipeId) {
    const allowed = new Set(["beranda", "analisis", "resep", "detail"]);
    let target = allowed.has(viewName) ? viewName : "beranda";

    if (target === "detail") {
      const resolvedId = recipeId || state.currentRecipeId;
      if (!resolvedId || !findRecipeById(resolvedId)) {
        target = "resep";
      } else {
        state.currentRecipeId = resolvedId;
      }
    }

    state.currentView = target;

    els.views.forEach((section) => {
      const isActive = section.dataset.view === target;
      section.hidden = !isActive;
      section.classList.remove("is-entering");
      if (isActive) {
        void section.offsetWidth;
        section.classList.add("is-entering");
      }
    });

    const activeNavKey = target === "detail" ? "resep" : target;
    els.navLinks.forEach((link) => {
      if (link.dataset.nav === activeNavKey) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    });
    updateNavIndicator();
    setMobileDrawer(false);

    const hashTarget = target === "detail" ? `#resep/${state.currentRecipeId}` : `#${target}`;
    if (window.location.hash !== hashTarget) {
      history.replaceState(null, "", hashTarget);
    }

    if (target !== "detail" && els.detailVideoIframe) {
      els.detailVideoIframe.removeAttribute("src");
    }

    if (target === "resep") {
      renderRecipesView();
    } else if (target === "detail") {
      renderDetailView();
    } else if (target === "analisis") {
      renderIngredientsList();
      renderQuickPicks();
    }

    window.scrollTo({ top: 0 });
  }

  function syncFromHash() {
    const raw = window.location.hash.replace(/^#/, "");
    if (!raw || raw === "beranda") {
      navigateTo("beranda");
      return;
    }
    if (raw === "analisis" || raw === "resep") {
      navigateTo(raw);
      return;
    }
    if (raw.startsWith("resep/")) {
      const id = raw.slice("resep/".length);
      if (findRecipeById(id)) {
        navigateTo("detail", id);
        return;
      }
      navigateTo("resep");
      return;
    }
    navigateTo("beranda");
  }

  function createRecipeCard(recipe, score, index = 0) {
    const article = document.createElement("article");
    article.className = "recipe-card";
    article.style.setProperty("--stagger-delay", `${Math.min(index, 5) * 75}ms`);

    const photoSlot = document.createElement("div");
    photoSlot.className = "recipe-photo-slot";
    const ytThumb = recipe.youtubeVideoId
      ? `https://i.ytimg.com/vi/${encodeURIComponent(recipe.youtubeVideoId)}/mqdefault.jpg`
      : "";
    const primaryPhoto = recipe.imageUrl || recipe.imageFallbackUrl || ytThumb;
    const fallbackPhoto = recipe.imageFallbackUrl || ytThumb;

    if (primaryPhoto) {
      photoSlot.classList.add("has-photo");
      const img = document.createElement("img");
      img.className = "recipe-photo-img";
      img.alt = `Foto hidangan ${recipe.title}`;
      img.loading = "lazy";
      img.decoding = "async";
      img.referrerPolicy = "no-referrer";
      let triedFallback = false;
      img.addEventListener("error", () => {
        if (!triedFallback && fallbackPhoto && img.src !== fallbackPhoto) {
          triedFallback = true;
          img.src = fallbackPhoto;
          return;
        }
        photoSlot.classList.remove("has-photo");
        photoSlot.textContent = "Foto hidangan belum tersedia";
      });
      img.src = primaryPhoto;
      photoSlot.appendChild(img);
    } else {
      photoSlot.textContent = "Foto hidangan belum tersedia";
    }
    article.appendChild(photoSlot);

    const body = document.createElement("div");
    body.className = "recipe-card-body";

    const tagsRow = document.createElement("div");
    tagsRow.className = "recipe-card-tags";

    if (score && score.hasInput) {
      const matchTag = document.createElement("span");
      matchTag.className = score.percent >= 70 ? "match-tag" : "match-tag match-tag-warm";
      matchTag.textContent = `Kecocokan ${score.percent}% (${score.matchedCoreCount}/${score.totalCoreCount} bahan)`;
      tagsRow.appendChild(matchTag);
    }

    if (state.savedRecipesMap[recipe.id]) {
      const savedTag = document.createElement("span");
      savedTag.className = "source-tag";
      savedTag.textContent = "Tersimpan";
      tagsRow.appendChild(savedTag);
    }

    if (tagsRow.childElementCount > 0) {
      body.appendChild(tagsRow);
    }

    const title = document.createElement("h3");
    title.textContent = recipe.title;
    body.appendChild(title);

    const meta = document.createElement("p");
    meta.className = "recipe-meta";
    meta.textContent = `${recipe.durationMinutes} menit, ${recipe.difficulty}, ${recipe.servings}`;
    body.appendChild(meta);

    if (score && score.hasInput && score.missingCore.length > 0) {
      const missing = document.createElement("p");
      missing.className = "recipe-missing";
      missing.textContent = `Tambahan utama: ${score.missingCore.map(capitalize).join(", ")}`;
      body.appendChild(missing);
    }

    article.appendChild(body);

    const footer = document.createElement("div");
    footer.className = "recipe-card-footer";
    const openBtn = document.createElement("button");
    openBtn.type = "button";
    openBtn.className = "btn btn-primary btn-sm";
    openBtn.textContent = "Lihat resep";
    openBtn.addEventListener("click", () => {
      navigateTo("detail", recipe.id);
    });
    footer.appendChild(openBtn);
    article.appendChild(footer);

    return article;
  }

  async function generateRecipesFromAI(openRecipesPage) {
    if (state.ingredients.length === 0) return;

    state.recipesLoading = true;
    state.recipesError = "";
    state.recipesStale = false;
    updateFindRecipesButton();

    if (openRecipesPage && state.currentView !== "resep") {
      navigateTo("resep");
    } else {
      renderRecipesView();
    }

    try {
      const response = await fetch("/api/recipes/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ingredients: state.ingredients.map((item) => item.name),
          pantry: [...state.filters.pantry]
        })
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.error || `Server mengembalikan status ${response.status}.`);
      }

      const list = Array.isArray(data.recipes) ? data.recipes : [];
      if (list.length === 0) {
        throw new Error("AI tidak mengembalikan resep untuk bahan tersebut. Coba lagi.");
      }

      state.generatedRecipes = list;
      state.recipesProviderLabel = data.model ? `${data.provider} / ${data.model}` : data.provider || "AI";
      state.recipesError = "";
      state.recipesStale = false;
      announce(`${list.length} rekomendasi resep berhasil dibuat.`);
    } catch (err) {
      state.recipesError =
        err && err.message
          ? err.message
          : "Tidak dapat terhubung ke server resep AI lokal.";
      announce("Gagal membuat rekomendasi resep dari AI.");
    } finally {
      state.recipesLoading = false;
      updateFindRecipesButton();
      renderRecipesView();
    }
  }

  function renderBoundingBoxesOnCanvas(photoDataUrl, boxes) {
    return new Promise((resolve) => {
      if (!photoDataUrl || !Array.isArray(boxes) || boxes.length === 0) {
        resolve("");
        return;
      }
      const img = new Image();
      img.onload = () => {
        const w = img.naturalWidth || img.width;
        const h = img.naturalHeight || img.height;
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          resolve("");
          return;
        }
        ctx.drawImage(img, 0, 0, w, h);
        const lineW = Math.max(2, Math.round(Math.min(w, h) / 280));
        const fontSize = Math.max(12, Math.min(20, Math.round(Math.min(w, h) / 34)));
        ctx.font = `600 ${fontSize}px Geist, system-ui, sans-serif`;
        ctx.textBaseline = "top";

        const placedLabels = [];
        boxes.forEach((b) => {
          if (!Array.isArray(b.box_2d) || b.box_2d.length !== 4) return;
          const [ymin, xmin, ymax, xmax] = b.box_2d;
          const x1 = Math.round((xmin / 1000) * w);
          const y1 = Math.round((ymin / 1000) * h);
          const bw = Math.max(4, Math.round(((xmax - xmin) / 1000) * w));
          const bh = Math.max(4, Math.round(((ymax - ymin) / 1000) * h));

          ctx.strokeStyle = "#175940";
          ctx.lineWidth = lineW;
          ctx.strokeRect(x1, y1, bw, bh);

          const label = `${b.name} ${Math.round((b.confidence || 0.9) * 100)}%`;
          const padX = 6;
          const padY = 3;
          const tw = Math.ceil(ctx.measureText(label).width);
          const lw = tw + padX * 2;
          const lh = fontSize + padY * 2;
          const lx = Math.min(Math.max(0, x1), Math.max(0, w - lw));
          let ly = Math.max(0, y1 - lh);

          for (let attempt = 0; attempt < 8; attempt += 1) {
            const overlaps = placedLabels.some(
              (r) => !(lx + lw <= r.x || lx >= r.x + r.w || ly + lh <= r.y || ly >= r.y + r.h)
            );
            if (!overlaps) break;
            if (ly + lh + 2 + lh <= h) {
              ly += lh + 2;
            } else if (ly - lh - 2 >= 0) {
              ly -= lh + 2;
            } else {
              break;
            }
          }
          placedLabels.push({ x: lx, y: ly, w: lw, h: lh });

          ctx.fillStyle = "#175940";
          ctx.fillRect(lx, ly, lw, lh);
          ctx.fillStyle = "#FFFFFF";
          ctx.fillText(label, lx + padX, ly + padY);
        });
        resolve(canvas.toDataURL("image/jpeg", 0.86));
      };
      img.onerror = () => resolve("");
      img.src = photoDataUrl;
    });
  }

  function optimizeImageDataUrl(rawDataUrl, maxDim = 1024) {
    return new Promise((resolve) => {
      const img = new Image();
      img.onload = () => {
        const w = img.naturalWidth || img.width;
        const h = img.naturalHeight || img.height;
        if (!w || !h || (w <= maxDim && h <= maxDim && rawDataUrl.length < 320000)) {
          resolve(rawDataUrl);
          return;
        }
        const scale = Math.min(maxDim / w, maxDim / h, 1);
        const targetW = Math.round(w * scale);
        const targetH = Math.round(h * scale);
        const canvas = document.createElement("canvas");
        canvas.width = targetW;
        canvas.height = targetH;
        const ctx = canvas.getContext("2d");
        if (!ctx) {
          resolve(rawDataUrl);
          return;
        }
        ctx.drawImage(img, 0, 0, targetW, targetH);
        resolve(canvas.toDataURL("image/jpeg", 0.84));
      };
      img.onerror = () => resolve(rawDataUrl);
      img.src = rawDataUrl;
    });
  }

  function handleSelectedPhoto(file, jumpToAnalysis) {
    if (!file) return;
    const isImageType =
      (file.type && file.type.startsWith("image/")) ||
      /\.(jpe?g|png|webp)$/i.test(file.name || "");
    if (!isImageType) {
      showAnalysisError(
        "Format file tidak didukung",
        "Gunakan gambar dengan format JPG, PNG, atau WebP."
      );
      if (jumpToAnalysis) navigateTo("analisis");
      return;
    }

    const reader = new FileReader();
    reader.onload = async () => {
      const rawUrl = String(reader.result || "");
      const optimizedUrl = await optimizeImageDataUrl(rawUrl, 1024);
      state.photoFile = file;
      state.photoDataUrl = optimizedUrl;
      state.annotatedDataUrl = "";
      state.showAnnotated = false;
      renderPhotoPreview();
      hideAnalysisFeedback();
      if (jumpToAnalysis) {
        navigateTo("analisis");
      }
      announce(`Foto ${file.name} siap dianalisis.`);
    };
    reader.readAsDataURL(file);
  }

  function renderPhotoPreview() {
    const hasPhoto = Boolean(state.photoDataUrl);
    els.previewEmpty.hidden = hasPhoto;
    els.previewLoaded.hidden = !hasPhoto;
    els.clearPhotoBtn.hidden = !hasPhoto;
    if (els.runVisionBtn) els.runVisionBtn.disabled = !hasPhoto;
    els.runYoloBtn.disabled = !hasPhoto;

    if (hasPhoto) {
      const activeSrc =
        state.showAnnotated && state.annotatedDataUrl ? state.annotatedDataUrl : state.photoDataUrl;
      els.previewImage.src = activeSrc;
      els.previewFilename.textContent = state.photoFile ? state.photoFile.name : "Foto terpilih";
      els.yoloHint.textContent = state.annotatedDataUrl
        ? "Deteksi selesai. Periksa hasil di panel kanan, lalu klik Buat rekomendasi resep."
        : "Pilih Analisis akurat (Gemini Vision) untuk foto padat/bumbu mirip, atau YOLOv8 untuk deteksi cepat offline.";
      els.toggleAnnotatedBtn.hidden = !state.annotatedDataUrl;
      els.toggleAnnotatedBtn.textContent = state.showAnnotated
        ? "Tampilkan foto asli"
        : "Tampilkan kotak deteksi";
    } else {
      els.previewImage.removeAttribute("src");
      els.previewFilename.textContent = "";
      els.toggleAnnotatedBtn.hidden = true;
      els.yoloHint.textContent = "Pilih foto terlebih dahulu untuk menjalankan deteksi otomatis.";
    }
  }

  function clearPhoto() {
    state.photoFile = null;
    state.photoDataUrl = "";
    state.annotatedDataUrl = "";
    state.showAnnotated = false;
    els.analysisFileInput.value = "";
    renderPhotoPreview();
    hideAnalysisFeedback();
    announce("Foto bahan dihapus.");
  }

  function hideAnalysisFeedback() {
    els.analysisLoading.hidden = true;
    if (els.analysisSuccess) els.analysisSuccess.hidden = true;
    els.analysisError.hidden = true;
  }

  function showAnalysisSuccess(title, desc) {
    els.analysisLoading.hidden = true;
    els.analysisError.hidden = true;
    if (els.analysisSuccess) {
      els.analysisSuccessTitle.textContent = title;
      els.analysisSuccessDesc.textContent = desc;
      els.analysisSuccess.hidden = false;
    }
  }

  function showAnalysisError(title, desc) {
    els.analysisLoading.hidden = true;
    if (els.analysisSuccess) els.analysisSuccess.hidden = true;
    els.analysisErrorTitle.textContent = title;
    els.analysisErrorDesc.textContent = desc;
    els.analysisError.hidden = false;
  }

  async function checkBackendHealth() {
    if (window.location.protocol === "file:") {
      state.backendOnline = false;
      state.aiConfigured = false;
      renderBackendStatus();
      return;
    }

    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      if (res.ok) {
        const info = await res.json();
        state.backendOnline = true;
        state.aiConfigured = Boolean(info.aiConfigured);
        state.aiProvider = info.aiProvider || null;
        state.modelName = info.model || "best.pt + best_bumbu.pt";
        state.detectionEngine = info.detectionEngine || "yolov8-local";
        state.visionConfigured = Boolean(info.visionConfigured);
        state.isCustomModel = Boolean(info.isCustomModel);
      } else {
        state.backendOnline = false;
      }
    } catch {
      state.backendOnline = false;
    }
    renderBackendStatus();
  }

  function renderBackendStatus() {
    els.backendStatus.classList.remove("is-online", "is-offline");
    if (!state.backendOnline) {
      els.backendStatus.classList.add("is-offline");
      els.backendStatus.textContent = "Server lokal tidak aktif";
      return;
    }

    const yoloLabel = state.isCustomModel ? `YOLOv8 (${state.modelName})` : "YOLOv8";
    const detectLabel = state.visionConfigured ? `Gemini Vision + ${yoloLabel}` : yoloLabel;
    if (state.aiConfigured) {
      els.backendStatus.classList.add("is-online");
      els.backendStatus.textContent = `${detectLabel} | Resep AI (${capitalize(state.aiProvider)})`;
    } else {
      els.backendStatus.classList.add("is-offline");
      els.backendStatus.textContent = `${detectLabel} aktif, API key AI belum diatur`;
    }
  }

  async function runYoloDetection(modeArg) {
    const mode = modeArg === "yolo" ? "yolo" : "vision";
    if (!state.photoDataUrl) return;
    state.lastDetectMode = mode;
    hideAnalysisFeedback();
    els.analysisLoading.hidden = false;
    els.analysisDropzone.classList.add("is-scanning");
    if (els.runVisionBtn) els.runVisionBtn.disabled = true;
    els.runYoloBtn.disabled = true;

    let detectedAny = false;
    const loadingTitleEl = els.analysisLoading.querySelector(".state-title");
    const loadingTextEl = els.analysisLoading.querySelector(".state-desc");
    const defaultLoadingTitle = loadingTitleEl ? loadingTitleEl.textContent : "";
    const defaultLoadingText = loadingTextEl ? loadingTextEl.textContent : "";

    if (loadingTitleEl) {
      loadingTitleEl.textContent =
        mode === "vision" ? "Menganalisis foto dengan Gemini Vision" : "Menganalisis foto dengan YOLOv8";
    }
    if (loadingTextEl) {
      loadingTextEl.textContent =
        mode === "vision"
          ? "Memindai seluruh bahan, sayur, dan bumbu dapur secara menyeluruh..."
          : "Menjalankan model deteksi objek YOLOv8...";
    }

    try {
      let data;
      if (mode === "yolo" && state.detectionEngine === "yolov8-onnx-browser" && window.DapurYoloOnnx) {
        data = await window.DapurYoloOnnx.detectDataUrl(state.photoDataUrl, {
          onProgress: (msg) => {
            if (loadingTextEl) loadingTextEl.textContent = msg;
          }
        });
      } else {
        const response = await fetch("/api/detect", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            mode,
            image: state.photoDataUrl,
            filename: state.photoFile ? state.photoFile.name : "upload.jpg"
          })
        });

        if (!response.ok) {
          const errBody = await response.json().catch(() => ({}));
          throw new Error(errBody.error || `Server mengembalikan status ${response.status}`);
        }

        data = await response.json();
        if (data.detectionEngine === "yolov8-onnx-browser" && window.DapurYoloOnnx) {
          data = await window.DapurYoloOnnx.detectDataUrl(state.photoDataUrl, {
            onProgress: (msg) => {
              if (loadingTextEl) loadingTextEl.textContent = msg;
            }
          });
        }
      }

      state.backendOnline = true;
      if (data.detectionEngine && data.detectionEngine !== "gemini-vision") {
        state.detectionEngine = data.detectionEngine;
        if (data.model) state.modelName = data.model;
      }
      if (typeof data.isCustomModel === "boolean") state.isCustomModel = data.isCustomModel;
      renderBackendStatus();

      if (data.annotatedImage) {
        state.annotatedDataUrl = data.annotatedImage;
        state.showAnnotated = true;
        renderPhotoPreview();
      } else if (Array.isArray(data.boxes) && data.boxes.length > 0) {
        const drawn = await renderBoundingBoxesOnCanvas(state.photoDataUrl, data.boxes);
        if (drawn) {
          state.annotatedDataUrl = drawn;
          state.showAnnotated = true;
          renderPhotoPreview();
        }
      }

      const detections = Array.isArray(data.detections) ? data.detections : [];
      const ignoredCount = Number(data.ignoredNonFoodCount || 0);
      const sourceTag = data.detectionEngine === "gemini-vision" ? "vision" : "yolo";
      if (detections.length === 0) {
        const extra =
          ignoredCount > 0
            ? ` (${ignoredCount} objek non-makanan diabaikan oleh filter bahan.)`
            : "";
        const activeModelNote =
          sourceTag === "vision"
            ? "Gemini Vision belum menemukan bahan makanan yang cukup jelas pada foto ini."
            : state.isCustomModel
              ? `Model custom (${state.modelName || "best.pt"}) belum mendeteksi bahan yang cukup jelas pada foto ini.`
              : "Model dasar yolov8n belum mengenali bahan dapur pada foto ini.";
        showAnalysisError(
          "Belum ada bahan makanan yang dikenali otomatis",
          `${activeModelNote}${extra} Coba tombol deteksi lainnya, foto lebih terang, atau tambahkan bahan secara manual di panel kanan.`
        );
        announce("Tidak ada bahan makanan yang terdeteksi otomatis.");
      } else {
        if (state.lastScannedPhoto === state.photoDataUrl) {
          state.ingredients = state.ingredients.filter((item) => item.source === "manual");
        }
        state.lastScannedPhoto = state.photoDataUrl;
        detections.forEach((det) => {
          addOrUpdateIngredient(det.name, sourceTag, det.confidence, false);
        });
        markIngredientsChanged();
        const detectedNames = detections.map((d) => d.name).join(", ");
        const engineDesc = data.model || (sourceTag === "vision" ? "Gemini Vision" : "YOLOv8");
        showAnalysisSuccess(
          `Berhasil mendeteksi ${detections.length} bahan via ${engineDesc} (${detectedNames})`,
          "Periksa kotak deteksi pada foto dan daftar bahan di panel kanan. Jika sudah sesuai, klik tombol Buat rekomendasi resep."
        );
        detectedAny = true;
        announce(
          `${detections.length} bahan terdeteksi oleh ${engineDesc}. Periksa daftar bahan lalu klik Buat rekomendasi resep.`
        );
      }
    } catch (err) {
      if (mode === "vision") {
        showAnalysisError(
          "Deteksi Gemini Vision belum berhasil",
          (err && err.message) ||
            "Server Gemini Vision sedang sibuk atau belum terhubung. Coba lagi atau klik Analisis cepat (YOLOv8)."
        );
        announce("Gagal menjalankan deteksi Gemini Vision.");
      } else if (state.detectionEngine === "yolov8-onnx-browser") {
        showAnalysisError(
          "Gagal memuat atau menjalankan model YOLOv8 ONNX",
          (err && err.message) ||
            "Periksa koneksi internet untuk memuat model YOLOv8 ONNX pertama kali, lalu coba lagi."
        );
        announce("Gagal menjalankan deteksi YOLOv8 ONNX.");
      } else {
        state.backendOnline = false;
        renderBackendStatus();
        showAnalysisError(
          "Server YOLOv8 lokal belum terhubung",
          "Jalankan python server.py untuk mengaktifkan deteksi foto dan generator resep AI."
        );
        announce("Gagal menghubungi server YOLOv8 lokal.");
      }
    } finally {
      if (loadingTitleEl && defaultLoadingTitle) {
        loadingTitleEl.textContent = defaultLoadingTitle;
      }
      if (loadingTextEl && defaultLoadingText) {
        loadingTextEl.textContent = defaultLoadingText;
      }
      els.analysisLoading.hidden = true;
      els.analysisDropzone.classList.remove("is-scanning");
      if (els.runVisionBtn) els.runVisionBtn.disabled = !state.photoDataUrl;
      els.runYoloBtn.disabled = !state.photoDataUrl;
    }

    if (detectedAny && els.findRecipesBtn) {
      updateFindRecipesButton();
    }
  }

  function updateFindRecipesButton() {
    const count = state.ingredients.length;
    els.findRecipesBtn.disabled = count === 0 || state.recipesLoading;
    if (state.recipesLoading) {
      els.findRecipesBtn.textContent = "Menyusun resep...";
    } else if (state.generatedRecipes.length > 0 && !state.recipesStale) {
      els.findRecipesBtn.textContent = "Buka filter lengkap di Resep";
    } else if (state.generatedRecipes.length > 0 && state.recipesStale) {
      els.findRecipesBtn.textContent = "Perbarui resep dari bahan ini";
    } else {
      els.findRecipesBtn.textContent = "Buat rekomendasi resep";
    }
  }

  function markIngredientsChanged() {
    if (state.ingredients.length === 0) {
      state.generatedRecipes = [];
      state.recipesError = "";
      state.recipesStale = false;
    } else if (state.generatedRecipes.length > 0) {
      state.recipesStale = true;
    }
    updateFindRecipesButton();
  }

  function addOrUpdateIngredient(name, source, confidence, skipStaleMark) {
    const clean = capitalize(normalizeIngredient(name));
    if (!clean) return false;
    const key = normalizeIngredient(clean);

    const existing = state.ingredients.find((item) => normalizeIngredient(item.name) === key);
    if (existing) {
      if ((source === "yolo" || source === "vision") && typeof confidence === "number") {
        existing.source = source;
        existing.confidence = Math.max(existing.confidence || 0, confidence);
      }
    } else {
      state.ingredients.push({
        id: `ing-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        name: clean,
        source,
        confidence: typeof confidence === "number" ? confidence : null
      });
    }

    renderIngredientsList();
    renderQuickPicks();
    if (!skipStaleMark) {
      markIngredientsChanged();
    }
    requestAnimationFrame(() => {
      if (els.ingredientsList && !els.ingredientsList.hidden) {
        els.ingredientsList.scrollTop = els.ingredientsList.scrollHeight;
      }
    });
    return true;
  }

  function removeIngredient(id) {
    state.ingredients = state.ingredients.filter((item) => item.id !== id);
    if (state.editingIngredientId === id) {
      state.editingIngredientId = null;
    }
    renderIngredientsList();
    renderQuickPicks();
    markIngredientsChanged();
  }

  function renderIngredientsList() {
    const count = state.ingredients.length;
    els.ingredientCount.textContent = `${count} bahan`;
    if (els.clearIngredientsBtn) {
      els.clearIngredientsBtn.hidden = count < 2;
    }
    els.ingredientsEmpty.hidden = count > 0;
    els.ingredientsList.hidden = count === 0;
    updateFindRecipesButton();

    els.ingredientsList.textContent = "";
    state.ingredients.forEach((item) => {
      const li = document.createElement("li");
      li.className = "ingredient-row";

      if (state.editingIngredientId === item.id) {
        const form = document.createElement("form");
        form.className = "edit-inline-form";

        const label = document.createElement("label");
        label.className = "sr-only";
        label.setAttribute("for", `edit-${item.id}`);
        label.textContent = `Ubah nama bahan ${item.name}`;

        const input = document.createElement("input");
        input.id = `edit-${item.id}`;
        input.type = "text";
        input.className = "text-input";
        input.value = item.name;
        input.required = true;

        const saveBtn = document.createElement("button");
        saveBtn.type = "submit";
        saveBtn.className = "btn btn-primary btn-sm";
        saveBtn.textContent = "Simpan";

        const cancelBtn = document.createElement("button");
        cancelBtn.type = "button";
        cancelBtn.className = "btn btn-outline btn-sm";
        cancelBtn.textContent = "Batal";
        cancelBtn.addEventListener("click", () => {
          state.editingIngredientId = null;
          renderIngredientsList();
        });

        form.addEventListener("submit", (e) => {
          e.preventDefault();
          const updated = capitalize(normalizeIngredient(input.value));
          if (!updated) {
            input.focus();
            return;
          }
          item.name = updated;
          item.source = "manual";
          item.confidence = null;
          state.editingIngredientId = null;
          renderIngredientsList();
          renderQuickPicks();
          markIngredientsChanged();
          announce(`Nama bahan diperbarui menjadi ${updated}.`);
        });

        form.append(label, input, saveBtn, cancelBtn);
        li.appendChild(form);
        els.ingredientsList.appendChild(li);
        requestAnimationFrame(() => input.focus());
        return;
      }

      const info = document.createElement("div");
      info.className = "ingredient-info";

      const nameSpan = document.createElement("span");
      nameSpan.className = "ingredient-name";
      nameSpan.textContent = item.name;

      const sourceSpan = document.createElement("span");
      const isAuto = item.source === "yolo" || item.source === "vision";
      sourceSpan.className = isAuto ? "source-tag source-tag-yolo" : "source-tag";
      if (item.source === "vision" && item.confidence !== null) {
        sourceSpan.textContent = `Gemini Vision ${Math.round(item.confidence * 100)}%`;
      } else if (item.source === "yolo" && item.confidence !== null) {
        sourceSpan.textContent = `YOLOv8 ${Math.round(item.confidence * 100)}%`;
      } else {
        sourceSpan.textContent = "Manual";
      }

      info.append(nameSpan, sourceSpan);

      const actions = document.createElement("div");
      actions.className = "ingredient-actions";

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "row-btn";
      editBtn.textContent = "Ubah";
      editBtn.setAttribute("aria-label", `Ubah ${item.name}`);
      editBtn.addEventListener("click", () => {
        state.editingIngredientId = item.id;
        renderIngredientsList();
      });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "row-btn row-btn-danger";
      delBtn.textContent = "Hapus";
      delBtn.setAttribute("aria-label", `Hapus ${item.name}`);
      delBtn.addEventListener("click", () => {
        li.classList.add("is-removing");
        window.setTimeout(() => {
          removeIngredient(item.id);
          announce(`${item.name} dihapus dari daftar.`);
        }, 170);
      });

      actions.append(editBtn, delBtn);
      li.append(info, actions);
      els.ingredientsList.appendChild(li);
    });
  }

  function renderQuickPicks() {
    const activeKeys = getUserIngredientKeySet();
    els.quickPicksList.textContent = "";

    QUICK_INGREDIENTS.forEach((name) => {
      const key = normalizeIngredient(name);
      const isSelected = activeKeys.has(key);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.textContent = name;
      btn.setAttribute("aria-pressed", String(isSelected));
      btn.addEventListener("click", () => {
        if (isSelected) {
          const target = state.ingredients.find((i) => normalizeIngredient(i.name) === key);
          if (target) removeIngredient(target.id);
        } else {
          addOrUpdateIngredient(name, "manual", null);
        }
      });

      els.quickPicksList.appendChild(btn);
    });
  }

  function renderPantryFilters() {
    els.pantryFilterList.textContent = "";
    PANTRY_ITEMS.forEach((name) => {
      const key = normalizeIngredient(name);
      const active = state.filters.pantry.has(key);

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.textContent = name;
      btn.setAttribute("aria-pressed", String(active));
      btn.addEventListener("click", () => {
        if (state.filters.pantry.has(key)) {
          state.filters.pantry.delete(key);
        } else {
          state.filters.pantry.add(key);
        }
        renderPantryFilters();
        renderRecipesView();
      });

      els.pantryFilterList.appendChild(btn);
    });
  }

  function renderRecipesView() {
    const hasIngredients = state.ingredients.length > 0;
    const hasGenerated = state.generatedRecipes.length > 0;
    const savedList = Object.values(state.savedRecipesMap);
    const hasRecipesToDisplay = hasGenerated || savedList.length > 0;

    els.recipesLoading.hidden = !state.recipesLoading;
    els.recipesAiError.hidden = state.recipesLoading || !state.recipesError;
    if (state.recipesError) {
      els.recipesAiErrorDesc.textContent = state.recipesError;
    }

    const showLocked =
      !state.recipesLoading && !state.recipesError && !hasRecipesToDisplay;
    els.recipesLocked.hidden = !showLocked;
    els.recipesLayout.hidden = state.recipesLoading || !hasRecipesToDisplay;
    els.regenerateRecipesBtn.hidden = !hasIngredients || state.recipesLoading;

    if (hasIngredients && hasGenerated && !state.filters.savedOnly) {
      els.activeSummary.textContent = `Bahan aktif: ${state.ingredients
        .map((i) => i.name)
        .join(", ")}`;
    } else if (hasRecipesToDisplay) {
      els.activeSummary.textContent = "Menampilkan resep yang tersimpan di akun kamu.";
    } else {
      els.activeSummary.textContent =
        "Unggah foto bahan dapur terlebih dahulu agar sistem mengenali bahan dan menyusun resep otomatis.";
    }

    if (hasGenerated && !state.recipesLoading && state.recipesProviderLabel && !state.filters.savedOnly) {
      const staleNote = state.recipesStale
        ? " | Daftar bahan berubah, klik Buat ulang resep untuk memperbarui."
        : "";
      els.recipesProviderNote.textContent = `Dihasilkan otomatis oleh ${state.recipesProviderLabel}${staleNote}`;
      els.recipesProviderNote.hidden = false;
    } else {
      els.recipesProviderNote.hidden = true;
    }

    if (state.recipesLoading || !hasRecipesToDisplay) {
      els.recipesGrid.textContent = "";
      return;
    }

    const userKeys = getUserIngredientKeySet();
    const sourceList = state.filters.savedOnly || !hasGenerated ? savedList : state.generatedRecipes;
    const query = normalizeIngredient(state.filters.search);
    const scored = sourceList
      .map((recipe) => ({
        recipe,
        score: scoreRecipe(recipe, userKeys, state.filters.pantry)
      }))
      .filter(({ recipe, score }) => {
        if (state.filters.availableOnly && userKeys.size > 0 && score.missingCore.length > 0) {
          return false;
        }
        if (state.filters.under30 && recipe.durationMinutes > 30) {
          return false;
        }
        if (state.filters.easyOnly && recipe.difficulty !== "Mudah") {
          return false;
        }
        if (state.filters.savedOnly && !state.savedRecipesMap[recipe.id]) {
          return false;
        }
        if (query) {
          const haystack = [
            recipe.title,
            recipe.subtitle,
            ...(recipe.ingredients || []).map((i) => i.name)
          ]
            .join(" ")
            .toLowerCase();
          if (!haystack.includes(query)) return false;
        }
        return true;
      });

    scored.sort((a, b) => (b.score.percent || 0) - (a.score.percent || 0));

    els.recipesResultCount.textContent = `Menampilkan ${scored.length} resep`;
    els.recipesGrid.textContent = "";
    els.recipesEmpty.hidden = scored.length > 0;

    scored.forEach(({ recipe, score }, index) => {
      els.recipesGrid.appendChild(createRecipeCard(recipe, score, index));
    });
  }

  function resetFilters() {
    state.filters.availableOnly = false;
    state.filters.under30 = false;
    state.filters.easyOnly = false;
    state.filters.savedOnly = false;
    state.filters.search = "";
    state.filters.pantry = new Set(["garam", "bawang", "minyak"]);

    els.filterAvailable.checked = false;
    els.filterUnder30.checked = false;
    els.filterEasy.checked = false;
    els.filterSaved.checked = false;
    els.recipeSearch.value = "";

    renderPantryFilters();
    renderRecipesView();
    announce("Semua filter resep diatur ulang.");
  }

  function renderDetailView() {
    const recipe = findRecipeById(state.currentRecipeId);
    if (!recipe) {
      navigateTo("resep");
      return;
    }

    const userKeys = getUserIngredientKeySet();
    const score = scoreRecipe(recipe, userKeys, state.filters.pantry);

    els.detailTitle.textContent = recipe.title;
    els.detailSubtitle.textContent = recipe.subtitle;
    els.detailTime.textContent = `${recipe.durationMinutes} menit`;
    els.detailServings.textContent = recipe.servings;
    els.detailDifficulty.textContent = recipe.difficulty;

    if (score.hasInput) {
      els.detailMatchLabel.hidden = false;
      els.detailMatchLabel.textContent = `Kecocokan ${score.percent}% (${score.matchedCoreCount} dari ${score.totalCoreCount} bahan utama)`;
    } else {
      els.detailMatchLabel.hidden = true;
    }

    const isSaved = Boolean(state.savedRecipesMap[recipe.id]);
    els.saveRecipeBtn.setAttribute("aria-pressed", String(isSaved));
    els.saveRecipeBtn.textContent = isSaved ? "Resep tersimpan" : "Simpan resep";

    const fallbackSearchUrl =
      recipe.youtubeSearchUrl ||
      `https://www.youtube.com/results?search_query=${encodeURIComponent(
        `cara memasak resep ${recipe.title}`
      )}`;
    const watchUrl = recipe.youtubeWatchUrl || fallbackSearchUrl;
    els.detailYoutubeLink.href = watchUrl;

    if (recipe.youtubeVideoId) {
      const embedUrl = `https://www.youtube.com/embed/${encodeURIComponent(recipe.youtubeVideoId)}?rel=0`;
      if (els.detailVideoIframe.getAttribute("src") !== embedUrl) {
        els.detailVideoIframe.setAttribute("src", embedUrl);
      }
      els.detailVideoIframe.setAttribute(
        "title",
        recipe.youtubeTitle
          ? `Video tutorial YouTube: ${recipe.youtubeTitle}`
          : `Video tutorial memasak ${recipe.title}`
      );
      els.detailVideoEmbedWrap.hidden = false;
      const channelNote = recipe.youtubeChannel ? ` (${recipe.youtubeChannel})` : "";
      els.detailVideoCaption.textContent = recipe.youtubeTitle
        ? `${recipe.youtubeTitle}${channelNote}`
        : `Tutorial video untuk ${recipe.title}.`;
    } else {
      els.detailVideoIframe.removeAttribute("src");
      els.detailVideoEmbedWrap.hidden = true;
      els.detailVideoCaption.textContent =
        "Klik Buka di YouTube untuk melihat daftar video tutorial memasak hidangan ini.";
    }

    if (recipe.tips) {
      els.detailTipsText.textContent = recipe.tips;
      els.detailTipsBox.hidden = false;
    } else {
      els.detailTipsBox.hidden = true;
    }

    els.detailIngredientsList.textContent = "";
    const userList = [...userKeys];
    const hasMatch = (key) => {
      const k = normalizeIngredient(key);
      return userList.some((u) => u === k || u.includes(k) || k.includes(u));
    };

    (recipe.ingredients || []).forEach((ing) => {
      const li = document.createElement("li");
      li.className = "spec-row";

      const left = document.createElement("div");
      left.className = "spec-name-wrap";

      const nameEl = document.createElement("span");
      nameEl.className = "spec-name";
      nameEl.textContent = ing.name;
      left.appendChild(nameEl);

      if (score.hasInput) {
        const available = ing.pantry
          ? state.filters.pantry.has(normalizeIngredient(ing.key)) || hasMatch(ing.key)
          : hasMatch(ing.key);
        const badge = document.createElement("span");
        badge.className = available ? "match-tag" : "source-tag";
        badge.textContent = available ? "Tersedia" : "Perlu disiapkan";
        left.appendChild(badge);
      }

      const qtyEl = document.createElement("span");
      qtyEl.className = "spec-qty";
      qtyEl.textContent = ing.qty;

      li.append(left, qtyEl);
      els.detailIngredientsList.appendChild(li);
    });

    if (!state.completedSteps[recipe.id]) {
      state.completedSteps[recipe.id] = new Set();
    }
    const doneSet = state.completedSteps[recipe.id];

    els.detailStepsList.textContent = "";
    (recipe.steps || []).forEach((stepText, idx) => {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "step-check-btn";
      const isDone = doneSet.has(idx);
      btn.setAttribute("aria-pressed", String(isDone));

      const num = document.createElement("span");
      num.className = "step-num";
      num.textContent = String(idx + 1).padStart(2, "0");

      const text = document.createElement("span");
      text.className = "step-text";
      text.textContent = stepText;

      btn.append(num, text);
      btn.addEventListener("click", () => {
        if (doneSet.has(idx)) {
          doneSet.delete(idx);
        } else {
          doneSet.add(idx);
        }
        renderDetailView();
      });

      li.appendChild(btn);
      els.detailStepsList.appendChild(li);
    });
  }

  function clearAuthErrors() {
    if (els.authServerError) {
      els.authServerError.hidden = true;
      els.authServerError.textContent = "";
    }
    const pairs = [
      [els.loginUsername, els.loginUsernameError],
      [els.loginPassword, els.loginPasswordError],
      [els.regFirstName, els.regFirstNameError],
      [els.regLastName, els.regLastNameError],
      [els.regUsername, els.regUsernameError],
      [els.regPassword, els.regPasswordError]
    ];
    pairs.forEach(([input, errEl]) => {
      if (input) input.removeAttribute("aria-invalid");
      if (errEl) {
        errEl.hidden = true;
        errEl.textContent = "";
      }
    });
  }

  function showAuthNotice(message) {
    if (!els.authNotice) return;
    if (message) {
      els.authNotice.textContent = message;
      els.authNotice.hidden = false;
    } else {
      els.authNotice.textContent = "";
      els.authNotice.hidden = true;
    }
  }

  async function syncSavedRecipesFromServer() {
    if (!state.account || !state.account.token || window.location.protocol === "file:") {
      state.savedRecipesMap = {};
      renderAccountUI();
      if (state.currentView === "resep") renderRecipesView();
      if (state.currentView === "detail") renderDetailView();
      return;
    }
    try {
      const res = await fetch("/api/recipes/saved", {
        headers: { Authorization: `Bearer ${state.account.token}` },
        cache: "no-store"
      });
      if (res.ok) {
        const data = await res.json();
        const nextMap = {};
        (data.recipes || []).forEach((r) => {
          if (r && r.id) nextMap[r.id] = r;
        });
        state.savedRecipesMap = nextMap;
        renderAccountUI();
        if (state.currentView === "resep") renderRecipesView();
        if (state.currentView === "detail") renderDetailView();
      }
    } catch {
      // Ignore transient network errors.
    }
  }

  async function saveRecipeForAccount(recipe) {
    if (!recipe || !state.account || !state.account.token) return false;
    state.savedRecipesMap[recipe.id] = recipe;
    renderAccountUI();
    if (state.currentView === "detail") renderDetailView();
    if (state.currentView === "resep") renderRecipesView();

    try {
      const res = await fetch("/api/recipes/saved", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${state.account.token}`
        },
        body: JSON.stringify({ recipe })
      });
      if (res.status === 401) {
        delete state.savedRecipesMap[recipe.id];
        state.account = null;
        persistAccount();
        renderAccountUI();
        if (state.currentView === "detail") renderDetailView();
        openLoginDialog("register", "Sesi kamu berakhir. Silakan daftar atau masuk terlebih dahulu untuk menyimpan resep.");
        return false;
      }
      return res.ok;
    } catch {
      return false;
    }
  }

  async function removeSavedRecipeForAccount(recipeId) {
    if (!recipeId || !state.account || !state.account.token) return false;
    delete state.savedRecipesMap[recipeId];
    renderAccountUI();
    if (state.currentView === "detail") renderDetailView();
    if (state.currentView === "resep") renderRecipesView();

    try {
      const res = await fetch(`/api/recipes/saved?id=${encodeURIComponent(recipeId)}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${state.account.token}` }
      });
      return res.ok;
    } catch {
      return false;
    }
  }

  async function completeAuthSuccess(data, actionLabel) {
    state.account = { user: data.user, token: data.token };
    persistAccount();

    if (Array.isArray(data.savedRecipes)) {
      const nextMap = {};
      data.savedRecipes.forEach((r) => {
        if (r && r.id) nextMap[r.id] = r;
      });
      state.savedRecipesMap = nextMap;
    } else {
      await syncSavedRecipesFromServer();
    }

    const pending = state.pendingSaveRecipe;
    state.pendingSaveRecipe = null;
    showAuthNotice("");

    if (pending) {
      saveRecipeForAccount(pending);
      renderAccountUI();
      if (state.currentView === "resep") renderRecipesView();
      if (state.currentView === "detail") renderDetailView();
      if (els.loginDialog.open) els.loginDialog.close();
      announce(`${actionLabel} Resep ${pending.title} otomatis disimpan ke akun kamu.`);
      return;
    }

    renderAccountUI();
    if (state.currentView === "resep") renderRecipesView();
    if (state.currentView === "detail") renderDetailView();
    announce(actionLabel);
  }

  function showAuthServerError(message) {
    if (!els.authServerError) return;
    els.authServerError.textContent = message;
    els.authServerError.hidden = false;
  }

  function setAuthMode(mode) {
    const isRegister = mode === "register";
    clearAuthErrors();
    els.authTabLogin.setAttribute("aria-selected", String(!isRegister));
    els.authTabRegister.setAttribute("aria-selected", String(isRegister));
    els.loginForm.hidden = isRegister;
    els.registerForm.hidden = !isRegister;
    if (els.loginTitle && !state.account) {
      els.loginTitle.textContent = isRegister ? "Daftar Akun DapurVision" : "Masuk ke DapurVision";
    }
  }

  function renderAccountSavedList() {
    if (!els.accountSavedList || !els.accountSavedEmpty) return;
    const savedList = Object.values(state.savedRecipesMap);
    els.accountSavedCount.textContent = String(savedList.length);
    els.accountSavedEmpty.hidden = savedList.length > 0;
    els.accountSavedList.hidden = savedList.length === 0;
    if (els.accountOpenSavedPage) {
      els.accountOpenSavedPage.hidden = savedList.length === 0;
    }

    els.accountSavedList.textContent = "";
    savedList.forEach((recipe) => {
      const li = document.createElement("li");
      li.className = "account-saved-row";

      const info = document.createElement("div");
      info.className = "account-saved-info";

      const title = document.createElement("p");
      title.className = "account-saved-name";
      title.textContent = recipe.title;

      const meta = document.createElement("p");
      meta.className = "account-saved-meta";
      meta.textContent = `${recipe.durationMinutes} menit, ${recipe.difficulty}, ${recipe.servings}`;

      info.append(title, meta);

      const actions = document.createElement("div");
      actions.className = "account-saved-actions";

      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "btn btn-primary btn-sm";
      openBtn.textContent = "Buka";
      openBtn.addEventListener("click", () => {
        els.loginDialog.close();
        navigateTo("detail", recipe.id);
      });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "row-btn row-btn-danger";
      delBtn.textContent = "Hapus";
      delBtn.setAttribute("aria-label", `Hapus resep tersimpan ${recipe.title}`);
      delBtn.addEventListener("click", async () => {
        await removeSavedRecipeForAccount(recipe.id);
        announce(`${recipe.title} dihapus dari resep tersimpan.`);
      });

      actions.append(openBtn, delBtn);
      li.append(info, actions);
      els.accountSavedList.appendChild(li);
    });
  }

  function renderAccountUI() {
    if (state.account && state.account.user) {
      const u = state.account.user;
      const fullName = u.fullName || `${u.firstName || ""} ${u.lastName || ""}`.trim() || u.username;
      els.accountBtn.textContent = u.firstName || u.username;
      if (els.loginTitle) els.loginTitle.textContent = "Akun DapurVision";
      els.loginFormWrap.hidden = true;
      els.accountSignedIn.hidden = false;
      els.accountDisplayName.textContent = fullName;
      els.accountDisplayUsername.textContent = `@${u.username}`;
      renderAccountSavedList();
    } else {
      els.accountBtn.textContent = "Masuk";
      els.loginFormWrap.hidden = false;
      els.accountSignedIn.hidden = true;
      const isRegister = els.registerForm && !els.registerForm.hidden;
      if (els.loginTitle) {
        els.loginTitle.textContent = isRegister ? "Daftar Akun DapurVision" : "Masuk ke DapurVision";
      }
    }
  }

  async function verifyStoredSession() {
    if (!state.account || !state.account.token || window.location.protocol === "file:") {
      return;
    }
    try {
      const res = await fetch("/api/auth/me", {
        headers: { Authorization: `Bearer ${state.account.token}` },
        cache: "no-store"
      });
      if (res.ok) {
        const data = await res.json();
        if (data && data.user) {
          state.account = { user: data.user, token: state.account.token };
          persistAccount();
          renderAccountUI();
          await syncSavedRecipesFromServer();
        }
      } else if (res.status === 401) {
        state.account = null;
        state.savedRecipesMap = {};
        persistAccount();
        renderAccountUI();
      }
    } catch {
      // Keep cached session if server is temporarily unreachable.
    }
  }

  function openLoginDialog(mode = "login", noticeMessage = "") {
    renderAccountUI();
    showAuthNotice(noticeMessage);
    if (!state.account) {
      setAuthMode(mode);
    }
    els.loginDialog.showModal();
  }

  function bindDropzone(zone, onFile) {
    ["dragenter", "dragover"].forEach((evtName) => {
      zone.addEventListener(evtName, (e) => {
        e.preventDefault();
        zone.classList.add("is-dragover");
      });
    });

    ["dragleave", "drop"].forEach((evtName) => {
      zone.addEventListener(evtName, (e) => {
        e.preventDefault();
        zone.classList.remove("is-dragover");
      });
    });

    zone.addEventListener("drop", (e) => {
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (file) onFile(file);
    });
  }

  function bindEvents() {
    els.navLinks.forEach((link) => {
      link.addEventListener("click", (e) => {
        e.preventDefault();
        navigateTo(link.dataset.nav);
      });
    });

    els.mobileMenuBtn.addEventListener("click", () => {
      const next = els.mobileDrawer.hidden;
      setMobileDrawer(next);
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !els.mobileDrawer.hidden) {
        setMobileDrawer(false);
        els.mobileMenuBtn.focus();
      }
    });

    els.analysisFileInput.addEventListener("change", (e) => {
      const file = e.target.files && e.target.files[0];
      handleSelectedPhoto(file, false);
    });

    bindDropzone(els.analysisDropzone, (file) => handleSelectedPhoto(file, false));

    els.clearPhotoBtn.addEventListener("click", clearPhoto);
    els.toggleAnnotatedBtn.addEventListener("click", () => {
      state.showAnnotated = !state.showAnnotated;
      renderPhotoPreview();
    });

    if (els.runVisionBtn) {
      els.runVisionBtn.addEventListener("click", () => runYoloDetection("vision"));
    }
    els.runYoloBtn.addEventListener("click", () => runYoloDetection("yolo"));
    els.retryYoloBtn.addEventListener("click", () => runYoloDetection(state.lastDetectMode || "vision"));

    els.regenerateRecipesBtn.addEventListener("click", () => generateRecipesFromAI(false));
    els.retryRecipesBtn.addEventListener("click", () => generateRecipesFromAI(false));

    if (els.clearIngredientsBtn) {
      els.clearIngredientsBtn.addEventListener("click", () => {
        state.ingredients = [];
        state.editingIngredientId = null;
        renderIngredientsList();
        renderQuickPicks();
        markIngredientsChanged();
        announce("Semua bahan dikosongkan.");
      });
    }

    els.manualForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const raw = els.manualInput.value;
      const parts = raw
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);

      if (parts.length === 0) {
        els.manualInput.setAttribute("aria-invalid", "true");
        els.manualError.textContent = "Ketik minimal satu nama bahan terlebih dahulu.";
        els.manualError.hidden = false;
        els.manualInput.focus();
        return;
      }

      els.manualInput.removeAttribute("aria-invalid");
      els.manualError.hidden = true;
      parts.forEach((name) => addOrUpdateIngredient(name, "manual", null));
      els.manualInput.value = "";
      announce(`${parts.join(", ")} ditambahkan ke daftar bahan.`);
    });

    els.findRecipesBtn.addEventListener("click", () => {
      if (state.generatedRecipes.length > 0 && !state.recipesStale) {
        navigateTo("resep");
      } else {
        generateRecipesFromAI(true);
      }
    });

    els.filterAvailable.addEventListener("change", () => {
      state.filters.availableOnly = els.filterAvailable.checked;
      renderRecipesView();
    });

    els.filterUnder30.addEventListener("change", () => {
      state.filters.under30 = els.filterUnder30.checked;
      renderRecipesView();
    });

    els.filterEasy.addEventListener("change", () => {
      state.filters.easyOnly = els.filterEasy.checked;
      renderRecipesView();
    });

    els.filterSaved.addEventListener("change", () => {
      state.filters.savedOnly = els.filterSaved.checked;
      renderRecipesView();
    });

    els.recipeSearch.addEventListener("input", () => {
      state.filters.search = els.recipeSearch.value;
      renderRecipesView();
    });

    els.resetFiltersBtn.addEventListener("click", resetFilters);
    els.emptyResetBtn.addEventListener("click", resetFilters);

    els.backToRecipesBtn.addEventListener("click", () => {
      navigateTo("resep");
    });

    els.saveRecipeBtn.addEventListener("click", async () => {
      const recipe = findRecipeById(state.currentRecipeId);
      if (!recipe) return;

      if (!state.account || !state.account.token) {
        state.pendingSaveRecipe = recipe;
        openLoginDialog(
          "register",
          `Daftar akun terlebih dahulu untuk menyimpan resep "${recipe.title}" (atau klik tab Masuk jika sudah punya akun).`
        );
        announce("Daftar atau masuk terlebih dahulu untuk menyimpan resep.");
        return;
      }

      if (state.savedRecipesMap[recipe.id]) {
        await removeSavedRecipeForAccount(recipe.id);
        announce("Resep dihapus dari daftar tersimpan akun kamu.");
      } else {
        await saveRecipeForAccount(recipe);
        announce("Resep disimpan ke akun kamu.");
      }
    });

    els.accountBtn.addEventListener("click", () => {
      state.pendingSaveRecipe = null;
      openLoginDialog("login");
    });
    const closeAuthModal = () => {
      state.pendingSaveRecipe = null;
      showAuthNotice("");
      els.loginDialog.close();
    };
    els.closeLoginBtn.addEventListener("click", closeAuthModal);
    els.cancelLoginBtn.addEventListener("click", closeAuthModal);
    els.cancelRegisterBtn.addEventListener("click", closeAuthModal);
    els.doneAccountBtn.addEventListener("click", closeAuthModal);

    if (els.accountOpenSavedPage) {
      els.accountOpenSavedPage.addEventListener("click", () => {
        state.filters.savedOnly = true;
        els.filterSaved.checked = true;
        els.loginDialog.close();
        navigateTo("resep");
      });
    }

    els.authTabLogin.addEventListener("click", () => setAuthMode("login"));
    els.authTabRegister.addEventListener("click", () => setAuthMode("register"));
    els.switchToRegisterBtn.addEventListener("click", () => setAuthMode("register"));
    els.switchToLoginBtn.addEventListener("click", () => setAuthMode("login"));

    const bindPasswordToggle = (btn, input) => {
      if (!btn || !input) return;
      btn.addEventListener("click", () => {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        btn.textContent = show ? "Sembunyi" : "Lihat";
        btn.setAttribute("aria-label", show ? "Sembunyikan kata sandi" : "Tampilkan kata sandi");
      });
    };
    bindPasswordToggle(els.toggleLoginPassword, els.loginPassword);
    bindPasswordToggle(els.toggleRegPassword, els.regPassword);

    els.loginDialog.addEventListener("click", (e) => {
      if (e.target === els.loginDialog) {
        els.loginDialog.close();
      }
    });

    els.loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAuthErrors();
      const username = els.loginUsername.value.trim().toLowerCase();
      const password = els.loginPassword.value;
      let firstInvalid = null;

      if (!username) {
        els.loginUsername.setAttribute("aria-invalid", "true");
        els.loginUsernameError.textContent = "Masukkan username kamu.";
        els.loginUsernameError.hidden = false;
        firstInvalid = els.loginUsername;
      }

      if (!password) {
        els.loginPassword.setAttribute("aria-invalid", "true");
        els.loginPasswordError.textContent = "Masukkan kata sandi kamu.";
        els.loginPasswordError.hidden = false;
        if (!firstInvalid) firstInvalid = els.loginPassword;
      }

      if (firstInvalid) {
        firstInvalid.focus();
        return;
      }

      els.loginSubmitBtn.disabled = true;
      els.loginSubmitBtn.textContent = "Memproses...";
      try {
        const res = await fetch("/api/auth/login", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, password })
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          showAuthServerError(data.error || "Gagal masuk ke akun.");
          return;
        }
        els.loginForm.reset();
        await completeAuthSuccess(data, `Berhasil masuk sebagai ${data.user.fullName}.`);
      } catch {
        showAuthServerError("Tidak dapat terhubung ke server autentikasi.");
      } finally {
        els.loginSubmitBtn.disabled = false;
        els.loginSubmitBtn.textContent = "Masuk";
      }
    });

    els.registerForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAuthErrors();
      const firstName = els.regFirstName.value.trim();
      const lastName = els.regLastName.value.trim();
      const username = els.regUsername.value.trim().toLowerCase();
      const password = els.regPassword.value;
      let firstInvalid = null;

      if (!firstName) {
        els.regFirstName.setAttribute("aria-invalid", "true");
        els.regFirstNameError.textContent = "Nama depan wajib diisi.";
        els.regFirstNameError.hidden = false;
        firstInvalid = els.regFirstName;
      }

      if (!lastName) {
        els.regLastName.setAttribute("aria-invalid", "true");
        els.regLastNameError.textContent = "Nama belakang wajib diisi.";
        els.regLastNameError.hidden = false;
        if (!firstInvalid) firstInvalid = els.regLastName;
      }

      if (!/^[a-z0-9._]{3,24}$/.test(username)) {
        els.regUsername.setAttribute("aria-invalid", "true");
        els.regUsernameError.textContent =
          "Gunakan 3 sampai 24 karakter huruf kecil, angka, titik, atau garis bawah tanpa spasi.";
        els.regUsernameError.hidden = false;
        if (!firstInvalid) firstInvalid = els.regUsername;
      }

      if (password.length < 6) {
        els.regPassword.setAttribute("aria-invalid", "true");
        els.regPasswordError.textContent = "Kata sandi minimal 6 karakter.";
        els.regPasswordError.hidden = false;
        if (!firstInvalid) firstInvalid = els.regPassword;
      }

      if (firstInvalid) {
        firstInvalid.focus();
        return;
      }

      els.registerSubmitBtn.disabled = true;
      els.registerSubmitBtn.textContent = "Mendaftar...";
      try {
        const res = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ firstName, lastName, username, password })
        });
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          showAuthServerError(data.error || "Gagal mendaftarkan akun.");
          return;
        }
        els.registerForm.reset();
        await completeAuthSuccess(data, `Akun ${data.user.fullName} berhasil dibuat.`);
      } catch {
        showAuthServerError("Tidak dapat terhubung ke server pendaftaran.");
      } finally {
        els.registerSubmitBtn.disabled = false;
        els.registerSubmitBtn.textContent = "Daftar akun";
      }
    });

    els.logoutBtn.addEventListener("click", () => {
      state.account = null;
      state.savedRecipesMap = {};
      state.pendingSaveRecipe = null;
      persistAccount();
      showAuthNotice("");
      setAuthMode("login");
      renderAccountUI();
      if (state.currentView === "resep") renderRecipesView();
      if (state.currentView === "detail") renderDetailView();
      announce("Berhasil keluar dari akun.");
    });

    window.addEventListener("hashchange", syncFromHash);
    window.addEventListener("resize", updateNavIndicator);
  }

  function init() {
    renderAccountUI();
    renderPantryFilters();
    renderQuickPicks();
    renderIngredientsList();
    renderPhotoPreview();
    bindEvents();
    syncFromHash();
    requestAnimationFrame(updateNavIndicator);
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(updateNavIndicator);
    }
    checkBackendHealth();
    verifyStoredSession();
  }

  init();
})();
