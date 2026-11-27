// The theme's inline head script, as a file (see overrides/partials/javascripts/base.html).
// The blog lives at the root of its domain, so the theme's storage scope is "/".
window.__md_scope = new URL("/", location);
window.__md_hash = (value) => [...value].reduce((hash, char) => (hash << 5) - hash + char.charCodeAt(0), 0);
window.__md_get = (key, storage = localStorage, scope = window.__md_scope) =>
  JSON.parse(storage.getItem(scope.pathname + "." + key));
window.__md_set = (key, value, storage = localStorage, scope = window.__md_scope) => {
  try {
    storage.setItem(scope.pathname + "." + key, JSON.stringify(value));
  } catch (e) {
    // No storage (private window).
  }
};
document.documentElement.setAttribute("data-platform", navigator.platform);
