window.DAPURVISION_DATA = (() => {
  const QUICK_INGREDIENTS = [
    "Tomat",
    "Wortel",
    "Bayam",
    "Telur",
    "Kentang",
    "Tahu",
    "Tempe",
    "Kol",
    "Brokoli",
    "Ayam"
  ];

  const PANTRY_ITEMS = ["Garam", "Bawang", "Minyak", "Kecap", "Cabai"];

  function normalizeIngredient(raw) {
    return String(raw || "")
      .toLowerCase()
      .trim()
      .replace(/\s+/g, " ");
  }

  // Computes ingredient coverage for AI-generated recipes against active user ingredients.
  function scoreRecipe(recipe, userIngredientKeys, activePantryKeys) {
    const core = Array.isArray(recipe.coreIngredients) ? recipe.coreIngredients : [];
    if (userIngredientKeys.size === 0 || core.length === 0) {
      return {
        hasInput: false,
        percent: null,
        matchedCoreCount: 0,
        totalCoreCount: core.length,
        missingCore: core
      };
    }

    const userList = [...userIngredientKeys];
    const hasMatch = (key) => {
      const k = normalizeIngredient(key);
      return userList.some((u) => u === k || u.includes(k) || k.includes(u));
    };

    const matchedCore = core.filter(hasMatch);
    const missingCore = core.filter((item) => !hasMatch(item));

    const coreRatio = matchedCore.length / core.length;
    const pantryNeeded = Array.isArray(recipe.pantryIngredients) ? recipe.pantryIngredients : [];
    const pantryMatched = pantryNeeded.filter(
      (item) => activePantryKeys.has(normalizeIngredient(item)) || hasMatch(item)
    ).length;
    const pantryRatio = pantryNeeded.length > 0 ? pantryMatched / pantryNeeded.length : 1;

    const percent = Math.round((coreRatio * 0.85 + pantryRatio * 0.15) * 100);
    return {
      hasInput: true,
      percent: matchedCore.length === 0 ? 0 : percent,
      matchedCoreCount: matchedCore.length,
      totalCoreCount: core.length,
      missingCore
    };
  }

  return {
    QUICK_INGREDIENTS,
    PANTRY_ITEMS,
    normalizeIngredient,
    scoreRecipe
  };
})();
