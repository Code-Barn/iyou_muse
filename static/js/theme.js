(function () {
  const KEY = "iyou_theme";
  const html = document.documentElement;

  function setCookie(name, value, days = 365) {
    const expires = new Date(Date.now() + days * 864e5).toUTCString();
    document.cookie = `${name}=${encodeURIComponent(value)}; expires=${expires}; path=/; SameSite=Lax`;
  }

  function apply(theme) {
    if (theme === "light") {
      html.classList.remove("dark");
    } else {
      html.classList.add("dark");
    }
  }

  function initTheme() {
    let saved = null;
    try {
      saved = localStorage.getItem(KEY);
    } catch (e) {}

    if (!saved) {
      const cookieMatch = document.cookie.match(/(?:^|; )iyou_theme=([^;]*)/);
      if (cookieMatch) {
        saved = decodeURIComponent(cookieMatch[1]);
      } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
        saved = "dark";
      } else {
        saved = "dark";
      }
    }
    apply(saved);

    const btn = document.getElementById("theme-toggle");
    if (btn && !btn.dataset.themeBound) {
      btn.dataset.themeBound = "true";
      btn.addEventListener("click", function () {
        const isDark = html.classList.contains("dark");
        const next = isDark ? "light" : "dark";
        try {
          localStorage.setItem(KEY, next);
        } catch (e) {}
        setCookie(KEY, next);
        apply(next);
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initTheme);
  } else {
    initTheme();
  }
})();
