// Google Analytics 4, loaded as a file: the Content-Security-Policy allows no inline scripts.
// Used only when mkdocs.yml sets extra.analytics (see overrides/partials/integrations/analytics.html).
(function () {
  var property = document.currentScript.dataset.property;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", property);
  var script = document.createElement("script");
  script.async = true;
  script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(property);
  document.head.appendChild(script);
})();
