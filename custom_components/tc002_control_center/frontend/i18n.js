import { english } from "./messages-en.js";

let language = "en";
const languageListeners = [];

export function uiLanguage(hass) {
  const value = hass?.language || hass?.locale?.language || "";
  return /^de(?:[-_]|$)/i.test(value) ? "de" : "en";
}

export function uiLocale() {
  return language === "de" ? "de-CH" : "en-GB";
}

export function setUiLanguage(value) {
  if (value === language) return;
  language = value;
  for (const update of languageListeners) update();
}

export function onLanguageChange(update) {
  languageListeners.push(update);
  update();
}

export function tr(message, ...values) {
  const translated = language === "de" ? message : (Object.hasOwn(english, message) ? english[message] : message);
  return values.length ? translated.replace(/\{(\d+)\}/g, (match, index) =>
    index < values.length ? String(values[index]) : match) : translated;
}
