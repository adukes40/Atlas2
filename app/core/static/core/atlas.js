// Pop-up menus (<details class="pop">) close on a click outside them or Esc,
// and opening one closes any other.
(function () {
  function closeAll(except) {
    document.querySelectorAll("details.pop[open]").forEach(function (pop) {
      if (!except || !pop.contains(except)) pop.removeAttribute("open");
    });
  }
  document.addEventListener("click", function (event) { closeAll(event.target); });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      var open = document.querySelector("details.pop[open]");
      closeAll(null);
      if (open) open.querySelector("summary").focus();
    }
  });
})();

// On "Auto" the page follows the device, so the switch offers the other mode.
(function () {
  var button = document.querySelector(".mode button[data-auto='1']");
  if (button && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    button.value = "light";
    button.setAttribute("aria-label", "Switch to light mode");
    button.title = "Switch to light mode";
  }
})();

// A running sync: fetch its progress every few seconds; reload when it ends
// so the page shows the new data.
(function () {
  function poll() {
    var live = document.querySelector("[data-sync-progress]");
    if (!live) return;
    fetch(live.getAttribute("data-sync-progress"), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.text() : Promise.reject(); })
      .then(function (html) {
        var box = document.createElement("div");
        box.innerHTML = html.trim();
        var next = box.firstElementChild;
        if (!next || next.hasAttribute("data-sync-done")) return location.reload();
        live.replaceWith(next);
        setTimeout(poll, 3000);
      })
      .catch(function () { setTimeout(poll, 10000); });
  }
  setTimeout(poll, 3000);
})();

// The search box: a menu of people and devices from the nightly copy as
// someone types. Nothing is picked until an arrow key is pressed, so a scanned
// tag followed by Enter still looks up exactly what was scanned.
(function () {
  var input = document.getElementById("q");
  var form = input && input.form;
  if (!form || !form.dataset.suggest) return;
  var timer, asked = "";
  input.setAttribute("aria-controls", "q-menu");
  input.setAttribute("aria-expanded", "false");
  function menu() { return document.getElementById("q-menu"); }
  function close() { var m = menu(); if (m) m.remove(); input.setAttribute("aria-expanded", "false"); }
  function ask() {
    var q = input.value.trim();
    if (q.length < 2) return close();
    asked = q;
    fetch(form.dataset.suggest + "?q=" + encodeURIComponent(q), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.text() : ""; })
      .then(function (html) {
        if (q !== asked || q !== input.value.trim()) return;  // an older answer
        close();
        if (!html.trim()) return;
        input.insertAdjacentHTML("afterend", html.trim());
        input.setAttribute("aria-expanded", "true");
      })
      .catch(close);
  }
  input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(ask, 150); });
  input.addEventListener("keydown", function (event) {
    var m = menu();
    if (!m) return;
    var options = Array.prototype.slice.call(m.querySelectorAll("[role=option]"));
    var at = options.findIndex(function (o) { return o.classList.contains("on"); });
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (at >= 0) options[at].classList.remove("on");
      at = event.key === "ArrowDown" ? Math.min(at + 1, options.length - 1) : Math.max(at - 1, -1);
      if (at >= 0) { options[at].classList.add("on"); input.setAttribute("aria-activedescendant", options[at].id = "q-opt-" + at); }
      else input.removeAttribute("aria-activedescendant");
    } else if (event.key === "Enter" && at >= 0) {
      event.preventDefault();
      location.href = options[at].href;
    } else if (event.key === "Escape") {
      close();
    }
  });
  document.addEventListener("click", function (event) { if (!form.contains(event.target)) close(); });
  form.addEventListener("submit", close);
})();
