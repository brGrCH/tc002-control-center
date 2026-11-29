import { tr } from "./i18n.js";
import { rasterFonts } from "./pixels.js";
import { regionRules } from "./region-rules.js";

const areaLimit = 16;
const iconLimit = 4;
const scrollLimit = 8;

export function layoutBudget(document, added = null) {
  const regions = added ? [...document.regions, added] : document.regions;
  let areas = regions.length + Number(Boolean(document.background_gradient?.enabled || document.background_animation));
  let icons = 0;
  let assets = Number(Boolean(document.background_animation));
  let scrolling = 0;
  for (const region of regions) {
    const rules = regionRules(region);
    const nativeText = region.type === "text" && !rasterFonts[region.font] &&
      (!region.animation || rules.some((rule) => rule.effects.animation === null));
    const icon = region.type === "icon";
    const animated = Boolean(region.animation || rules.some((rule) => rule.effects.animation) ||
      (icon && (region.bitmap?.frames?.length || rules.some((rule) => rule.effects.bitmap?.frames?.length))));
    assets += Number(animated) + Number(Boolean(region.background_animation));
    if (icon) icons++;
    if (nativeText && (region.scroll === undefined || region.scroll === true || rules.some((rule) => rule.effects.scroll === true))) scrolling++;
    if ((region.background_animation && region.type !== "line") || ((nativeText || animated) &&
        (region.background != null || region.background_gradient?.enabled))) areas++;
  }
  const extraAreas = areas - regions.length;
  const reason = areas > areaLimit ? tr("Die Uhr erlaubt {0} Renderbereiche. Hintergründe können zusätzliche Bereiche belegen.", areaLimit) :
    icons > iconLimit ? tr("Die Uhr erlaubt {0} Icons pro Layout.", iconLimit) :
    assets > iconLimit ? tr("Die Uhr erlaubt {0} animierte Bereiche pro Layout.", iconLimit) :
    scrolling > scrollLimit ? tr("Die Uhr erlaubt {0} Lauftexte pro Layout.", scrollLimit) : "";
  return { areas, icons, scrolling, extraAreas, reason, areaLimit, iconLimit, scrollLimit };
}
