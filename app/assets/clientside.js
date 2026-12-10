window.dash_clientside = Object.assign({}, window.dash_clientside, {
  juris: {
    toggleSidebar: function (nClicks, collapsed) {
      var next = nClicks ? !collapsed : Boolean(collapsed);
      document.documentElement.classList.toggle("ji-sidebar-collapsed", next);
      return [next, next ? "ji-shell is-collapsed" : "ji-shell"];
    },
    toggleTheme: function (nClicks, current) {
      var next = current === "dark" ? "light" : "dark";
      if (!nClicks) {
        try {
          next = localStorage.getItem("ji-theme") || "light";
        } catch (e) {
          next = "light";
        }
      }
      document.documentElement.setAttribute("data-theme", next);
      try {
        localStorage.setItem("ji-theme", next);
      } catch (e) {}
      document.documentElement.style.colorScheme = next;
      return next;
    },
    markRefresh: function () {
      return "ji-grid is-refreshing";
    },
    clearRefresh: function () {
      return "ji-grid";
    },
  },
});

function jiPlaceTip(wrap) {
  var box = wrap && wrap.querySelector(".ji-tip-box");
  var btn = wrap && wrap.querySelector(".ji-info");
  if (!box || !btn) return;
  box.style.display = "block";
  var pad = 12;
  var r = btn.getBoundingClientRect();
  var bw = box.offsetWidth;
  var bh = box.offsetHeight;
  var left = r.left;
  if (left + bw > window.innerWidth - pad) left = window.innerWidth - bw - pad;
  if (left < pad) left = pad;
  var top = r.bottom + 8;
  if (top + bh > window.innerHeight - pad) {
    var above = r.top - bh - 8;
    top = above >= pad ? above : Math.max(pad, window.innerHeight - bh - pad);
  }
  box.style.left = left + "px";
  box.style.top = top + "px";
  box.style.right = "auto";
}

function jiHideTip(wrap) {
  if (!wrap || wrap.classList.contains("is-open")) return;
  var box = wrap.querySelector(".ji-tip-box");
  if (box) box.style.display = "";
}

document.addEventListener(
  "pointerenter",
  function (e) {
    var wrap = e.target.closest && e.target.closest(".ji-tip");
    if (wrap) jiPlaceTip(wrap);
  },
  true
);
document.addEventListener(
  "pointerleave",
  function (e) {
    var wrap = e.target.closest && e.target.closest(".ji-tip");
    if (!wrap) return;
    if (wrap.contains(e.relatedTarget)) return;
    jiHideTip(wrap);
  },
  true
);
window.addEventListener("resize", function () {
  document.querySelectorAll(".ji-tip.is-open, .ji-tip:hover").forEach(jiPlaceTip);
});
document.addEventListener("scroll", function () {
  document.querySelectorAll(".ji-tip.is-open").forEach(jiPlaceTip);
}, true);

document.addEventListener("click", function (e) {
  var tipBtn = e.target.closest(".ji-tip .ji-info");
  var open = document.querySelectorAll(".ji-tip.is-open");
  if (tipBtn) {
    var wrap = tipBtn.closest(".ji-tip");
    var was = wrap.classList.contains("is-open");
    open.forEach(function (el) {
      el.classList.remove("is-open");
      jiHideTip(el);
    });
    if (!was) {
      wrap.classList.add("is-open");
      jiPlaceTip(wrap);
    } else {
      jiHideTip(wrap);
    }
    e.preventDefault();
    e.stopPropagation();
    return;
  }
  open.forEach(function (el) {
    if (!el.contains(e.target)) {
      el.classList.remove("is-open");
      jiHideTip(el);
    }
  });
  var btn = e.target.closest("button");
  if (!btn) return;
  if (btn.classList.contains("ji-full-btn")) {
    var card = btn.closest(".ji-chart");
    if (card) {
      card.classList.toggle("is-full");
      window.dispatchEvent(new Event("resize"));
    }
    return;
  }
  if (btn.id === "geo-mapa" || btn.id === "geo-rank") {
    window.setTimeout(function () {
      window.dispatchEvent(new Event("resize"));
    }, 80);
  }
});

(function () {
  window.__jiKpi = window.__jiKpi || {};

  function fmt(n, kind) {
    if (kind === "pct") {
      return (
        n.toLocaleString("pt-BR", {
          minimumFractionDigits: 1,
          maximumFractionDigits: 1,
        }) + "%"
      );
    }
    return Math.round(n).toLocaleString("pt-BR");
  }

  function animate(el, from, to, kind) {
    var reduce =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) {
      el.textContent = fmt(to, kind);
      return;
    }
    if (el._raf) cancelAnimationFrame(el._raf);
    var start = performance.now();
    var dur = 520;
    function tick(now) {
      var p = Math.min(1, (now - start) / dur);
      var e = 1 - Math.pow(1 - p, 3);
      el.textContent = fmt(from + (to - from) * e, kind);
      if (p < 1) el._raf = requestAnimationFrame(tick);
      else el.textContent = fmt(to, kind);
    }
    el._raf = requestAnimationFrame(tick);
  }

  function scan() {
    document.querySelectorAll("[data-kpi-target]").forEach(function (el) {
      var to = parseFloat(el.getAttribute("data-kpi-target"));
      if (Number.isNaN(to)) return;
      var kind = el.getAttribute("data-kpi-kind") || "int";
      var token = to + ":" + kind;
      if (el.dataset.kpiToken === token) return;
      var from = window.__jiKpi[el.id];
      if (from === undefined) from = 0;
      el.dataset.kpiToken = token;
      window.__jiKpi[el.id] = to;
      animate(el, from, to, kind);
    });
  }

  function boot() {
    var obs = new MutationObserver(scan);
    obs.observe(document.body, {
      subtree: true,
      childList: true,
      attributes: true,
      attributeFilter: ["data-kpi-target"],
    });
    scan();
  }

  if (document.body) boot();
  else document.addEventListener("DOMContentLoaded", boot);
})();

(function localeUi() {
  var fixos = {
    "No options": "Nenhuma opção",
    "Loading...": "Carregando…",
    "Select...": "Selecionar…",
    "Select": "Selecionar",
    "Previous": "Anterior",
    "Next": "Próxima",
  };

  function textoFolha(el) {
    if (!el || el.nodeType !== 1 || el.children.length) return;
    var t = (el.textContent || "").trim();
    var m = t.match(/^(\d+) selected$/i);
    if (m) {
      el.textContent = m[1] === "1" ? "1 selecionado" : m[1] + " selecionados";
      return;
    }
    if (fixos[t]) el.textContent = fixos[t];
  }

  function varrer(raiz) {
    if (!raiz || !raiz.querySelectorAll) return;
    raiz.querySelectorAll("span, div, button, p, a").forEach(textoFolha);
    textoFolha(raiz);
    raiz.querySelectorAll("input").forEach(function (inp) {
      var ph = inp.getAttribute("placeholder") || "";
      if (/^filter data$/i.test(ph)) inp.setAttribute("placeholder", "Filtrar");
    });
  }

  var obs = new MutationObserver(function (muts) {
    muts.forEach(function (m) {
      m.addedNodes.forEach(function (n) {
        if (n.nodeType === 1) varrer(n);
      });
      if (m.type === "characterData" && m.target && m.target.parentElement) {
        textoFolha(m.target.parentElement);
      }
    });
  });

  function start() {
    varrer(document.body);
    obs.observe(document.body, { subtree: true, childList: true, characterData: true });
  }

  if (document.body) start();
  else document.addEventListener("DOMContentLoaded", start);
})();
