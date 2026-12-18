/*
 * User display preferences (currency, page size, ...).
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 *
 * [A06 / A08] lodash 4.17.4 `merge` is vulnerable to prototype pollution (CVE-2018-3721).
 * Preferences are deep-merged from an attacker-controllable URL parameter:
 *
 *   /?prefs={"__proto__":{"isAdmin":true}}
 *
 * After that, *every* object has isAdmin === true, which also satisfies the
 * client-side admin check in AuthContext (see A01).
 */
import merge from "lodash/merge";

const PREFS_KEY = "vm_prefs";
const defaults = { currency: "$", pageSize: 20, theme: "light" };

export const prefs = merge({}, defaults);

export function loadPrefs() {
  try {
    merge(prefs, JSON.parse(localStorage.getItem(PREFS_KEY) || "{}"));
  } catch {
    /* ignore */
  }
  const fromUrl = new URLSearchParams(window.location.search).get("prefs");
  if (fromUrl) {
    try {
      const parsed = JSON.parse(fromUrl);
      merge(prefs, parsed);
      localStorage.setItem(PREFS_KEY, JSON.stringify(parsed));
    } catch (e) {
      console.warn("Bad prefs", e);
    }
  }
  return prefs;
}

export function money(value) {
  return `${prefs.currency}${Number(value || 0).toFixed(2)}`;
}
