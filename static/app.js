(() => {
  "use strict";
  const DEMO = false;
  const $ = (s, r = document) => r.querySelector(s),
    $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const roleTitle = (role) =>
    ({
      admin: "Administrator",
      manager: "Manager",
      it_support: "IT Support",
      office: "Office (TV view)",
      user: "User",
      viewer: "User",
    })[role] || "User";
  const P = {
    back: '<path d="M15 6l-6 6 6 6"/>',
    next: '<path d="M9 6l6 6-6 6"/>',
    cam: '<path d="M3 8a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M15 10l6-3v10l-6-3"/>',
    camoff:
      '<path d="M3 8a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M15 10l6-3v10l-6-3"/><path d="M3 3l18 18"/>',
    expand: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    search: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4-4"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12h10l1-12M9 7V4h6v3"/>',
    key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3"/>',
    out: '<path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9"/>',
    logo: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3.5"/><path d="M12 3v2.5M21 12h-2.5"/>',
    refresh: '<path d="M20 11a8 8 0 1 0-2 5.3M20 4v7h-7"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16.5v.5"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
    user: '<path d="M20 21a8 8 0 0 0-16 0"/><circle cx="12" cy="8" r="4"/>',
    more: '<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/>',
    moon: '<path d="M20.8 13.2A8.5 8.5 0 0 1 10.8 3.2 8.5 8.5 0 1 0 20.8 13.2Z"/>',
  };
  Object.assign(P, {
    bell: '<path d="M6 9a6 6 0 1 1 12 0c0 5 2 6 2 6H4s2-1 2-6"/><path d="M10 19a2 2 0 0 0 4 0"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    tick: '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    cross: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
  });
  const ic = (n) =>
    `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${P[n]}</svg>`;

  const creditBadge = (extraClass) =>
    `<span class="credit-badge ${extraClass || ""}"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2 9.5 8.5 3 10l5 4.3L6.5 21 12 17.3 17.5 21 16 14.3l5-4.3-6.5-1.5z"/></svg><span>Designed &amp; built by <b>Asif Ali</b></span></span>`;

  let savedTheme = null;
  try {
    savedTheme = localStorage.getItem("camera-dashboard-theme");
  } catch {}
  if (savedTheme === "light" || savedTheme === "dark") document.documentElement.dataset.theme = savedTheme;
  const activeTheme = () =>
    document.documentElement.dataset.theme ||
    (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
  function refreshThemeButtons() {
    const theme = activeTheme(),
      label = `Switch to ${theme === "dark" ? "light" : "dark"} theme`;
    $$(".theme-toggle").forEach((b) => {
      b.innerHTML = ic(theme === "dark" ? "sun" : "moon");
      b.setAttribute("aria-label", label);
      b.dataset.tooltip = label;
      b.removeAttribute("title");
    });
  }
  function toggleTheme() {
    const next = activeTheme() === "dark" ? "light" : "dark";
    const apply = () => {
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem("camera-dashboard-theme", next);
      } catch {}
      refreshThemeButtons();
    };
    if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches)
      document.startViewTransition(apply);
    else apply();
  }

  /* ---------- state, api, routing ---------- */
  let me,
    cleanups = [],
    path = "/",
    adminTab = "locations",
    introPlayed = false,
    warmLocations = null;
  const A = $("#app");
  const FRIENDLY = {
    429: "Too many tries. Please wait a few minutes and try again.",
    403: "You do not have access to this. Ask your admin if you need it.",
    404: "We could not find that.",
    503: "The camera service is not running right now. Please contact IT.",
    502: "The camera did not respond. It may be offline.",
  };
  async function api(p, m = "GET", b) {
    let r;
    try {
      r = await fetch("/api/" + p, {
        method: m,
        headers: b ? { "Content-Type": "application/json" } : {},
        body: b ? JSON.stringify(b) : undefined,
      });
    } catch {
      throw new Error("Cannot reach the server. Check your network and try again.");
    }
    if (r.status === 401 && p !== "login" && p !== "me") {
      me = null;
      render();
      throw new Error("Please sign in again.");
    }
    if (!r.ok) {
      let d = "";
      try {
        d = (await r.json()).detail;
      } catch {}
      throw new Error(
        r.status === 401
          ? "Username or password is not correct."
          : r.status === 403 && typeof d === "string" && d
            ? d
            : r.status === 400 || r.status === 409 || r.status === 422
              ? (typeof d === "string" && d) || "Please check the details and try again."
              : FRIENDLY[r.status] || d || "Something went wrong. Please try again.",
      );
    }
    return r.json();
  }
  const cur = () => (DEMO ? path : location.hash.slice(1) || "/");
  function go(p, replace) {
    if (DEMO) {
      path = p;
      window.scrollTo(0, 0);
      return render();
    }
    if (location.hash.slice(1) === p || (p === "/" && !location.hash)) return render();
    replace ? location.replace("#" + p) : (location.hash = p);
  }
  window.addEventListener("hashchange", () => {
    if (!DEMO) {
      window.scrollTo(0, 0);
      render();
    }
  });
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-go]");
    if (t && t.getAttribute("aria-disabled") !== "true") go(t.dataset.go);
  });

  /* ---------- small helpers ---------- */
  function toast(msg, bad) {
    let w = $(".toasts");
    if (!w) {
      w = document.createElement("div");
      w.className = "toasts";
      w.setAttribute("role", "status");
      document.body.appendChild(w);
    }
    const t = document.createElement("div");
    t.className = "toast" + (bad ? " bad" : "");
    t.textContent = msg;
    w.appendChild(t);
    setTimeout(() => t.remove(), bad ? 5000 : 3000);
  }
  function datePickerMarkup(id, value, minDate) {
    const display = value
      ? new Date(`${value}T12:00:00`).toLocaleDateString(undefined, {
          month: "short",
          day: "numeric",
          year: "numeric",
        })
      : "Choose date";
    return `<div class="date-picker" data-date-picker="${id}" ${minDate ? `data-min-date="${minDate}"` : ""}><input id="${id}" type="hidden" value="${value}" required><button class="date-picker-trigger" id="${id}-trigger" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="${id}-calendar"><span data-date-label>${display}</span>${ic("calendar")}</button><div class="date-picker-popover" id="${id}-calendar" role="dialog" aria-label="Choose a date" hidden><div class="date-picker-month"><button type="button" data-month-step="-1" aria-label="Previous month">‹</button><b data-month-title></b><button type="button" data-month-step="1" aria-label="Next month">›</button></div>
<div class="date-picker-weekdays" aria-hidden="true">${["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((day) => `<span>${day}</span>`).join("")}</div><div class="date-picker-days" role="grid"></div><div class="date-picker-footer"><button type="button" data-date-clear>Clear</button><button type="button" class="btn primary" data-date-select>Select</button><button type="button" data-date-today>Today</button></div>
${minDate ? `<p class="dim date-picker-min-note">Recordings before ${new Date(`${minDate}T12:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })} are not available on this NVR.</p>` : ""}</div></div>`;
  }
  function initDatePickers() {
    const iso = (d) =>
      `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const parse = (value) => {
      if (!value) return null;
      const [year, month, day] = value.split("-").map(Number);
      return new Date(year, month - 1, day);
    };
    const today = iso(new Date());
    $$(".date-picker").forEach((root) => {
      const valueInput = $('input[type="hidden"]', root),
        trigger = $(".date-picker-trigger", root),
        popover = $(".date-picker-popover", root),
        title = $("[data-month-title]", root),
        days = $(".date-picker-days", root),
        label = $("[data-date-label]", root);
      const minDate = root.dataset.minDate ? parse(root.dataset.minDate) : null;
      let draft = valueInput.value,
        view = parse(draft) || new Date();
      view.setDate(1);
      const close = () => {
        popover.hidden = true;
        trigger.setAttribute("aria-expanded", "false");
      };
      const draw = () => {
        title.textContent = view.toLocaleDateString(undefined, { month: "long", year: "numeric" });
        const first = new Date(view.getFullYear(), view.getMonth(), 1);
        first.setDate(1 - first.getDay());
        days.innerHTML = Array.from({ length: 42 }, (_, index) => {
          const date = new Date(first);
          date.setDate(first.getDate() + index);
          const key = iso(date),
            outside = date.getMonth() !== view.getMonth(),
            beforeMin = minDate && date < minDate;
          return `<button type="button" role="gridcell" class="date-picker-day${outside ? " outside-month" : ""}${key === draft ? " selected" : ""}${key === today ? " today" : ""}${beforeMin ? " disabled" : ""}" data-calendar-date="${key}" ${beforeMin ? "disabled" : ""} aria-disabled="${beforeMin ? "true" : "false"}" aria-label="${date.toLocaleDateString(undefined, { month: "long", day: "numeric", year: "numeric" })}" aria-pressed="${key === draft}">${date.getDate()}</button>`;
        }).join("");
      };
      const commit = (value) => {
        valueInput.value = value;
        draft = value;
        label.textContent = value
          ? parse(value).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })
          : "Choose date";
        valueInput.dispatchEvent(new Event("input", { bubbles: true }));
        close();
        trigger.focus();
      };
      trigger.addEventListener("click", () => {
        if (!popover.hidden) {
          close();
          return;
        }
        $$(".date-picker-popover").forEach((other) => (other.hidden = true));
        $$(".date-picker-trigger").forEach((other) => other.setAttribute("aria-expanded", "false"));
        draft = valueInput.value;
        view = parse(draft) || new Date();
        view.setDate(1);
        draw();
        popover.hidden = false;
        trigger.setAttribute("aria-expanded", "true");
      });
      root.addEventListener("click", (event) => {
        const step = event.target.closest("[data-month-step]");
        if (step) {
          view = new Date(view.getFullYear(), view.getMonth() + Number(step.dataset.monthStep), 1);
          draw();
          return;
        }
        const day = event.target.closest("[data-calendar-date]");
        if (day) {
          draft = day.dataset.calendarDate;
          draw();
          return;
        }
        if (event.target.closest("[data-date-clear]")) {
          commit("");
          return;
        }
        if (event.target.closest("[data-date-today]")) {
          draft = today;
          view = parse(today);
          view.setDate(1);
          draw();
          return;
        }
        if (event.target.closest("[data-date-select]")) {
          if (!draft) {
            toast("Choose a date, or select Today.", true);
            return;
          }
          commit(draft);
        }
      });
      const outside = (event) => {
        if (!root.contains(event.target)) close();
      };
      document.addEventListener("pointerdown", outside);
      cleanups.push(() => document.removeEventListener("pointerdown", outside));
      popover.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
          close();
          trigger.focus();
        }
      });
    });
  }
  function ask({ title, text, fields = [], ok = "OK", danger, className = "" }) {
    return new Promise((res) => {
      const o = document.createElement("div");
      o.className = "ovl";
      const checkOption = ([v, l, sub], checked, locationMap) =>
        `<label class="check-option" data-search-text="${esc((l + " " + (sub || "")).toLowerCase())}" ${locationMap ? `data-location-id="${esc(locationMap[v])}"` : ""}><input type="checkbox" value="${esc(v)}" ${checked ? "checked" : ""}><span>${sub ? `<b>${esc(l)}</b><small class="check-sub">${esc(sub)}</small>` : esc(l)}</span></label>`;
      const checkgroupBody = (f, i) => {
        const assigned = new Set((f.value || []).map(String));
        if (f.split) {
          const left = f.options.filter(([v]) => !assigned.has(String(v)));
          const right = f.options.filter(([v]) => assigned.has(String(v)));
          const col = (label, opts, extraClass) =>
            `<div class="checklist-col ${extraClass || ""}"><div class="checklist-col-head">${esc(label)} <span class="checklist-count">${opts.length}</span></div><div class="search checklist-col-search">${ic("search")}<input type="search" data-tv-search placeholder="Search ${esc(label.toLowerCase())}" aria-label="Search ${esc(label)}"><button type="button" class="checklist-col-search-clear" data-tv-search-clear hidden aria-label="Clear search">${ic("x")}</button></div><div class="checklist-col-body">${opts.map((opt) => checkOption(opt, assigned.has(String(opt[0])))).join("")}<span class="checklist-empty" data-empty ${opts.length ? "hidden" : ""}>None</span><span class="checklist-empty" data-search-empty hidden>No matches</span></div></div>`;
          return `<div id="dl${i}" class="checklist checklist-split" role="group" aria-labelledby="dl${i}-label">${col("Not on this TV", left)}${col("On this TV", right, "checklist-col-configured")}</div>`;
        }
        return `<div id="dl${i}" class="checklist ${f.options.some((x) => x[2]) ? "rich" : ""}" role="group" aria-labelledby="dl${i}-label">${f.options.length ? f.options.map((opt) => checkOption(opt, assigned.has(String(opt[0])), f.locationMap)).join("") : '<span class="checklist-empty">No options available.</span>'}${f.locationMap && f.options.length ? '<span class="checklist-empty" data-no-visible hidden>No areas match the selected locations.</span>' : ""}</div>`;
      };
      o.innerHTML = `<form class="dlg ${esc(className)}" role="dialog" aria-modal="true" aria-label="${esc(title)}" autocomplete="off"><h2>${esc(title)}</h2>${text ? `<p class="mu">${esc(text)}</p>` : ""}
    ${fields.map((f, i) => `<div class="field ${f.layout === "full" ? "full" : ""} ${f.type === "checkgroup" ? "checkgroup-field" : ""}"><label ${f.type === "checkgroup" ? `id="dl${i}-label"` : `for="dl${i}"`}>${esc(f.label)}</label>${f.type === "checkgroup" ? checkgroupBody(f, i) :f.type === "select" ? `<select id="dl${i}" ${!f.optional ? "required" : ""}>${f.options.map(([v, l]) => `<option value="${esc(v)}" ${String(v) === String(f.value) ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>` : `<input id="dl${i}" type="${f.type || "text"}" autocomplete="off" ${f.value !== undefined ? `value="${esc(f.value)}"` : ""} ${!f.optional ? "required" : ""}>`}${f.type === "password" ? '<span class="caps-warning" role="status" aria-live="polite" hidden>Caps Lock is on</span>' : ""}</div>`).join("")}
    <div class="acts"><button type="button" class="btn" data-x>Cancel</button><button class="btn ${danger ? "danger" : "primary"}">${esc(ok)}</button></div></form>`;
      const done = (v) => {
        o.remove();
        res(v);
      };
      fields.forEach((f, i) => {
        if (!f.locationMap) return;
        const areaList = $("#dl" + i, o),
          scope = $("#dl" + f.locationScopeIndex, o),
          locations = $("#dl" + f.locationIdsIndex, o);
        const filterAreas = () => {
          const ids = new Set($$("input:checked", locations).map((x) => x.value));
          let shown = 0;
          $$(".check-option", areaList).forEach((option) => {
            const visible = scope.value === "1" || ids.has(String(option.dataset.locationId));
            option.hidden = !visible;
            if (!visible) option.querySelector("input").checked = false;
            else shown++;
          });
          const empty = $("[data-no-visible]", areaList);
          if (empty) empty.hidden = shown > 0;
        };
        scope.addEventListener("change", filterAreas);
        locations.addEventListener("change", filterAreas);
        filterAreas();
      });
      fields.forEach((f, i) => {
        if (f.type !== "checkgroup" || !f.split) return;
        const container = $("#dl" + i, o);
        const cols = $$(".checklist-col", container);
        const [leftCol, rightCol] = cols;
        const leftBody = $(".checklist-col-body", leftCol);
        const rightBody = $(".checklist-col-body", rightCol);
        const updateCounts = () => {
          [
            [leftCol, leftBody],
            [rightCol, rightBody],
          ].forEach(([col, body]) => {
            const count = $$(".check-option", body).length;
            $(".checklist-count", col).textContent = count;
            $("[data-empty]", body).hidden = count > 0;
          });
        };
        const applyColSearch = (col, body) => {
          const input = $("[data-tv-search]", col);
          const clearBtn = $("[data-tv-search-clear]", col);
          const query = (input.value || "").trim().toLowerCase();
          if (clearBtn) clearBtn.hidden = !query;
          let shown = 0;
          $$(".check-option", body).forEach((opt) => {
            const match = !query || (opt.dataset.searchText || "").includes(query);
            opt.hidden = !match;
            if (match) shown++;
          });
          const searchEmpty = $("[data-search-empty]", body);
          if (searchEmpty) searchEmpty.hidden = !query || shown > 0;
        };
        cols.forEach((col) => {
          const body = $(".checklist-col-body", col);
          const input = $("[data-tv-search]", col);
          const clearBtn = $("[data-tv-search-clear]", col);
          input.addEventListener("input", () => applyColSearch(col, body));
          if (clearBtn)
            clearBtn.addEventListener("click", () => {
              input.value = "";
              applyColSearch(col, body);
              input.focus();
            });
        });
        container.addEventListener("change", (e) => {
          const checkbox = e.target.closest('input[type="checkbox"]');
          if (!checkbox) return;
          const label = checkbox.closest(".check-option");
          if (!label) return;
          const movingToRight = checkbox.checked;
          const targetBody = movingToRight ? rightBody : leftBody;
          const targetCol = movingToRight ? rightCol : leftCol;
          const leaveClass = movingToRight ? "co-leaving-right" : "co-leaving-left";
          const enterClass = movingToRight ? "co-entering-right" : "co-entering-left";
          label.classList.add(leaveClass);
          setTimeout(() => {
            label.classList.remove(leaveClass);
            targetBody.insertBefore(label, targetBody.firstChild);
            label.classList.add(enterClass);
            updateCounts();
            applyColSearch(targetCol, targetBody);
            setTimeout(() => label.classList.remove(enterClass), 280);
          }, 200);
        });
      });
      if (className.includes("access-dialog")) {
        const role = $("#dl0", o),
          locationScope = $("#dl1", o),
          locationChecks = $("#dl2", o),
          areaScope = $("#dl3", o),
          areaChecks = $("#dl4", o);
        const scoped = () => ["user", "it_support"].includes(role.value);
        const updateAccessFields = () => {
          locationChecks.closest(".field").hidden = locationScope.value === "1";
          areaScope.closest(".field").hidden = !scoped();
          areaChecks.closest(".field").hidden = !scoped() || areaScope.value !== "selected";
        };
        role.addEventListener("change", updateAccessFields);
        locationScope.addEventListener("change", updateAccessFields);
        areaScope.addEventListener("change", updateAccessFields);
        updateAccessFields();
      }
      o.querySelectorAll('input[type="password"]').forEach((input) => {
        const warning = input.closest(".field").querySelector(".caps-warning");
        let capsLockOn = false;
        const update = (e) => {
          capsLockOn = e.getModifierState("CapsLock");
          warning.hidden = !capsLockOn;
        };
        input.addEventListener("keydown", update);
        input.addEventListener("keyup", update);
        input.addEventListener("focus", () => {
          warning.hidden = !capsLockOn;
        });
        input.addEventListener("blur", () => {
          warning.hidden = true;
        });
      });
      o.querySelector("[data-x]").onclick = () => done(null);
      o.addEventListener("mousedown", (e) => {
        if (e.target === o) done(null);
      });
      o.querySelector("form").onsubmit = (e) => {
        e.preventDefault();
        const v = fields.map((f, i) => {
          const input = $("#dl" + i, o);
          return f.type === "checkgroup" ? $$("input:checked", input).map((x) => x.value) : input.value;
        });
        if (fields.some((f, i) => !f.optional && (Array.isArray(v[i]) ? !v[i].length : !v[i].trim()))) {
          toast("Please fill in every required box.", true);
          return;
        }
        done(v);
      };
      document.body.appendChild(o);
      (o.querySelector("input,select") || o.querySelector(".btn.primary,.btn.danger")).focus();
    });
  }
  function askReason({ title, text, label, ok = "Send", danger }) {
    return new Promise((res) => {
      const o = document.createElement("div");
      o.className = "ovl";
      o.innerHTML = `<form class="dlg" role="dialog" aria-modal="true" aria-label="${esc(title)}" autocomplete="off"><h2>${esc(title)}</h2>${text ? `<p class="mu">${esc(text)}</p>` : ""}<div class="field full"><label for="reason-box">${esc(label)}</label><textarea id="reason-box" rows="4" maxlength="300" required></textarea></div>
<div class="acts"><button type="button" class="btn" data-x>Cancel</button><button class="btn ${danger ? "danger" : "primary"}">${esc(ok)}</button></div></form>`;
      const done = (v) => {
        o.remove();
        res(v);
      };
      o.querySelector("[data-x]").onclick = () => done(null);
      o.addEventListener("mousedown", (e) => {
        if (e.target === o) done(null);
      });
      o.querySelector("form").onsubmit = (e) => {
        e.preventDefault();
        const v = $("#reason-box", o).value.trim();
        if (v.length < 3) {
          toast("Please write a short reason.", true);
          return;
        }
        done(v);
      };
      document.body.appendChild(o);
      $("#reason-box", o).focus();
    });
  }
  /* ---------- request notifications (bell) for everyone except admin ---------- */
  let myReq = [],
    myReqTimer = null,
    reviewPending = 0,
    reviewTimer = null,
    feedbackUnseen = 0,
    feedbackTimer = null;
  const seenKey = () => `nvr_seen_${me.username}`;
  const getSeen = () => {
      try {
        return +localStorage.getItem(seenKey()) || 0;
      } catch {
        return 0;
      }
    },
    setSeen = (v) => {
      try {
        localStorage.setItem(seenKey(), String(v));
      } catch {}
    };
  function renderBell() {
    const btn = $("#notif-btn");
    if (!btn) return;
    const seen = getSeen(),
      unseen = myReq.filter((x) => x.status !== "pending" && (x.decided_ts || 0) > seen).length,
      pend = myReq.filter((x) => x.status === "pending").length;
    btn.innerHTML = `${ic("bell")}${unseen ? `<span class="notif-badge">${unseen}</span>` : pend ? '<span class="notif-badge pend"></span>' : ""}`;
    btn.setAttribute(
      "aria-label",
      unseen ? `${unseen} request updates` : pend ? `${pend} requests pending` : "Request updates",
    );
    const panel = $("#notif-panel");
    if (panel && !panel.hidden) renderBellPanel();
  }
  const isFinished = (x) => x.status !== "pending";
  async function clearMine() {
    try {
      await api("requests/clear", "POST", { scope: "mine" });
      toast("Cleared. Pending requests stay.");
      await checkMyRequests(true);
    } catch (e) {
      toast(e.message, true);
    }
  }
  function renderBellPanel() {
    const panel = $("#notif-panel"),
      seen = getSeen(),
      d = (ts) => new Date(ts * 1000).toLocaleString();
    panel.innerHTML =
      `<div class="notif-head"><b>Your recording requests</b>${myReq.some(isFinished) ? '<button type="button" class="linkbtn" data-clear-mine>Clear all</button>' : ""}</div>` +
      (myReq.length
        ? myReq
            .slice(0, 15)
            .map((x) => {
              const st =
                  x.status === "approved" && x.used_ts
                    ? "done"
                    : x.status === "denied"
                      ? "declined"
                      : x.status,
                icon = x.status === "approved" ? "tick" : x.status === "denied" ? "cross" : "clock",
                isNew = x.status !== "pending" && (x.decided_ts || 0) > seen;
              const target =
                x.location_id && x.camera_id ? `/location/${x.location_id}/camera/${x.camera_id}` : "";
              return `<${target ? `button type="button" data-go="${target}"` : "div"} class="notif-item ${st}${isNew ? " new" : ""}${target ? " link" : ""}"><span class="notif-ic">${ic(icon)}</span><div><b>${x.kind === "view" ? "Playback" : "Download"} - ${esc(x.camera_name)}</b><small>${st === "done" ? `Done - ${x.kind === "view" ? "viewed" : "downloaded"}. Send a new request to see it again` : st === "pending" ? "Pending - waiting for review" : st === "approved" ? `Approved${x.decided_by ? ` by ${esc(x.decided_by)}` : ""}` : `Declined${x.decided_by ? ` by ${esc(x.decided_by)}` : ""}`}</small>${x.status === "denied" && x.decision_reason ? `<small class="decline-note">Reason: ${esc(x.decision_reason)}</small>` : ""}<small>${d(x.status === "pending" ? x.requested_ts : x.decided_ts || x.requested_ts)}</small>${target ? '<small class="notif-open">Open camera</small>' : ""}</div></${target ? "button" : "div"}>`;
            })
            .join("")
        : '<p class="notif-empty">No requests yet.</p>');
  }
  /* pending-request counter on the Requests tab for admin / manager / IT Support (own requests are not counted: you cannot approve them) */
  function renderReviewBadge() {
    const b = $('#nav [data-go="/requests"]');
    if (!b) return;
    let t = b.querySelector(".nav-badge");
    if (!reviewPending) {
      if (t) t.remove();
      b.removeAttribute("aria-label");
      return;
    }
    if (!t) {
      t = document.createElement("span");
      t.className = "nav-badge";
      b.appendChild(t);
    }
    t.textContent = reviewPending > 99 ? "99+" : reviewPending;
    b.setAttribute("aria-label", `Requests, ${reviewPending} waiting for review`);
  }
  async function checkReviewPending(first) {
    if (!me || !["admin", "manager", "it_support"].includes(me.role)) return;
    try {
      const [pr, sr] = await Promise.all([
        api("password-requests").catch(() => []),
        api("signup-requests").catch(() => []),
      ]);
      const n =
        (await api("recording-requests")).filter((x) => x.status === "pending" && x.requester !== me.username)
          .length +
        pr.filter((x) => x.status === "pending").length +
        sr.filter((x) => x.status === "pending").length;
      if (!first && n > reviewPending)
        toast(
          `${n - reviewPending} new recording request${n - reviewPending > 1 ? "s" : ""} waiting for review.`,
        );
      reviewPending = n;
      renderReviewBadge();
    } catch {}
  }
  function initReviewBadge() {
    if (!me || !["admin", "manager", "it_support"].includes(me.role)) return;
    renderReviewBadge();
    if (reviewTimer) return;
    checkReviewPending(true);
    reviewTimer = setInterval(() => checkReviewPending(false), 20000);
  }
  /* unseen-feedback counter on the Feedback tab for admin */
  function renderFeedbackBadge() {
    const b = $('#nav [data-go="/feedback"]');
    if (!b) return;
    let t = b.querySelector(".nav-badge");
    if (!feedbackUnseen) {
      if (t) t.remove();
      b.removeAttribute("aria-label");
      return;
    }
    if (!t) {
      t = document.createElement("span");
      t.className = "nav-badge";
      b.appendChild(t);
    }
    t.textContent = feedbackUnseen > 99 ? "99+" : feedbackUnseen;
    b.setAttribute("aria-label", `Feedback, ${feedbackUnseen} new`);
  }
  async function checkFeedbackUnseen(first) {
    if (!me || me.role !== "admin") return;
    try {
      const { n } = await api("admin/feedback/unseen-count");
      if (!first && n > feedbackUnseen) toast(`${n - feedbackUnseen} new feedback message${n - feedbackUnseen > 1 ? "s" : ""}.`);
      feedbackUnseen = n;
      renderFeedbackBadge();
    } catch {}
  }
  function initFeedbackBadge() {
    if (!me || me.role !== "admin") return;
    renderFeedbackBadge();
    if (feedbackTimer) return;
    checkFeedbackUnseen(true);
    feedbackTimer = setInterval(() => checkFeedbackUnseen(false), 20000);
  }
  async function checkMyRequests(first) {
    if (!me || me.role === "admin" || !$("#notif-btn")) return;
    try {
      const next = (await api("recording-requests")).filter((x) => x.requester === me.username && !x.hidden_mine);
      if (!first && myReq.length) {
        for (const x of next) {
          const old = myReq.find((o) => o.id === x.id);
          if (old && old.status === "pending" && x.status !== "pending")
            toast(
              `Your ${x.kind === "view" ? "playback" : "download"} request for ${x.camera_name} was ${x.status === "approved" ? "approved" : "declined"}.`,
              x.status !== "approved",
            );
        }
      }
      myReq = next;
      renderBell();
    } catch {}
  }
  function initBell() {
    const btn = $("#notif-btn");
    if (!btn || btn.dataset.ready) return;
    btn.dataset.ready = "1";
    $("#notif-panel").addEventListener("click", (e) => {
      if (e.target.closest("[data-clear-mine]")) return clearMine();
      if (e.target.closest("[data-go]")) {
        $("#notif-panel").hidden = true;
        btn.setAttribute("aria-expanded", "false");
      }
    });
    btn.onclick = (e) => {
      e.stopPropagation();
      const panel = $("#notif-panel"),
        open = panel.hidden;
      panel.hidden = !open;
      btn.setAttribute("aria-expanded", String(open));
      if (open) {
        renderBellPanel();
        const latest = Math.max(0, ...myReq.map((x) => x.decided_ts || 0));
        setTimeout(() => {
          if (latest) setSeen(latest);
          renderBell();
          const pn = $("#notif-panel");
          if (pn && !pn.hidden) pn.querySelectorAll(".new").forEach((n) => n.classList.add("seen-now"));
        }, 1200);
      }
    };
    document.addEventListener("pointerdown", (e) => {
      if (!e.target.closest(".notif-wrap")) {
        $("#notif-panel")?.setAttribute("hidden", "");
        $("#notif-btn")?.setAttribute("aria-expanded", "false");
      }
    });
    checkMyRequests(true);
    clearInterval(myReqTimer);
    myReqTimer = setInterval(() => checkMyRequests(false), 30000);
  }
  function openPlayback(id, after) {
    const o = document.createElement("div");
    o.className = "ovl playback-ovl";
    o.innerHTML = `<div class="playback-win" role="dialog" aria-modal="true" aria-label="Recorded playback"><div class="playback-bar"><div><b>Recorded playback</b><small>One-time view. Closing this window ends it - send a new request to watch again.</small></div>
<div class="playback-btns"><button class="btn sm" type="button" data-fs aria-label="Full screen">${ic("expand")}Full screen</button><button class="btn sm" type="button" data-close aria-label="Close playback">${ic("cross")}Close</button></div></div><div class="playback-stage"><p class="playback-msg">Loading footage from the NVR... this can take up to 30 seconds.</p>
<img alt="Recorded footage"></div></div>`;
    const img = $("img", o),
      msg = $(".playback-msg", o);
    let closed = false;
    const close = () => {
      if (closed) return;
      closed = true;
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      img.removeAttribute("src");
      o.remove();
      if (after) after();
      checkMyRequests(true);
    };
    img.onload = () => {
      msg.hidden = true;
    };
    img.onerror = () => {
      msg.hidden = false;
      msg.classList.add("err");
      msg.textContent =
        "Could not load the footage for that time. If nothing played, this approval was not used - close and try again.";
    };
    $("[data-close]", o).onclick = close;
    $("[data-fs]", o).onclick = () => {
      const st = $(".playback-stage", o);
      if (document.fullscreenElement) document.exitFullscreen();
      else if (st.requestFullscreen)
        st.requestFullscreen().catch(() => toast("Full screen is not available in this browser.", true));
    };
    document.body.appendChild(o);
    img.src = `/api/recording-requests/${id}/play-stream?t=${Date.now()}`;
  }
  async function startDownload(id, after) {
    if ($("#dl-banner")) {
      toast("A clip is already being prepared.", true);
      return;
    }
    const b = document.createElement("div");
    b.id = "dl-banner";
    b.className = "dl-banner";
    b.innerHTML = "<b>Preparing your clip...</b><small>Starting</small>";
    document.body.appendChild(b);
    const set = (t, m) => {
        $("b", b).textContent = t;
        $("small", b).textContent = m || "";
      },
      end = (ms) =>
        setTimeout(() => {
          b.remove();
          if (after) after();
          checkMyRequests(true);
        }, ms);
    const trigger = (url) => {
      const a = document.createElement("a");
      a.href = url;
      a.download = "";
      document.body.appendChild(a);
      a.click();
      a.remove();
    };
    try {
      await api(`recording-requests/${id}/export`, "POST", {});
      for (;;) {
        await new Promise((r) => setTimeout(r, 2000));
        const st = await api(`recording-requests/${id}/export`);
        if (st.state === "error") {
          set("Could not prepare the clip", st.error);
          b.classList.add("err");
          end(9000);
          return;
        }
        if (st.state === "ready") {
          set("Downloading...", st.filename);
          trigger(`/api/recording-requests/${id}/file`);
          setTimeout(() => {
            trigger(`/api/recording-requests/${id}/info.txt`);
            set("Download started", "Marked as done. Send a new request to download again.");
          }, 2000);
          end(6000);
          return;
        }
        set(
          "Preparing your clip...",
          `${(st.bytes / 1048576).toFixed(1)} MB ready - ${st.seconds}s (long clips take about as long as the clip itself)`,
        );
      }
    } catch (e) {
      set("Download failed", e.message);
      b.classList.add("err");
      end(9000);
    }
  }
  async function confirmDelete(title, text) {
    const v = await ask({
      title,
      text: `${text} Signed in as “${me.username}”. Confirm with this account’s username and password.`,
      fields: [
        { label: "Confirm signed-in username", value: me.username },
        { label: "Your password", type: "password", autocomplete: "current-password" },
      ],
      ok: "Confirm deletion",
      danger: 1,
    });
    return v ? { username: v[0].trim(), password: v[1] } : null;
  }
  function profileDialog() {
    const overlay = document.createElement("div");
    overlay.className = "ovl";
    overlay.innerHTML = `<section class="dlg profile-dialog" role="dialog" aria-modal="true" aria-labelledby="profile-title">
    <div class="profile-dialog-head"><div><h2 id="profile-title">Your profile</h2>
</div><button class="profile-close" type="button" aria-label="Close">×</button></div>
    <div class="profile-card"><span class="profile-avatar large">${ic("user")}</span><div><b>${esc(me.username)}</b><small>${roleTitle(me.role)}</small></div></div>
    <div class="profile-details"><span>Username</span><b>${esc(me.username)}</b><span>Access level</span><b>${roleTitle(me.role)}</b></div>
    <div class="profile-password-row"><div><b>Password</b><small>Update your password using your current password.</small></div>
<button class="btn sm" type="button" data-change-password>Change password</button></div>
    <div class="acts"><button class="btn" type="button" data-close>Done</button></div>
</section>`;
    const close = () => overlay.remove();
    overlay.querySelectorAll("[data-close],.profile-close").forEach((b) => (b.onclick = close));
    overlay.addEventListener("mousedown", (e) => {
      if (e.target === overlay) close();
    });
    overlay.querySelector("[data-change-password]").onclick = () => {
      close();
      editProfile();
    };
    document.body.appendChild(overlay);
    overlay.querySelector(".profile-close").focus();
  }
  async function editProfile() {
    const v = await ask({
      title: "Change password",
      text: "Enter your current password to verify your identity, then choose a new password (at least 8 characters).",
      fields: [
        { label: "Current password", type: "password", autocomplete: "current-password" },
        { label: "New password", type: "password" },
        { label: "Confirm new password", type: "password" },
      ],
      ok: "Update password",
    });
    if (!v) return;
    if (v[1].length < 8) {
      toast("New password must be at least 8 characters.", true);
      return;
    }
    if (v[1] !== v[2]) {
      toast("The new passwords do not match.", true);
      return;
    }
    try {
      await api("me/password", "POST", { old: v[0], new: v[1] });
      toast("Password updated.");
    } catch (e) {
      toast(e.message, true);
    }
  }
  async function manageUserAccess() {
    try {
      const users = await api("access/users");
      if (!users.length) {
        toast("There are no other accounts you can manage.");
        return;
      }
      const options = users.map((u) => [
        u.id,
        `${u.username} · ${roleTitle(u.role)}${u.disabled ? " · blocked" : ""}`,
      ]);
      const selected = await ask({
        title: "Manage user access",
        text: "Choose an account. Managers can manage User accounts; admins can manage all other accounts.",
        fields: [{ label: "Account", type: "select", value: users[0].id, options }],
        ok: "Continue",
      });
      if (!selected) return;
      const target = users.find((u) => u.id === +selected[0]);
      if (!target) return;
      const action = target.disabled ? "Restore sign-in" : "Remove sign-in access";
      if (
        !(await ask({
          title: `${action} for ${target.username}?`,
          text: target.disabled
            ? "This account will be able to sign in again."
            : "This blocks the account from signing in. Its data and audit history will remain.",
          ok: action,
          danger: !target.disabled,
        }))
      )
        return;
      await api(`access/users/${target.id}`, "PATCH", { disabled: !target.disabled });
      toast(`${target.username}: ${target.disabled ? "sign-in restored" : "access removed"}.`);
    } catch (e) {
      toast(e.message, true);
    }
  }
  async function signOut() {
    try {
      await api("logout", "POST");
    } catch {}
    clearInterval(reviewTimer);
    reviewTimer = null;
    reviewPending = 0;
    clearInterval(myReqTimer);
    me = null;
    go("/", true);
  }
  const skeleton = (n = 6, label = "Loading dashboard") =>
    `<section class="loading-view" role="status" aria-live="polite" aria-busy="true"><div class="loading-banner"><span class="loader-orbit" aria-hidden="true"><i></i><i></i><i></i><b></b></span><span class="loading-copy"><strong>${esc(label)}</strong><small>Gathering the latest camera and system status</small></span><span class="loading-wave" aria-hidden="true"><i></i><i></i><i></i></span></div>
<div class="loading-grid" aria-hidden="true">${'<div class="skel"></div>'.repeat(n)}</div></section>`;
  const ago = (ts) => {
    const s = Math.max(0, Date.now() / 1000 - ts);
    if (s < 60) return "Just now";
    if (s < 3600) return Math.floor(s / 60) + " min ago";
    if (s < 86400) return Math.floor(s / 3600) + " hr ago";
    return new Date(ts * 1000).toLocaleDateString(undefined, {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  };
  const statusPill = (a, t) =>
    t === 0
      ? '<span class="pill">No cameras</span>'
      : a === t
        ? '<span class="pill">All online</span>'
        : a === 0
          ? '<span class="pill off">Offline</span>'
          : `<span class="pill warn">${t - a} offline</span>`;
  function errorView(msg, backTo = "/") {
    $("#main").innerHTML =
      `<div class="empty">${ic("alert")}<p>${esc(msg)}</p><button class="btn" data-go="${backTo}">${ic("back")}Go back</button></div>`;
  }

  /* ---------- camera pictures (real: snapshot/stream via backend; demo: generated) ---------- */
  const fr = (x) => x - Math.floor(x),
    rnd = (a, b) => fr(Math.sin(a * 12.9898 + b * 78.233) * 43758.5453);
  function scene(c, t, cam, place) {
    const x = c.getContext("2d"),
      w = c.width,
      h = c.height,
      id = cam.id,
      light = activeTheme() === "light";
    const grid = light ? "rgba(78,67,140,.22)" : "rgba(166,120,185,.24)",
      glow = light ? "rgba(244,166,42,.14)" : "rgba(244,166,42,.08)",
      subject = light ? "rgba(45,43,85,.62)" : "rgba(240,217,181,.72)",
      osd = light ? "rgba(45,43,85,.92)" : "rgba(240,217,181,.9)";
    const g = x.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, light ? "#F0D9B5" : "#2D2B55");
    g.addColorStop(1, light ? "#FBF4E9" : "#1A1A1F");
    x.fillStyle = g;
    x.fillRect(0, 0, w, h);
    const vx = w * (0.3 + 0.4 * rnd(id, 1)),
      vy = h * (0.34 + 0.12 * rnd(id, 2));
    x.strokeStyle = grid;
    x.lineWidth = Math.max(1, w / 480);
    for (let i = -2; i <= 10; i++) {
      x.beginPath();
      x.moveTo(vx, vy);
      x.lineTo((i / 8) * w, h);
      x.stroke();
    }
    for (let k = 1; k < 7; k++) {
      const y = vy + (h - vy) * Math.pow(k / 7, 1.8);
      x.beginPath();
      x.moveTo(0, y);
      x.lineTo(w, y);
      x.stroke();
    }
    x.fillStyle = glow;
    x.fillRect(vx - w * 0.12, vy - h * 0.2, w * 0.24, h * 0.2);
    const n = 2 + Math.floor(rnd(id, 3) * 3);
    for (let k = 0; k < n; k++) {
      const sp = 0.00025 + rnd(id, k + 4) * 0.0004,
        ph = rnd(id, k + 9) * 6.28,
        d = 0.45 + 0.55 * rnd(id, k + 14),
        sc = h * 0.26 * d;
      const px = w * (0.12 + 0.76 * (0.5 + 0.5 * Math.sin(t * sp + ph))),
        py = vy + (h - vy) * (0.35 + 0.55 * d);
      x.fillStyle = subject;
      x.beginPath();
      x.roundRect
        ? x.roundRect(px - sc * 0.18, py - sc * 0.7, sc * 0.36, sc * 0.7, sc * 0.1)
        : x.rect(px - sc * 0.18, py - sc * 0.7, sc * 0.36, sc * 0.7);
      x.fill();
      x.beginPath();
      x.arc(px, py - sc * 0.82, sc * 0.1, 0, 6.3);
      x.fill();
    }
    x.fillStyle = grid;
    for (let i = 0; i < 70; i++) x.fillRect(Math.random() * w, Math.random() * h, 1.5, 1.5);
    x.fillStyle = "rgba(0,0,0,.14)";
    for (let y = 0; y < h; y += 3) x.fillRect(0, y, w, 1);
    const v = x.createRadialGradient(w / 2, h / 2, h * 0.35, w / 2, h / 2, h * 0.95);
    v.addColorStop(0, "rgba(0,0,0,0)");
    v.addColorStop(1, "rgba(0,0,0,.55)");
    x.fillStyle = v;
    x.fillRect(0, 0, w, h);
    const fs = Math.round(w / 44);
    x.font = `${fs}px 'Space Grotesk', 'Segoe UI', system-ui, sans-serif`;
    x.fillStyle = osd;
    x.textBaseline = "top";
    x.fillText(`CAM ${String(id).padStart(2, "0")}  ${cam.name.toUpperCase()}`, fs, fs * 0.8);
    x.textAlign = "right";
    x.fillText(new Date().toLocaleString("en-GB"), w - fs, h - fs * 1.9);
    x.textAlign = "left";
    if (place) x.fillText(place.toUpperCase(), fs, h - fs * 1.9);
  }
  function offlineBox() {
    return `<div class="off">${ic("camoff")}<span>Camera offline</span><small>If this stays offline, tell IT.</small></div>`;
  }
  function mountMedia(root, live, place, hd) {
    if (live === "grid") {
      const nodes = $$(".media[data-id]", root),
        visible = new Set(),
        active = new Map(),
        failed = new Set(),
        limit = Infinity,
        /* Cameras behind the same physical NVR often share a hard cap on concurrent live
           connections (common on budget NVRs) - without this, a big cross-NVR grid (like the
           office/TV view) can make some channels fail simply from too many at once, even though
           a single-NVR page never hit that limit. Cameras with no data-nvr (the normal
           per-location grid) are unaffected and stay unlimited, same as before. */
        PER_NVR_LIMIT = 4,
        groupOf = (m) => m.dataset.nvr || "",
        groupCount = (key) => {
          let n = 0;
          for (const m of active.keys()) if (groupOf(m) === key) n++;
          return n;
        };
      nodes.forEach((m) => (m.innerHTML = '<span class="preview-wait">Preparing live preview…</span>'));
      const stop = (m) => {
        const cleanup = active.get(m);
        if (cleanup) {
          cleanup();
          active.delete(m);
        }
        m.innerHTML = `<span class="preview-wait">Live preview paused off screen</span>`;
      };
      const start = (m) => {
        if (active.has(m) || failed.has(m) || !visible.has(m) || active.size >= limit) return;
        const nvrKey = groupOf(m);
        if (nvrKey && groupCount(nvrKey) >= PER_NVR_LIMIT) return;
        const cam = { id: +m.dataset.id, name: m.dataset.name, active: m.dataset.active === "1" };
        if (!cam.active) {
          m.innerHTML = offlineBox();
          return;
        }
        let cleanup = () => {};
        if (DEMO) {
          const c = document.createElement("canvas");
          c.width = 480;
          c.height = 270;
          m.replaceChildren(c);
          scene(c, performance.now(), cam, place);
          let last = 0,
            raf;
          const loop = (ts) => {
            if (ts - last > 120) {
              scene(c, ts, cam, place);
              last = ts;
            }
            raf = requestAnimationFrame(loop);
          };
          raf = requestAnimationFrame(loop);
          cleanup = () => cancelAnimationFrame(raf);
        } else {
          const img = new Image();
          img.alt = `Live preview of ${cam.name}`;
          let ws = null,
            prev = "",
            got = false,
            dead = false;
          const fail = () => {
            if (dead) return;
            dead = true;
            failed.add(m);
            active.delete(m);
            m.innerHTML = `<div class="off">${ic("camoff")}<span>Preview unavailable</span><button class="btn sm" type="button">${ic("refresh")}Retry</button></div>`;
            m.querySelector("button").onclick = (e) => {
              e.stopPropagation();
              failed.delete(m);
              pump();
            };
            pump();
          };
          const viaHttp = () => {
            img.onerror = fail;
            img.src = `/api/stream/${cam.id}?preview=1${hd ? "&hd=1" : ""}`;
            m.replaceChildren(img);
          };
          /* WebSocket first (no 6-streams-per-host browser limit); plain HTTP stream is the fallback */
          try {
            ws = new WebSocket(
              `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/api/ws/preview/${cam.id}${hd ? "?hd=1" : ""}`,
            );
            ws.binaryType = "blob";
            ws.onmessage = (e) => {
              const u = URL.createObjectURL(e.data),
                old = prev;
              prev = u;
              img.src = u;
              if (old) URL.revokeObjectURL(old);
              if (!got) {
                got = true;
                m.replaceChildren(img);
              }
            };
            ws.onclose = () => {
              if (dead) return;
              if (got) fail();
              else {
                ws = null;
                viaHttp();
              }
            };
            ws.onerror = () => {};
          } catch {
            ws = null;
            viaHttp();
          }
          cleanup = () => {
            dead = true;
            if (ws) {
              ws.onclose = null;
              try {
                ws.close();
              } catch {}
            }
            if (prev) URL.revokeObjectURL(prev);
            img.removeAttribute("src");
          };
        }
        active.set(m, cleanup);
      };
      const pump = () => {
        for (const m of [...active.keys()]) if (!visible.has(m)) stop(m);
        for (const m of visible) {
          if (active.size >= limit) break;
          start(m);
        }
      };
      /* If any camera carries a per-NVR group, periodically re-pump so cameras that were queued
         behind that NVR's concurrent-stream cap eventually get a turn, even if none of the
         currently-active ones in that group ever fail or go off screen. */
      const hasNvrGroups = nodes.some((m) => m.dataset.nvr);
      const requeueTimer = hasNvrGroups ? setInterval(pump, 8000) : null;
      if ("IntersectionObserver" in window) {
        const io = new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              if (entry.isIntersecting) visible.add(entry.target);
              else visible.delete(entry.target);
            }
            pump();
          },
          { rootMargin: "100px 0px 100px 0px" },
        );
        nodes.forEach((m) => io.observe(m));
        cleanups.push(() => {
          io.disconnect();
          if (requeueTimer) clearInterval(requeueTimer);
          for (const m of [...active.keys()]) stop(m);
        });
      } else {
        nodes.slice(0, limit).forEach((m) => visible.add(m));
        pump();
        cleanups.push(() => {
          if (requeueTimer) clearInterval(requeueTimer);
          for (const m of [...active.keys()]) stop(m);
        });
      }
      return;
    }
    $$(".media[data-id]", root).forEach((m) => {
      const cam = { id: +m.dataset.id, name: m.dataset.name, active: m.dataset.active === "1" };
      if (!cam.active) {
        m.innerHTML = offlineBox();
        return;
      }
      if (DEMO) {
        const c = document.createElement("canvas");
        c.width = live ? 1280 : 480;
        c.height = live ? 720 : 270;
        m.appendChild(c);
        scene(c, performance.now(), cam, place);
        if (live) {
          let last = 0,
            raf;
          const loop = (ts) => {
            if (ts - last > 45) {
              scene(c, ts, cam, place);
              last = ts;
            }
            raf = requestAnimationFrame(loop);
          };
          raf = requestAnimationFrame(loop);
          cleanups.push(() => cancelAnimationFrame(raf));
        } else {
          const iv = setInterval(() => scene(c, performance.now(), cam, place), 1500);
          cleanups.push(() => clearInterval(iv));
        }
      } else {
        const img = new Image();
        img.alt = live ? `Live view of ${cam.name}` : `Preview of ${cam.name}`;
        const set = () => {
          img.src = live
            ? `/api/stream/${cam.id}${hd ? "?hd=1" : ""}`
            : `/api/snapshot/${cam.id}?t=${Date.now()}`;
        };
        img.onerror = () => {
          m.innerHTML = `<div class="off">${ic("camoff")}<span>Cannot load this camera</span><button class="btn sm" type="button">${ic("refresh")}Try again</button></div>`;
          m.querySelector("button").onclick = (e) => {
            e.stopPropagation();
            m.innerHTML = "";
            m.appendChild(img);
            set();
          };
        };
        m.appendChild(img);
        set();
        if (!live) {
          const iv = setInterval(() => {
            if (img.isConnected && img.complete) set();
          }, 10000);
          cleanups.push(() => clearInterval(iv));
        } else
          cleanups.push(() => {
            img.src = "";
          });
      }
    });
  }
  const mediaTag = (c) =>
    `<div class="media" data-id="${c.id}" data-name="${esc(c.name)}" data-active="${c.active ? 1 : 0}"${c.nvr_id != null ? ` data-nvr="${c.nvr_id}"` : ""}></div>`;

  /* ---------- shell ---------- */
  function shell() {
    if (me.role === "office") {
      if (!$("#main.kiosk-main")) {
        A.innerHTML = `<main id="main" class="kiosk-main" tabindex="-1"></main><button class="kiosk-exit" id="kiosk-exit" type="button" aria-label="Sign out">${ic("out")}</button>`;
        $("#kiosk-exit").onclick = signOut;
      }
      return;
    }
    if (!$("#main")) {
      A.innerHTML = `<header class="top"><div class="wrap bar"><button class="brand" data-go="/">${ic("logo")}<span>Camera Dashboard</span></button><nav id="nav" aria-label="Main"></nav>
    <div class="who">${me.role === "admin" ? "" : `<div class="notif-wrap"><button class="notif-btn" id="notif-btn" type="button" aria-label="Request updates" aria-expanded="false">${ic("bell")}</button><div class="notif-panel" id="notif-panel" hidden></div></div>`}<div class="profile-actions"><button class="profile-avatar profile-trigger" id="profile-toggle" type="button" aria-label="Open profile options" aria-expanded="false">${ic("user")}</button><span class="profile-identity"><b id="who"></b><small id="who-role"></small></span><div class="profile-menu" id="profile-menu" hidden><button type="button" id="edit-profile">${ic("key")}Edit profile</button>${["admin", "manager"].includes(me.role) ? `<button type="button" id="manage-access">${ic("user")}Manage user access</button>` : ""}<button type="button" id="send-feedback">${ic("bell")}Send feedback</button><button type="button" id="out">${ic("out")}Sign out</button></div></div><button class="theme-toggle dashboard-theme-toggle" id="theme-toggle" type="button" aria-label="Switch theme"></button></div>
</div></header>
    <main id="main" class="wrap" tabindex="-1"></main><footer class="wrap foot"><span>For camera or account support, contact your system administrator.</span>${creditBadge()}</footer>`;
      document.addEventListener("pointerdown", (e) => {
        if (!e.target.closest(".profile-actions")) {
          $("#profile-menu")?.setAttribute("hidden", "");
          $("#profile-toggle")?.setAttribute("aria-expanded", "false");
        }
      });
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && !$("#profile-menu")?.hidden) {
          $("#profile-menu").hidden = true;
          $("#profile-toggle")?.setAttribute("aria-expanded", "false");
          $("#profile-toggle")?.focus({ preventScroll: true });
        }
      });
    }
    $("#who").textContent = me.username;
    $("#who-role").textContent = roleTitle(me.role);
    refreshThemeButtons();
    $("#theme-toggle").onclick = toggleTheme;
    initBell();
    $("#profile-toggle").onclick = (e) => {
      e.stopPropagation();
      const menu = $("#profile-menu"),
        open = menu.hidden;
      menu.hidden = !open;
      e.currentTarget.setAttribute("aria-expanded", String(open));
    };
    $("#edit-profile").onclick = () => {
      $("#profile-menu").hidden = true;
      $("#profile-toggle").setAttribute("aria-expanded", "false");
      profileDialog();
    };
    $("#out").onclick = () => {
      $("#profile-menu").hidden = true;
      signOut();
    };
    if ($("#manage-access"))
      $("#manage-access").onclick = () => {
        $("#profile-menu").hidden = true;
        $("#profile-toggle").setAttribute("aria-expanded", "false");
        manageUserAccess();
      };
    $("#send-feedback").onclick = async () => {
      $("#profile-menu").hidden = true;
      $("#profile-toggle").setAttribute("aria-expanded", "false");
      const msg = await askReason({
        title: "Send feedback",
        text: "Goes to the admin only - bug, idea, anything you'd like to flag.",
        label: "Your feedback",
        ok: "Send",
      });
      if (!msg) return;
      try {
        await api("feedback", "POST", { message: msg });
        toast("Thanks, feedback sent.");
      } catch (e) {
        toast(e.message, true);
      }
    };
    const p = cur(),
      nav =
        me.role === "office"
          ? [["/", "My View", (p) => p === "/"]]
          : [["/", "Cameras", (p) => p === "/" || p.startsWith("/location")]];
    if (me.role === "admin") nav.push(["/admin", "Manage", (p) => p === "/admin"]);
    if (["admin", "manager", "it_support"].includes(me.role))
      nav.push(["/requests", "Requests", (p) => p === "/requests"]);
    if (["admin", "manager"].includes(me.role))
      nav.push(["/logs", "Logs", (p) => p === "/logs" || p === "/activity"]);
    if (["admin", "manager", "it_support"].includes(me.role))
      nav.push(["/retention", "Retention", (p) => p === "/retention"]);
    if (me.role === "admin") nav.push(["/feedback", "Feedback", (p) => p === "/feedback"]);
    $("#nav").innerHTML =
      nav.length > 1
        ? nav
            .map(([h, l, t]) => `<button data-go="${h}" ${t(p) ? 'aria-current="page"' : ""}>${l}</button>`)
            .join("")
        : "";
    initReviewBadge();
    initFeedbackBadge();
  }

  /* ---------- login ---------- */
  /* ---------- forgot password (login page) ---------- */
  const PWK = "nvr_pwreq";
  let pwTimer = null,
    pwAsking = false;
  const pwStore = {
    get() {
      try {
        return JSON.parse(localStorage.getItem(PWK) || "null");
      } catch {
        return null;
      }
    },
    set(v) {
      try {
        v ? localStorage.setItem(PWK, JSON.stringify(v)) : localStorage.removeItem(PWK);
      } catch {}
    },
  };
  async function pwApi(path, method = "GET", body) {
    let r;
    try {
      r = await fetch("/api/password-reset/" + path, {
        method,
        headers: body ? { "Content-Type": "application/json" } : {},
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch {
      throw new Error("Cannot reach the server. Check your network and try again.");
    }
    const d = await r.json().catch(() => ({}));
    if (!r.ok)
      throw new Error(
        typeof d.detail === "string"
          ? d.detail
          : "Please check the details (new password needs 8+ characters, reason needs 5+).",
      );
    return d;
  }
  const pwState = (st) => st.status || "pending";
  /* Who may see a password request? Only the person who sent it in this page session, or someone who types
     the same username in the login box. Anyone else using this browser sees nothing. */
  const OWNK = "nvr_pwreq_own";
  const pwOwn = (st) => {
    try {
      return !!st && sessionStorage.getItem(OWNK) === st.token;
    } catch {
      return false;
    }
  };
  const pwSetOwn = (v) => {
    try {
      v ? sessionStorage.setItem(OWNK, v) : sessionStorage.removeItem(OWNK);
    } catch {}
  };
  function pwShown() {
    const st = pwStore.get();
    if (!st) return false;
    const typed = ($("#lu")?.value || "").trim().toLowerCase();
    return pwOwn(st) || typed === String(st.username).toLowerCase();
  }
  function pwBanner() {
    const b = $("#pwreq-banner");
    if (!b) return;
    const st = pwStore.get();
    b.hidden = !st || !pwShown() || pwState(st) !== "pending";
    if (!b.hidden)
      b.innerHTML = `<b>Password request sent</b> for <b>${esc(st.username)}</b>. Waiting for an admin, manager or IT Support to approve. Keep this page open.`;
  }
  /* bell on the login page: shows the state of the user's password request */
  function pwBell() {
    const wrap = $("#login-bell-wrap");
    if (!wrap) return;
    const st = pwStore.get(),
      panel = $("#login-notif"),
      btn = $("#login-bell");
    wrap.hidden = !st || !pwShown();
    if (wrap.hidden) {
      panel.hidden = true;
      return;
    }
    const s = pwState(st),
      by = st.by ? ` by ${esc(st.by)}` : "";
    const text = {
      pending: `<b>Waiting for approval</b><small>Your request for “${esc(st.username)}” is with an admin, manager or IT Support.</small>`,
      approved: `<b>Request approved${by}</b><small>Click the bell to set your new password.</small>`,
      declined: `<b>Request declined${by}</b><small>${st.reason ? "Reason: " + esc(st.reason) : "You can send a new request."}</small><button type="button" class="linkbtn" data-pw-dismiss>Dismiss</button>`,
    }[s];
    btn.innerHTML = `${ic("bell")}<span class="notif-badge${s === "pending" ? " pend" : ""}">${s === "pending" ? "" : "1"}</span>`;
    btn.setAttribute(
      "aria-label",
      s === "approved" ? "Password request approved. Set new password" : "Password request status",
    );
    panel.innerHTML = `<div class="notif-head"><b>Password request</b></div><div class="notif-item"><div>${text}</div></div>`;
    const d = $("[data-pw-dismiss]", panel);
    if (d)
      d.onclick = () => {
        pwStore.set(null);
        pwRefresh();
      };
  }
  function pwRefresh() {
    pwBanner();
    pwBell();
  }
  function pwBellClick() {
    const st = pwStore.get();
    if (!st) return;
    if (pwState(st) === "approved") return pwSetNew(st);
    const p = $("#login-notif");
    p.hidden = !p.hidden;
  }
  function stopPwPoll() {
    if (pwTimer) {
      clearInterval(pwTimer);
      pwTimer = null;
    }
  }
  /* small reusable pieces for the forgot-password dialogs */
  function modal(inner, label, cls = "") {
    const o = document.createElement("div");
    o.className = "ovl";
    o.innerHTML = `<div class="dlg ${cls}" role="dialog" aria-modal="true" aria-label="${esc(label)}">${inner}</div>`;
    const close = () => o.remove();
    o.addEventListener("mousedown", (e) => {
      if (e.target === o) close();
    });
    $$("[data-x]", o).forEach((b) => (b.onclick = close));
    document.body.appendChild(o);
    return { o, close };
  }
  const pwField = (id, label, type = "text") =>
    `<div class="field full"><label for="${id}">${label}</label><input id="${id}" type="${type}" autocomplete="off" required></div>`;
  const formErr = (form, msg) => {
    const e = $(".fp-err", form);
    if (e) e.textContent = msg || "";
  };
  const formActs = (ok) =>
    `<div class="fp-err" role="alert"></div><div class="acts"><button type="button" class="btn" data-x>Cancel</button><button class="btn primary">${ok}</button></div>`;
  function newPwPair(form, a, b) {
    if ($(a, form).value !== $(b, form).value) {
      formErr(form, "The two passwords do not match.");
      return null;
    }
    return $(a, form).value;
  }
  async function pwSetNew(st) {
    if (pwAsking) return;
    pwAsking = true;
    await new Promise((done) => {
      const { o, close } = modal(
        `<h2>Request approved</h2><form autocomplete="off" class="fp-form"><p class="mu">Your password request was approved. Set a new password for “${esc(st.username)}” (at least 8 characters).</p>
      ${pwField("sn1", "New password", "password")}${pwField("sn2", "Confirm new password", "password")}${formActs("Save password")}</form>`,
        "Request approved",
        "fpdlg",
      );
      const f = $("form", o);
      $("#sn1", o).focus();
      f.onsubmit = async (e) => {
        e.preventDefault();
        formErr(f, "");
        const pw = newPwPair(f, "#sn1", "#sn2");
        if (!pw) return;
        try {
          await pwApi("complete", "POST", { token: st.token, new: pw });
          pwStore.set(null);
          pwRefresh();
          close();
          toast("Password changed. You can sign in now.");
          const u = $("#lu");
          if (u) {
            u.value = st.username;
            u.dispatchEvent(new Event("input"));
            $("#lp")?.focus();
          }
          done();
        } catch (er) {
          formErr(f, er.message);
          if (/not approved|expired/.test(er.message)) {
            pwStore.set(null);
            pwRefresh();
          }
        }
      };
      new MutationObserver((_, ob) => {
        if (!o.isConnected) {
          ob.disconnect();
          done();
        }
      }).observe(document.body, { childList: true });
    });
    pwAsking = false;
  }
  let pwAutoShown = false;
  const pwSave = (st, patch) => pwStore.set({ ...st, ...patch });
  async function pwPollOnce() {
    const st = pwStore.get();
    if (!st || !$("#lf")) return stopPwPoll();
    try {
      const r = await pwApi("status?token=" + encodeURIComponent(st.token));
      if (r.status === "approved") {
        stopPwPoll();
        pwSave(st, { status: "approved", by: r.decided_by });
        pwRefresh();
        pwAutoOpen();
      } else if (r.status === "declined") {
        stopPwPoll();
        pwSave(st, { status: "declined", by: r.decided_by, reason: r.decision_reason });
        pwRefresh();
        if (pwShown()) {
          $("#login-notif").hidden = false;
          toast("Your password request was declined.", true);
        }
      } else if (["unknown", "expired", "done", "replaced"].includes(r.status)) {
        stopPwPoll();
        pwStore.set(null);
        pwRefresh();
      }
    } catch {}
  }
  /* open the "set new password" box once per page visit; the bell opens it again later */
  function pwAutoOpen() {
    const st = pwStore.get();
    if (pwAutoShown || !pwOwn(st) || pwState(st) !== "approved") return;
    pwAutoShown = true;
    pwSetNew(st);
  }
  function startPwPoll() {
    stopPwPoll();
    pwRefresh();
    const st = pwStore.get();
    if (!st) return;
    if (pwState(st) === "approved") return pwAutoOpen();
    if (pwState(st) !== "pending") return;
    pwPollOnce();
    pwTimer = setInterval(pwPollOnce, 5000);
  }
  function forgotDialog() {
    const { o, close } = modal(
      `<h2>Forgot password</h2>
    <div class="fp-tabs"><button type="button" data-fp="u" aria-selected="true">I am a user</button><button type="button" data-fp="p" aria-selected="false">Admin / Manager / IT Support</button></div>
    <form id="fp-u" class="fp-form" autocomplete="off">
      <p class="mu">Send a request with a reason. An admin, manager or IT Support will approve it. After approval a box opens here to set your new password.</p>
      ${pwField("fpu-n", "Your username")}
      <div class="field full"><label for="fpu-r">Why do you need a password change?</label><textarea id="fpu-r" rows="3" maxlength="300" required></textarea></div>
      ${formActs("Send request")}</form>
    <form id="fp-p" class="fp-form" autocomplete="off" hidden>
      <p class="mu">Enter the recovery code saved on the server (file <b>data\\recovery_code.txt</b>). Your password changes at once and it is written in the logs.</p>
      ${pwField("fpp-n", "Username")}${pwField("fpp-c", "Recovery code")}${pwField("fpp-1", "New password", "password")}${pwField("fpp-2", "Confirm new password", "password")}
      ${formActs("Reset password")}</form>`,
      "Forgot password",
      "fpdlg",
    );
    $$("[data-fp]", o).forEach(
      (b) =>
        (b.onclick = () => {
          $$("[data-fp]", o).forEach((x) => x.setAttribute("aria-selected", String(x === b)));
          $("#fp-u", o).hidden = b.dataset.fp !== "u";
          $("#fp-p", o).hidden = b.dataset.fp !== "p";
        }),
    );
    const fu = $("#fp-u", o),
      fp = $("#fp-p", o);
    fu.onsubmit = async (e) => {
      e.preventDefault();
      formErr(fu, "");
      const username = $("#fpu-n", o).value.trim(),
        reason = $("#fpu-r", o).value.trim();
      try {
        const r = await pwApi("request", "POST", { username, reason });
        pwStore.set({ token: r.token, username });
      pwSetOwn(r.token);
        close();
        toast("Request sent. You will get a box here when it is approved.");
        startPwPoll();
      } catch (er) {
        formErr(fu, er.message);
      }
    };
    fp.onsubmit = async (e) => {
      e.preventDefault();
      formErr(fp, "");
      const pw = newPwPair(fp, "#fpp-1", "#fpp-2");
      if (!pw) return;
      try {
        await pwApi("direct", "POST", {
          username: $("#fpp-n", o).value.trim(),
          code: $("#fpp-c", o).value.trim(),
          new: pw,
        });
        close();
        toast("Password changed. Sign in with the new password.");
      } catch (er) {
        formErr(fp, er.message);
      }
    };
    $("#fpu-n", o).focus();
  }

  /* ---------- signup (new user asks for a dashboard account) ---------- */
  const SUK = "nvr_signup";
  let suTimer = null;
  const suStore = {
    get() {
      try {
        return JSON.parse(localStorage.getItem(SUK) || "null");
      } catch {
        return null;
      }
    },
    set(v) {
      try {
        v ? localStorage.setItem(SUK, JSON.stringify(v)) : localStorage.removeItem(SUK);
      } catch {}
    },
  };
  /* same owner-only visibility trick as the password-reset bell: only the person who sent the
     signup request in this page session, or someone who types the same username, sees it. */
  const SUOWNK = "nvr_signup_own";
  const suOwn = (st) => {
    try {
      return !!st && sessionStorage.getItem(SUOWNK) === st.token;
    } catch {
      return false;
    }
  };
  const suSetOwn = (v) => {
    try {
      v ? sessionStorage.setItem(SUOWNK, v) : sessionStorage.removeItem(SUOWNK);
    } catch {}
  };
  function suShown() {
    const st = suStore.get();
    if (!st) return false;
    const typed = ($("#lu")?.value || "").trim().toLowerCase();
    return suOwn(st) || typed === String(st.username).toLowerCase();
  }
  function suBell() {
    const wrap = $("#login-bell-wrap-su");
    if (!wrap) return;
    const st = suStore.get(),
      panel = $("#login-notif-su"),
      btn = $("#login-bell-su");
    wrap.hidden = !st || !suShown();
    if (wrap.hidden) {
      panel.hidden = true;
      return;
    }
    const s = st.status || "pending",
      by = st.by ? ` by ${esc(st.by)}` : "";
    const text = {
      pending: `<b>Hang tight!</b><small>Your request for “${esc(st.username)}” is waiting with an admin, manager or IT Support.</small>`,
      approved: `<b>You're in!${by}</b><small>Your account is ready as <b>${esc(st.role)}</b>. Go ahead and sign in above.</small><button type="button" class="linkbtn" data-su-dismiss>Dismiss</button>`,
      declined: `<b>Not approved this time${by}</b><small>${st.reason ? "Reason: " + esc(st.reason) : "You're welcome to send a new request."}</small><button type="button" class="linkbtn" data-su-dismiss>Dismiss</button>`,
    }[s];
    btn.innerHTML = `${ic("bell")}<span class="notif-badge${s === "pending" ? " pend" : ""}">${s === "pending" ? "" : "1"}</span>`;
    btn.setAttribute("aria-label", "Sign-up request status");
    panel.innerHTML = `<div class="notif-head"><b>Sign-up request</b></div><div class="notif-item"><div>${text}</div></div>`;
    const d = $("[data-su-dismiss]", panel);
    if (d)
      d.onclick = () => {
        suStore.set(null);
        suRefresh();
      };
  }
  function suRefresh() {
    suBell();
  }
  function suBellClick() {
    const st = suStore.get();
    if (!st) return;
    const p = $("#login-notif-su");
    p.hidden = !p.hidden;
  }
  function stopSuPoll() {
    if (suTimer) {
      clearInterval(suTimer);
      suTimer = null;
    }
  }
  async function suPollOnce() {
    const st = suStore.get();
    if (!st || !$("#lf")) return stopSuPoll();
    try {
      const r = await api("signup/status?token=" + encodeURIComponent(st.token));
      if (r.status === "approved") {
        stopSuPoll();
        suStore.set({ ...st, status: "approved", by: r.decided_by, role: r.role });
        suRefresh();
        if (suShown()) toast("Your sign-up was approved. You can sign in now.");
      } else if (r.status === "declined") {
        stopSuPoll();
        suStore.set({ ...st, status: "declined", by: r.decided_by, reason: r.decision_reason });
        suRefresh();
        if (suShown()) {
          $("#login-notif-su").hidden = false;
          toast("Your sign-up request was declined.", true);
        }
      } else if (["unknown", "expired"].includes(r.status)) {
        stopSuPoll();
        suStore.set(null);
        suRefresh();
      }
    } catch {}
  }
  function startSuPoll() {
    stopSuPoll();
    suRefresh();
    const st = suStore.get();
    if (!st || st.status !== "pending") return;
    suPollOnce();
    suTimer = setInterval(suPollOnce, 5000);
  }
  function signupDialog() {
    const { o, close } = modal(
      `<h2>Welcome! Let's get you set up</h2><form id="su-f" class="fp-form" autocomplete="off">
      <p class="mu">First time here? Pick a username and password below. An admin, manager or IT Support will review your request and assign your role — you'll see a notice right here on this page once it's ready, and then you're good to sign in.</p>
      ${pwField("su-n", "Pick a username")}${pwField("su-1", "Create a password", "password")}${pwField("su-2", "Confirm password", "password")}
      ${formActs("Request my account")}</form>`,
      "Create an account",
      "fpdlg",
    );
    const f = $("#su-f", o);
    f.onsubmit = async (e) => {
      e.preventDefault();
      formErr(f, "");
      const username = $("#su-n", o).value.trim();
      const pw = newPwPair(f, "#su-1", "#su-2");
      if (!pw) return;
      if (pw.length < 8) return formErr(f, "Password needs at least 8 characters.");
      try {
        const r = await api("signup", "POST", { username, password: pw });
        suStore.set({ token: r.token, username, status: "pending" });
        suSetOwn(r.token);
        close();
        toast("You're on the list! Keep an eye on the bell up top — we'll let you know here once it's reviewed.");
        startSuPoll();
      } catch (er) {
        formErr(f, er.message);
      }
    };
    $("#su-n", o).focus();
  }
  function loginView() {
    A.innerHTML = `<div class="loginwrap"><button class="theme-toggle login-theme-toggle" id="login-theme-toggle" type="button" aria-label="Switch theme"></button><div class="login-bell-wrap notif-wrap" id="login-bell-wrap" hidden><button class="notif-btn" id="login-bell" type="button" aria-label="Password request status"></button><div class="notif-panel" id="login-notif" hidden></div></div><div class="login-bell-wrap login-bell-wrap-su notif-wrap" id="login-bell-wrap-su" hidden><button class="notif-btn" id="login-bell-su" type="button" aria-label="Sign-up request status"></button><div class="notif-panel" id="login-notif-su" hidden></div></div><div class="login-layout"><section class="login-stage"><div class="login-stage-copy"><div class="product-badge"><span class="product-mark">${ic("logo")}</span><span class="product-name">Camera Dashboard</span><span class="product-caption">Secure camera access</span></div><span class="login-kicker"><i></i> CAMERA NETWORK / CONTROL ROOM</span><h1>Every location.<br><em>In clear view.</em></h1>
<p>One secure place to check your camera network and get to the view you need.</p>
</div></section><div class="login"><div class="box"><div class="brand">${ic("logo")}<span>Camera Dashboard</span></div>
  <div><h1 style="font-size:26px">Sign in</h1>
<p class="mu">Use the username and password given to you by IT.</p></div>
  <form id="lf" class="form" style="grid-template-columns:1fr" autocomplete="off" novalidate><div class="field"><label for="lu">Username</label><div id="username-input" class="login-flow-input"><input id="lu" class="flow-text" autocomplete="off" autocapitalize="none" required><span id="username-flow" class="login-flow-text" aria-hidden="true"></span></div>
</div>
  <div class="field"><label for="lp">Password</label><div class="password-input"><input id="lp" class="is-masked" type="password" autocomplete="current-password" required><span id="password-mask" class="password-mask" aria-hidden="true" hidden></span><button class="password-toggle" id="password-toggle" type="button" aria-label="Show password" aria-pressed="false"><svg class="eye-show" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg><svg class="eye-hide" viewBox="0 0 24 24" aria-hidden="true"><path d="m3 3 18 18M10.6 10.6a2 2 0 0 0 2.8 2.8"/><path d="M9.9 5.2A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a15 15 0 0 1-3 3.8M6.2 6.2C3.5 8 2 12 2 12s3.6 7 10 7a10.6 10.6 0 0 0 4-.8"/></svg></button></div>
<span id="caps-warning" class="caps-warning" role="status" aria-live="polite" hidden>Caps Lock is on</span></div>
  <div class="err" id="le" role="alert"></div>
<button class="btn primary" id="lb">Sign in</button><div class="login-link-row"><button type="button" class="linkbtn" id="fp">Forgot password?</button><button type="button" class="linkbtn" id="su-link">New here? Create an account</button></div><div class="pwreq-banner" id="pwreq-banner" role="status" hidden></div>
</form><div class="login-assurance"><span class="login-assurance-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 19 6v5c0 4.7-2.9 8-7 10-4.1-2-7-5.3-7-10V6l7-3Z"/><path d="m9 12 2 2 4-4"/></svg></span><span><b>SECURE SIGN-IN</b><small>Your access is recorded in dashboard logs.</small></span></div>
</div>
  </div></div>${creditBadge("login-credit")}</div>`;
    refreshThemeButtons();
    $("#login-theme-toggle").onclick = toggleTheme;
    $("#fp").onclick = forgotDialog;
    $("#login-bell").onclick = pwBellClick;
    $("#su-link").onclick = signupDialog;
    $("#login-bell-su").onclick = suBellClick;
    pwSetOwn(null); /* a new login page = nobody owns the stored request until they type their username */
    suSetOwn(null);
    $("#lu").addEventListener("input", pwRefresh);
    $("#lu").addEventListener("input", suRefresh);
    if (!window.__pwBellOutside) {
      window.__pwBellOutside = true;
      document.addEventListener("click", (e) => {
        const p = $("#login-notif");
        if (p && !p.hidden && !e.target.closest("#login-bell-wrap")) p.hidden = true;
        const ps = $("#login-notif-su");
        if (ps && !ps.hidden && !e.target.closest("#login-bell-wrap-su")) ps.hidden = true;
      });
    }
    startPwPoll();
    startSuPoll();
    const passwordField = $("#lp"),
      capsWarning = $("#caps-warning"),
      passwordMask = $("#password-mask"),
      usernameField = $("#lu"),
      usernameFlow = $("#username-flow");
    let capsLockOn = false;
    const renderUsernameFlow = () => {
      const chars = Array.from(usernameField.value);
      usernameField.classList.toggle("has-value", chars.length > 0);
      while (usernameFlow.children.length > chars.length) usernameFlow.lastElementChild.remove();
      chars.forEach((char, index) => {
        const current = usernameFlow.children[index];
        if (current?.textContent === char) return;
        const node = document.createElement("span");
        node.className = "login-flow-char";
        node.textContent = char;
        if (current) current.replaceWith(node);
        else usernameFlow.appendChild(node);
      });
      usernameFlow.style.transform = `translateX(${-usernameField.scrollLeft}px)`;
    };
    usernameField.addEventListener("input", renderUsernameFlow);
    usernameField.addEventListener("scroll", renderUsernameFlow);
    usernameField.addEventListener("change", renderUsernameFlow);
    const renderPasswordMask = () => {
      const count = Array.from(passwordField.value).length;
      passwordField.classList.toggle("has-value", count > 0);
      while (passwordMask.children.length > count) passwordMask.lastElementChild.remove();
      while (passwordMask.children.length < count) {
        const star = document.createElement("span");
        star.className = "password-mask-star";
        star.textContent = "*";
        passwordMask.appendChild(star);
      }
      passwordMask.hidden = !count || passwordField.type !== "password";
    };
    passwordField.addEventListener("input", renderPasswordMask);
    const updateCapsLock = (e) => {
      capsLockOn = e.getModifierState("CapsLock");
      capsWarning.hidden = !capsLockOn;
    };
    passwordField.addEventListener("keydown", updateCapsLock);
    passwordField.addEventListener("keyup", updateCapsLock);
    passwordField.addEventListener("focus", () => {
      capsWarning.hidden = !capsLockOn;
    });
    passwordField.addEventListener("blur", () => {
      capsWarning.hidden = true;
    });
    const submit = async (u, p) => {
      $("#le").textContent = "";
      const button = $("#lb");
      button.disabled = true;
      button.classList.add("loading");
      button.innerHTML = '<span class="button-spinner" aria-hidden="true"></span>Signing in…';
      try {
        me = await api("login", "POST", { username: u, password: p });
        warmLocations = await api("locations").catch(() => null);
        go("/", true);
      } catch (e) {
        $("#le").textContent = e.message;
        button.disabled = false;
        button.classList.remove("loading");
        button.textContent = "Sign in";
      }
    };
    $("#lf").onsubmit = (e) => {
      e.preventDefault();
      const username = $("#lu").value.trim(),
        password = $("#lp").value;
      if (!username || !password) {
        $("#le").textContent = !username
          ? "Enter your username to continue."
          : "Enter your password to continue.";
        const field = !username ? usernameField : passwordField;
        field.focus({ preventScroll: true });
        return;
      }
      $("#le").textContent = "";
      submit(username, password);
    };
    $("#password-toggle").onclick = () => {
      const input = $("#lp"),
        show = input.type === "password";
      input.type = show ? "text" : "password";
      input.classList.toggle("is-masked", !show);
      renderPasswordMask();
      const button = $("#password-toggle");
      button.setAttribute("aria-label", show ? "Hide password" : "Show password");
      button.setAttribute("aria-pressed", String(show));
      input.focus({ preventScroll: true });
    };
    $$("[data-acct]").forEach(
      (b) =>
        (b.onclick = () => {
          const [u, p] = b.dataset.acct.split("|");
          submit(u, p);
        }),
    );
    if (!introPlayed) {
      introPlayed = true;
      const intro = document.createElement("div");
      intro.className = "login-intro";
      intro.innerHTML = `<button class="theme-toggle intro-theme-toggle" id="intro-theme-toggle" type="button" aria-label="Switch theme"></button><div class="intro-lockup"><span class="intro-emblem">${ic("logo")}</span><strong>Camera <span>Dashboard</span></strong><i class="intro-progress"><b></b></i></div>`;
      A.appendChild(intro);
      refreshThemeButtons();
      $("#intro-theme-toggle").onclick = toggleTheme;
      setTimeout(
        () => {
          intro.remove();
          $("#lu")?.focus({ preventScroll: true });
        },
        window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 1750,
      );
    } else $("#lu").focus();
  }

  /* ---------- home: pick a location ---------- */
  async function homeView() {
    const m = $("#main");
    const locs = warmLocations ?? (await api("locations"));
    warmLocations = null;
    const tot = locs.reduce((a, l) => a + l.total, 0),
      act = locs.reduce((a, l) => a + l.active, 0);
    const locCards = locs
      .map(
        (
          l,
        ) => `<button class="loc ${l.total ? "" : "loc-empty"}" data-go="/location/${l.id}" data-n="${esc(l.name.toLowerCase())}"><span class="loc-name">${esc(l.name)}</span>
  <span class="loc-count"><b>${l.active}</b> of ${l.total} cameras online</span>${l.total ? `<span class="meter"><i style="width:${Math.round((l.active / l.total) * 100)}%"></i></span>${statusPill(l.active, l.total)}` : '<span class="setup-chip">Open location · Setup needed</span>'}</button>`,
      )
      .join("");
    m.innerHTML = `<div class="page"><div class="head"><h1>Choose a location</h1><p class="lead">Pick a location to see its available cameras and live status.</p>
</div>
  ${
    locs.length && tot === 0
      ? `<section class="setup-panel"><div class="setup-copy"><h2>No cameras connected yet</h2><p>${locs.length === 1 ? "Your location is" : "Your locations are"} ready. Add an NVR and its cameras to start viewing live feeds.</p>
  ${me.role === "admin" ? '<button class="btn primary" id="setup-nvr">Connect cameras</button>' : '<span class="setup-note">Please ask your dashboard admin to connect the cameras.</span>'}</div>
  <div class="setup-flow" aria-hidden="true"><span class="setup-node"><i>${ic("logo")}</i><b>Location</b></span><span class="setup-link"></span><span class="setup-node"><i>${ic("key")}</i><b>NVR</b></span><span class="setup-link"></span><span class="setup-node"><i>${ic("cam")}</i><b>Cameras</b></span></div></section>
  <section class="setup-locations"><div class="setup-locations-head"><h2>Your locations</h2>
<span>${locs.length} ready to connect</span></div><div class="search search-wide">${ic("search")}<input id="location-search" type="search" placeholder="Search locations" aria-label="Search locations"></div>
<div class="setup-location-list">${locs.map((l) => `<button class="setup-location" data-location-name="${esc(l.name.toLowerCase())}" data-go="/location/${l.id}"><i>${ic("logo")}</i>${esc(l.name)}<b>Open location</b></button>`).join("")}</div><p class="mu search-empty" id="location-none" hidden>No locations match your search.</p>
</section>`
      : locs.length
        ? `${tot ? `<div class="summary" role="status"><div><b>${tot}</b><span>cameras</span></div><div class="ok"><b>${act}</b><span>online</span></div><div class="bad"><b>${tot - act}</b><span>offline</span></div></div>` : ""}
  <div class="search search-wide">${ic("search")}<input id="location-search" type="search" placeholder="Search locations" aria-label="Search locations"></div>
  <div class="locgrid" id="lg">${locCards}</div><p class="mu search-empty" id="location-none" hidden>No locations match your search.</p>`
        : `<div class="empty setup-no-location">${ic("cam")}<p>No locations have been added yet.</p><p class="dim">Once a location and NVR are set up, its cameras will appear here.</p>${me.role === "admin" ? '<button class="btn primary" id="setup-location">Add a location</button>' : '<span class="dim">Please ask your dashboard admin to set up access.</span>'}</div>`
  }</div>`;
    const setupNvr = $("#setup-nvr");
    if (setupNvr)
      setupNvr.onclick = () => {
        adminTab = "nvrs";
        go("/admin");
      };
    const setupLoc = $("#setup-location");
    if (setupLoc)
      setupLoc.onclick = () => {
        adminTab = "locations";
        go("/admin");
      };
    const q = $("#location-search");
    if (q)
      q.oninput = () => {
        const v = q.value.trim().toLowerCase();
        let n = 0;
        $$(".loc,[data-location-name]").forEach((b) => {
          const name = b.dataset.locationName ?? b.dataset.n ?? "";
          const match = name.includes(v);
          b.hidden = !match;
          n += match;
        });
        $("#location-none").hidden = n > 0;
      };
  }

  /* ---------- location: see its cameras ---------- */
  async function locationView(id) {
    const m = $("#main");
    const [locs, cams, areas] = await Promise.all([
      api("locations"),
      api(`locations/${id}/cameras`),
      api(`locations/${id}/areas`),
    ]);
    const loc = locs.find((l) => l.id == id);
    if (!loc) return errorView("You do not have access to this location.");
    let f = "all";
    const draw = () => {
      const list = cams.filter((c) => f === "all" || (f === "on") === !!c.active);
      const groups = areas
        .map((area) => ({ id: area.id, name: area.name, cameras: list.filter((c) => c.area_id == area.id) }))
        .filter((group) => f === "all" || group.cameras.length);
      const unassigned = list.filter((c) => !c.area_id);
      if (unassigned.length) groups.push({ id: null, name: "Unassigned", cameras: unassigned });
      $("#cg").innerHTML = groups.length
        ? groups
            .map((group) => {
              const items = group.cameras,
                online = items.filter((c) => c.active).length;
              return `<section class="area-camera-group" data-area-name="${esc(group.name.toLowerCase())}"><header class="area-camera-head"><h2>${esc(group.name)}</h2><p class="area-camera-count">${items.length ? `${items.length} camera${items.length === 1 ? "" : "s"} · ${online} online` : "No cameras assigned"}</p></header>${
                items.length
                  ? `<div class="camgrid">${items
                      .map(
                        (
                          c,
                        ) => `<button class="cam" ${c.active ? `data-go="/location/${id}/camera/${c.id}"` : 'aria-disabled="true"'} aria-label="${esc(c.name)}, ${c.active ? "live. Open" : "offline"}">${mediaTag(c)}
      <span class="cam-foot"><span class="cam-name">${esc(c.name)}</span><span class="pill ${c.active ? "live" : "off"}">${c.active ? "Live" : "Offline"}</span></span></button>`,
                      )
                      .join("")}</div>`
                  : me.role === "admin"
                    ? `<div class="area-camera-empty"><button class="btn sm" data-manage-area>Manage cameras</button></div>`
                    : ""
              }</section>`;
            })
            .join("")
        : `<div class="empty">${ic("cam")}<p>${cams.length ? "No cameras match this filter." : areas.length ? "No cameras are connected to this location yet." : "No areas or cameras have been set up for this location yet."}</p>${me.role === "admin" && !cams.length && f === "all" ? '<button class="btn primary" id="setup-location-areas">Set up areas and cameras</button>' : ""}</div>`;
      const setup = $("#setup-location-areas");
      if (setup)
        setup.onclick = () => {
          adminTab = "areas";
          go("/admin");
        };
      $$("[data-manage-area]").forEach(
        (button) =>
          (button.onclick = () => {
            adminTab = "cameras";
            go("/admin");
          }),
      );
      applyAreaSearch();
      cleanups.forEach((x) => x());
      cleanups = [];
      mountMedia($("#cg"), "grid", loc.name);
    };
    const applyAreaSearch = () => {
      const query = ($("#area-search")?.value || "").trim().toLowerCase();
      let visible = 0;
      $$(".area-camera-group").forEach((group) => {
        const match = group.dataset.areaName.includes(query);
        group.hidden = !match;
        if (match) visible++;
      });
      const noMatch = $("#area-none");
      if (noMatch) noMatch.hidden = visible > 0 || !query;
    };
    const on = cams.filter((c) => c.active).length;
    m.innerHTML = `<div class="page"><div class="head"><button class="btn ghost back" data-go="/">${ic("back")}All locations</button>
  <div class="row between"><h1>${esc(loc.name)}</h1>${statusPill(on, cams.length)}</div><p class="lead">${cams.length ? `${on} of ${cams.length} cameras are online. Choose a camera to open its live view.` : areas.length ? "Your areas are ready. Add an NVR and assign its cameras to the right area." : "Camera status for this location. Add areas and an NVR in Manage when you are ready to connect cameras."}</p></div>
  <div class="summary location-summary" role="status"><div><b>${cams.length}</b><span>cameras</span></div><div class="ok"><b>${on}</b><span>online</span></div><div class="bad"><b>${cams.length - on}</b><span>offline</span></div></div>
  <div class="seg" role="group" aria-label="Filter cameras"><button data-f="all" aria-pressed="true">All (${cams.length})</button><button data-f="on" aria-pressed="false">Online (${on})</button><button data-f="off" aria-pressed="false">Offline (${cams.length - on})</button></div>
  ${areas.length ? `<div class="search search-wide area-search">${ic("search")}<input id="area-search" type="search" placeholder="Search areas" aria-label="Search areas"></div>
<p class="mu search-empty" id="area-none" hidden>No areas match your search.</p>` : ""}
  <div class="area-groups" id="cg"></div></div>`;
    const areaSearch = $("#area-search");
    if (areaSearch) areaSearch.oninput = applyAreaSearch;
    $$(".seg button").forEach(
      (b) =>
        (b.onclick = () => {
          f = b.dataset.f;
          $$(".seg button").forEach((x) => x.setAttribute("aria-pressed", x === b));
          draw();
        }),
    );
    draw();
  }

  /* ---------- one camera with a compact live preview ---------- */
  async function cameraView(lid, cid) {
    const m = $("#main");
    const [locs, cams] = await Promise.all([api("locations"), api(`locations/${lid}/cameras`)]);
    const loc = locs.find((l) => l.id == lid),
      cam = cams.find((c) => c.id == cid);
    if (!loc || !cam) return errorView("This camera is not available.", `/location/${lid}`);
    const live = cams.filter((c) => c.active),
      i = live.findIndex((c) => c.id == cid),
      prev = live[(i - 1 + live.length) % live.length],
      next = live[(i + 1) % live.length],
      others = live.filter((c) => c.id != cid).slice(0, 8);
    const startTime = new Date();
    startTime.setDate(startTime.getDate() - 4);
    startTime.setHours(8, 0, 0, 0);
    const endTime = new Date(startTime);
    endTime.setHours(9, 0, 0, 0);
    const localDate = (d) => {
        const local = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
        return local.toISOString().slice(0, 10);
      },
      timeValue = (d) =>
        `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
    const minRecordDate = cam.retention_days
      ? localDate(new Date(Date.now() - cam.retention_days * 86400000))
      : null;
    m.innerHTML = `<div class="page"><div class="head"><button class="btn ghost back" data-go="/location/${lid}">${ic("back")}Back to ${esc(loc.name)}</button>
  <div class="row between"><div class="row"><h1>${esc(cam.name)}</h1>${cam.active ? '<span class="pill live">Live</span>' : '<span class="pill off">Offline</span>'}</div>
  <div class="row">${live.length > 1 && cam.active ? `<button class="btn" data-go="/location/${lid}/camera/${prev.id}" aria-label="Previous camera">${ic("back")}Previous</button><button class="btn" data-go="/location/${lid}/camera/${next.id}" aria-label="Next camera">Next${ic("next")}</button>` : ""}
  </div></div></div>
  <div class="camera-workspace"><section class="panel recording-panel"><div class="recording-heading"><div><h2>Past recordings</h2>
<p class="mu">${me.role === "admin" ? "Choose a time window to play back or download footage." : "Choose a time window and say why you need it. Playback and download need separate admin, manager or IT Support approval."}</p>${cam.retention_days ? `<p class="dim">This recorder keeps the last ${cam.retention_days} day${cam.retention_days === 1 ? "" : "s"} of footage (since ${new Date(`${minRecordDate}T12:00:00`).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}).</p>` : ""}</div>${me.role === "admin" ? "" : '<span class="pill warn">Approval required</span>'}</div><form id="recording-form" class="recording-form" autocomplete="off"><section class="recording-range-section"><div class="recording-subheading"><h3>Calendar</h3>
<p>Select the start and end dates for the footage.</p></div><div class="recording-range-grid"><div class="field"><label for="record-from-date-trigger">From date</label>${datePickerMarkup("record-from-date", localDate(startTime), minRecordDate)}</div><div class="field"><label for="record-to-date-trigger">To date</label>${datePickerMarkup("record-to-date", localDate(endTime), minRecordDate)}</div></div></section><section class="recording-range-section"><div class="recording-subheading"><h3>Time <span>Hours &amp; minutes</span></h3>
<p>Choose when the clip starts and ends.</p></div><div class="recording-range-grid"><div class="field"><label for="record-from-time">From time</label><input id="record-from-time" type="time" step="60" value="${timeValue(startTime)}" required></div><div class="field"><label for="record-to-time">To time</label><input id="record-to-time" type="time" step="60" value="${timeValue(endTime)}" required></div></div></section><div class="recording-range-confirm"><button class="btn" id="record-range-set" type="button">Set time range</button><p class="dim" id="recording-range-summary" role="status">Select your dates and times, then set the range.</p>
</div>${me.role === "admin" ? "" : '<div class="field recording-reason"><label for="record-reason">Why do you need this recording? <span class="req">(required)</span></label><textarea id="record-reason" rows="3" maxlength="300" placeholder="Example: Checking an incident reported at the gate on that day"></textarea></div>'}<div class="recording-actions"><button class="btn" type="button" data-request-recording="view" disabled>${ic("cam")}${me.role === "admin" ? "Playback" : "Request playback"}</button><button class="btn primary" type="button" data-request-recording="download" disabled>${ic("download")}${me.role === "admin" ? "Download" : "Request download"}</button></div></form><div class="recording-requests" id="recording-requests"><p class="dim">Loading your requests…</p>
</div></section><aside class="camera-preview-card"><div class="camera-preview-heading"><div><b>Live preview</b><span>${esc(cam.name)}</span></div><span class="pill ${cam.active ? "live" : "off"}">${cam.active ? "Live" : "Offline"}</span></div><div class="stage camera-preview" id="stage">${mediaTag(cam)}</div><button class="btn camera-preview-fullscreen" id="fs">${ic("expand")}Full screen</button></aside></div>
  ${others.length ? `<div class="head"><h2>More cameras in ${esc(loc.name)}</h2></div><div class="strip">${others.map((c) => `<button class="cam" data-go="/location/${lid}/camera/${c.id}" aria-label="Open ${esc(c.name)}">${mediaTag(c)}<span class="cam-foot"><span class="cam-name">${esc(c.name)}</span></span></button>`).join("")}</div>` : ""}</div>`;
    mountMedia($("#stage"), true, loc.name);
    initDatePickers();
    if ($(".strip")) mountMedia($(".strip"), false, loc.name);
    const requestsRoot = $("#recording-requests");
    const loadRecordingRequests = async () => {
      if (me.role === "admin") {
        requestsRoot.innerHTML = "";
        return;
      }
      try {
        const items = (await api(`recording-requests?camera_id=${cid}`)).filter(
          (x) => x.requester === me.username,
        );
        requestsRoot.innerHTML = items.length
          ? `<h3>Your requests</h3><div class="recording-request-list">${items.map((x) => `<article class="recording-request"><div><b>${x.kind === "view" ? "Playback" : "Download"} · ${esc(x.camera_name)}</b><small>${new Date(x.start_ts * 1000).toLocaleString()} – ${new Date(x.end_ts * 1000).toLocaleString()}</small><small>Submitted ${new Date(x.requested_ts * 1000).toLocaleString()}</small>${x.reason ? `<small>Your reason: ${esc(x.reason)}</small>` : ""}${x.status === "denied" && x.decision_reason ? `<small class="decline-note">Declined${x.decided_by ? ` by ${esc(x.decided_by)}` : ""}: ${esc(x.decision_reason)}</small>` : ""}</div><span class="request-status ${x.status}${x.used_ts ? " done" : ""}">${x.status === "pending" ? "Pending - awaiting review" : x.status === "approved" ? (x.used_ts ? "Done" : "Approved") : "Declined"}</span>${x.status === "approved" && x.used_ts ? `<small class="done-note">${x.kind === "view" ? "Playback viewed" : "Clip downloaded"} on ${new Date(x.used_ts * 1000).toLocaleString()}. To ${x.kind === "view" ? "watch" : "download"} again, send a new request.</small>` : x.status === "approved" ? (x.kind === "view" ? `<button class="btn sm" data-approved-play="${x.id}">Open approved playback</button>` : `<div class="approved-export"><button class="btn sm primary" data-approved-download="${x.id}">Download approved clip</button>${x.hash_id ? `<small>Export ID ${esc(x.hash_id)}</small>` : ""}</div>`) : ""}</article>`).join("")}</div>`
          : '<p class="dim">No recording requests for this camera yet.</p>';
        $$("[data-approved-play]", requestsRoot).forEach(
          (button) =>
            (button.onclick = async () => {
              openPlayback(button.dataset.approvedPlay, loadRecordingRequests);
            }),
        );
        $$("[data-approved-download]", requestsRoot).forEach(
          (button) =>
            (button.onclick = async () => {
              startDownload(button.dataset.approvedDownload, loadRecordingRequests);
            }),
        );
      } catch (error) {
        requestsRoot.innerHTML = `<p class="dim">${esc(error.message)}</p>`;
      }
    };
    await loadRecordingRequests();
    const requestRefresh = setInterval(loadRecordingRequests, 15000);
    cleanups.push(() => clearInterval(requestRefresh));
    let selectedRecordingRange = null;
    const rangeInputs = ["#record-from-date", "#record-to-date", "#record-from-time", "#record-to-time"].map(
        (selector) => $(selector),
      ),
      rangeSummary = $("#recording-range-summary"),
      requestButtons = $$("[data-request-recording]");
    const markRangeUnconfirmed = () => {
      selectedRecordingRange = null;
      requestButtons.forEach((button) => (button.disabled = true));
      rangeSummary.textContent = "Selection changed. Set the time range to continue.";
    };
    rangeInputs.forEach((input) => input.addEventListener("input", markRangeUnconfirmed));
    $("#record-range-set").onclick = () => {
      const [fromDate, toDate, fromTime, toTime] = rangeInputs.map((input) => input.value);
      if (!fromDate || !toDate || !fromTime || !toTime) {
        toast("Choose both dates and times first.", true);
        return;
      }
      const from = new Date(`${fromDate}T${fromTime}`).getTime() / 1000,
        to = new Date(`${toDate}T${toTime}`).getTime() / 1000;
      if (!Number.isFinite(from) || !Number.isFinite(to) || from >= to || to > Date.now() / 1000) {
        toast("Choose a valid past date and time range.", true);
        return;
      }
      selectedRecordingRange = { from, to };
      requestButtons.forEach((button) => (button.disabled = false));
      rangeSummary.textContent = `Set: ${new Date(from * 1000).toLocaleString()} – ${new Date(to * 1000).toLocaleString()}`;
    };
    requestButtons.forEach(
      (button) =>
        (button.onclick = async () => {
          if (!selectedRecordingRange) {
            toast("Set the date and time range first.", true);
            return;
          }
          try {
            const reasonBox = $("#record-reason"),
              reason = reasonBox ? reasonBox.value.trim() : "";
            if (reasonBox && reason.length < 5) {
              toast("Please write why you need this recording.", true);
              reasonBox.focus();
              return;
            }
            const made = await api("recording-requests", "POST", {
              camera_id: cid,
              kind: button.dataset.requestRecording,
              start_ts: selectedRecordingRange.from,
              end_ts: selectedRecordingRange.to,
              reason,
            });
            if (me.role === "admin") {
              if (made.kind === "view") openPlayback(made.id, loadRecordingRequests);
              else startDownload(made.id, loadRecordingRequests);
              return;
            }
            toast(
              "Request sent for approval. You will get a notification here when it is approved or declined.",
            );
            if (reasonBox) reasonBox.value = "";
            await loadRecordingRequests();
            checkMyRequests(true);
          } catch (error) {
            toast(error.message, true);
          }
        }),
    );
    $("#fs").onclick = () => {
      const s = $("#stage");
      try {
        if (document.fullscreenElement) {
          document.exitFullscreen();
        } else {
          s.innerHTML = mediaTag(cam); // drop the old mounted preview first, or the new one just stacks on top of it (ghosting)
          mountMedia(s, true, loc.name, true); // full screen -> switch the preview to the main (HD) stream
          s.requestFullscreen().catch(() => toast("Full screen is not available here.", true));
        }
      } catch {
        toast("Full screen is not available here.", true);
      }
    };
    const onCameraFsChange = () => {
      const s = $("#stage");
      if (!document.fullscreenElement && s) {
        s.innerHTML = mediaTag(cam); // same: clear the HD mount before remounting the sub-stream
        mountMedia(s, true, loc.name); // back out of full screen -> revert to the small-preview sub-stream
      }
    };
    document.addEventListener("fullscreenchange", onCameraFsChange);
    cleanups.push(() => document.removeEventListener("fullscreenchange", onCameraFsChange));
    const key = (e) => {
      if (!live.length || e.target.closest("input,select")) return;
      if (e.key === "ArrowLeft") go(`/location/${lid}/camera/${prev.id}`);
      if (e.key === "ArrowRight") go(`/location/${lid}/camera/${next.id}`);
    };
    document.addEventListener("keydown", key);
    cleanups.push(() => document.removeEventListener("keydown", key));
  }

  /* ---------- admin ---------- */
  let addMode = "nvr";
  const BRANDS = [
    ["hikvision", "Hikvision"],
    ["cpplus", "CP Plus"],
    ["dahua", "Dahua"],
    ["generic", "Other"],
  ];
  async function adminView() {
    const m = $("#main");
    const o = await api("admin/overview");
    const tabs = [
      ["locations", "Locations"],
      ["areas", "Areas"],
      ["nvrs", "NVRs"],
      ["cameras", "Cameras"],
      ["bulk", "Bulk import"],
      ["people", "People"],
    ];
    m.innerHTML = `<div class="page"><div class="head"><h1>Manage</h1><p class="lead">Set up locations, recorders, cameras and who can watch.</p>
</div>
  <div class="tabs" role="tablist">${tabs.map(([k, l]) => `<button role="tab" data-t="${k}" aria-selected="${k === adminTab}">${l}</button>`).join("")}</div><div id="ap"></div></div>`;
    $$(".tabs button").forEach(
      (b) =>
        (b.onclick = () => {
          adminTab = b.dataset.t;
          $$(".tabs button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
          adminView();
        }),
    );
    const run = async (f, msg) => {
      const y = window.scrollY;
      try {
        await f();
        toast(msg);
        await adminView();
        window.scrollTo(0, y);
      } catch (e) {
        toast(e.message, true);
      }
    };
    const P_ = $("#ap"),
      lopt = o.locations.map((l) => `<option value="${l.id}">${esc(l.name)}</option>`).join("");
    const locOptions = (sel) =>
      `${o.locations.map((l) => `<option value="${l.id}" ${l.id == sel ? "selected" : ""}>${esc(l.name)}</option>`).join("")}<option value="__new">+ Add new location...</option>`;
    const areaOptions = (locationId, selected = "", emptyLabel = "Unassigned") =>
      `<option value="">${emptyLabel}</option>${o.areas
        .filter((x) => x.location_id == locationId)
        .map((x) => `<option value="${x.id}" ${x.id == selected ? "selected" : ""}>${esc(x.name)}</option>`)
        .join("")}`;
    const needLoc = `<div class="empty">${ic("cam")}<p>Add a location first, like "OPD Block" or "Main Gate".</p><button class="btn primary" id="gl">Add a location</button></div>`;
    if (adminTab === "locations") {
      P_.innerHTML = `<div class="panel"><h2>Add a location</h2><p class="mu">Add a clear name people will recognise, such as a ward, block or gate.</p>
    <form id="fl" class="row" autocomplete="off"><div class="field" style="flex:1 1 240px"><label for="ln">Location name</label><input id="ln" name="new-location-name" autocomplete="off" placeholder="For example: Emergency" required></div>
<button class="btn primary" style="align-self:flex-end">${ic("plus")}Add location</button></form></div>
    <div class="panel"><h2>Your locations</h2><div class="list">${
      o.locations
        .map((l) => {
          const n = o.nvrs.filter((x) => x.location_id == l.id).length;
          return `<div class="item"><div class="main"><b>${esc(l.name)}</b><span class="dim">${n} NVR${n === 1 ? "" : "s"}</span></div><div class="acts"><button class="btn sm" data-el="${l.id}" data-n="${esc(l.name)}">Edit</button><button class="btn sm danger" data-dl="${l.id}" data-n="${esc(l.name)}">${ic("trash")}Delete</button></div></div>`;
        })
        .join("") || '<p class="mu">No locations yet.</p>'
    }</div></div>`;
      $("#fl").onsubmit = (e) => {
        e.preventDefault();
        run(() => api("admin/locations", "POST", { name: $("#ln").value }), "Location added.");
      };
      $$("[data-el]").forEach(
        (b) =>
          (b.onclick = async () => {
            const v = await ask({
              title: "Edit location",
              text: "Update this location name. This only changes its dashboard label; its linked NVRs and cameras stay connected.",
              fields: [{ label: "Location name", value: b.dataset.n }],
              ok: "Save",
            });
            if (v)
              run(() => api(`admin/locations/${b.dataset.el}`, "PUT", { name: v[0] }), "Location updated.");
          }),
      );
      $$("[data-dl]").forEach(
        (b) =>
          (b.onclick = async () => {
            const confirm = await confirmDelete(
              `Delete ${b.dataset.n}?`,
              "Its NVRs and cameras will be removed from this dashboard. Nothing changes on the real recorders.",
            );
            if (confirm)
              run(() => api("admin/locations/" + b.dataset.dl, "DELETE", confirm), "Location deleted.");
          }),
      );
    }
    if (adminTab === "areas") {
      P_.innerHTML = `<div class="panel"><h2>Add an area</h2><p class="mu">Create named sections inside a location, such as Main Gate or Basement. Assign cameras to them from the Cameras tab.</p>
    ${o.locations.length ? `<form id="fa" class="row" autocomplete="off"><div class="field"><label for="al">Location</label><select id="al">${lopt}</select></div><div class="field" style="flex:1 1 240px"><label for="an">Area name</label><input id="an" name="new-area-name" autocomplete="off" placeholder="For example: Main Gate" required maxlength="80"></div>
<button class="btn primary" style="align-self:flex-end">${ic("plus")}Add area</button></form>` : needLoc}</div>
    <div class="panel"><h2>Areas by location</h2><div class="list">${o.areas.map((x) => `<div class="item"><div class="main"><b>${esc(x.name)}</b><span class="dim">${esc(x.location)} · ${o.cameras.filter((c) => c.area_id == x.id).length} cameras</span></div><div class="acts"><button class="btn sm" data-ea="${x.id}">Edit</button><button class="btn sm danger" data-da="${x.id}" data-n="${esc(x.name)}">${ic("trash")}Delete</button></div></div>`).join("") || '<p class="mu">No areas yet. Add one for a location to organize its cameras.</p>'}</div></div>`;
      const fa = $("#fa");
      if (fa)
        fa.onsubmit = (e) => {
          e.preventDefault();
          run(
            () => api("admin/areas", "POST", { location_id: +$("#al").value, name: $("#an").value }),
            "Area added.",
          );
        };
      $$("[data-ea]").forEach(
        (b) =>
          (b.onclick = async () => {
            const x = o.areas.find((v) => v.id == b.dataset.ea);
            if (!x) return;
            const v = await ask({
              title: `Edit ${x.name}`,
              text: "Update the area name or move it to another location. Moving it will unassign its cameras so each camera stays matched to its recorder location.",
              fields: [
                {
                  label: "Location",
                  type: "select",
                  value: x.location_id,
                  options: o.locations.map((l) => [l.id, l.name]),
                },
                { label: "Area name", value: x.name },
              ],
              ok: "Save changes",
            });
            if (v)
              run(
                () => api(`admin/areas/${x.id}`, "PUT", { location_id: +v[0], name: v[1] }),
                "Area updated.",
              );
          }),
      );
      $$("[data-da]").forEach(
        (b) =>
          (b.onclick = async () => {
            const confirm = await confirmDelete(
              `Delete ${b.dataset.n}?`,
              "Cameras in this area stay connected to their NVR and become unassigned.",
            );
            if (confirm)
              run(
                () => api(`admin/areas/${b.dataset.da}`, "DELETE", confirm),
                "Area deleted; its cameras are unassigned.",
              );
          }),
      );
    }

    const addDevicePanel = () => {
      const host = $("#addpanel");
      if (!host) return;
      if (!o.locations.length) {
        host.innerHTML = `<h2>Add cameras</h2>${needLoc}`;
        return;
      }
      const isNvr = addMode === "nvr";
      let found = null;
      host.innerHTML = `<h2>Add cameras</h2>
    <div class="seg" role="group" aria-label="What are you adding"><button type="button" data-mode="nvr" aria-pressed="${isNvr}">Recorder (NVR)</button><button type="button" data-mode="camera" aria-pressed="${!isNvr}">Single camera</button></div>
    <p class="mu">${isNvr ? "Enter the NVR address and login. We find every camera connected to it, so you do not have to type them in." : "Use this for a camera that is not on an NVR. Enter the camera address and login."} Use a <b>view-only</b> login where possible.</p>
    <form id="fn" class="form">
      <div class="field"><label for="nl">Location</label><select id="nl">${lopt}</select></div>
      <div class="field"><label for="narea">Default camera area</label><select id="narea">${areaOptions(o.locations[0].id, "", "Leave unassigned")}</select></div>
      <div class="field"><label for="nn">${isNvr ? "NVR name" : "Camera name"}</label><input id="nn" placeholder="${isNvr ? "For example: OPD NVR 1" : "For example: Pharmacy door"}" required></div>
      <div class="field"><label for="nv">Brand</label><select id="nv">${BRANDS.map(([v, l]) => `<option value="${v}">${l}</option>`).join("")}</select></div>
      <div class="field"><label for="ni">${isNvr ? "NVR IP address" : "Camera IP address"}</label><input id="ni" placeholder="10.20.1.15" required inputmode="decimal"></div>
      ${isNvr ? `<div class="field"><label for="nwp">Web page port</label><input id="nwp" type="number" value="80" min="1" max="65535" required><small>The port you type after the IP in a browser. Usually 80.</small></div>` : ""}
      <div class="field"><label for="np">Video port</label><input id="np" type="number" value="554" min="1" max="65535" required><small>Usually 554.</small></div>
      <div class="field"><label for="nu">${isNvr ? "View-only username (saved)" : "Camera username (saved)"}</label><input id="nu" autocomplete="off" required></div>
      <div class="field"><label for="nw">${isNvr ? "View-only password (saved)" : "Camera password (saved)"}</label><input id="nw" type="password" autocomplete="new-password" required><small>Stored encrypted. Nobody can see it again.</small></div>
      <div class="field"><label for="nret">Recording retention (days)</label><input id="nret" type="number" min="1" max="3650" placeholder="Leave blank if unknown"><small>How many days of recordings this NVR actually keeps. Shown to users and used to stop playback/download requests for footage older than this.</small></div>
      ${
        isNvr
          ? `<details class="full more"><summary>Different login for finding cameras, or search limit</summary><p class="mu">Some NVRs only show their camera list to an admin login. That login is used once to look and is never saved.</p>
        <div class="form"><div class="field"><label for="fu">Admin username</label><input id="fu" autocomplete="off"></div>
<div class="field"><label for="fp">Admin password</label><input id="fp" type="password" autocomplete="new-password"></div>
        <div class="field"><label for="nmax">Search up to this many cameras</label><input id="nmax" type="number" value="32" min="1" max="128"><small>Only used when the NVR cannot list its cameras itself.</small></div>
</div></details>`
          : ""
      }
      <div class="full row"><button type="button" class="btn ${isNvr ? "primary" : ""}" id="nfind">${isNvr ? "Find cameras" : "Test connection"}</button>${isNvr ? '<button type="button" class="btn" id="nmanual0">Add without searching</button>' : ""}${isNvr ? "" : `<button class="btn primary">${ic("plus")}Add camera</button>`}</div>
      <p class="full dim">Check the username and password first. Many wrong tries can lock the account on the NVR for a while.</p>
<div class="full" id="nres" aria-live="polite"></div>
    </form>`;
      $$("[data-mode]", host).forEach(
        (b) =>
          (b.onclick = () => {
            addMode = b.dataset.mode;
            addDevicePanel();
          }),
      );
      $("#nl").onchange = () => {
        $("#narea").innerHTML = areaOptions(+$("#nl").value, "", "Leave unassigned");
      };
      const base = () => ({
        kind: isNvr ? "nvr" : "camera",
        location_id: +$("#nl").value,
        area_id: $("#narea").value ? +$("#narea").value : null,
        name: $("#nn").value.trim(),
        vendor: $("#nv").value,
        ip: $("#ni").value.trim(),
        port: +$("#np").value,
        web_port: isNvr ? +$("#nwp").value : 80,
        username: $("#nu").value.trim(),
        password: $("#nw").value,
        retention_days: $("#nret").value ? +$("#nret").value : null,
      });
      const mark = (el) => {
        el.focus();
        el.scrollIntoView({ block: "center", behavior: "smooth" });
      };
      const needSave = async () => {
        const kind = isNvr ? "NVR" : "camera";
        if (!$("#nn").value.trim()) {
          toast(`Type a name for this ${kind} first (near the top of the form).`, true);
          mark($("#nn"));
          return false;
        }
        if (!$("#nu").value.trim() || !$("#nw").value) {
          const fu = isNvr ? $("#fu").value.trim() : "",
            fp = isNvr ? $("#fp").value : "";
          if (fu && fp) {
            const yes = await ask({
              title: "Save this login to show video?",
              text: "You typed an admin login to find the cameras. It is saved (encrypted) only if you choose so. A view-only login is safer. You can change the saved login later with Change login.",
              ok: "Save this login",
            });
            if (!yes) return false;
            $("#nu").value = fu;
            $("#nw").value = fp;
            return true;
          }
          toast(
            `Type the ${kind} username and password in the two boxes marked (saved), then press Add again.`,
            true,
          );
          mark($("#nu").value.trim() ? $("#nw") : $("#nu"));
          return false;
        }
        return true;
      };
      const msg = (cls, t) => {
        $("#nres").innerHTML =
          `<p class="add-msg ${cls}" role="${cls === "bad" ? "alert" : "status"}">${esc(t)}</p>`;
      };
      const renderFound = () => {
        const f = found;
        $("#nres").innerHTML =
          `<div class="found"><p class="add-msg ok"><b>${f.count} camera${f.count === 1 ? "" : "s"} found</b>${f.status_known === false ? " · live status is shown after you add" : ` · ${f.online} online`}${f.model ? ` · ${esc(f.model)}` : ""}</p>${f.notes.map((n) => `<p class="dim">${esc(n)}</p>`).join("")}
      <div class="tablewrap"><table><thead><tr><th><input type="checkbox" id="incall" checked aria-label="Select all cameras"></th><th>Channel</th><th>Camera name</th><th>Camera address</th><th>Status</th></tr>
</thead><tbody>${f.channels.map((c, i) => `<tr><td><input type="checkbox" data-inc="${i}" checked aria-label="Add channel ${c.channel}"></td><td>${c.channel}</td><td><input data-nm="${i}" value="${esc(c.name)}" maxlength="60" aria-label="Name for channel ${c.channel}"></td><td>${c.src_ip ? esc(c.src_ip) + (c.src_port ? ":" + c.src_port : "") : '<span class="dim">Not shown by this NVR</span>'}</td><td>${c.online === null ? '<span class="pill warn">Not checked</span>' : `<span class="pill ${c.online ? "" : "off"}">${c.online ? "Online" : "Offline"}</span>`}</td></tr>`).join("")}</tbody></table></div>
      <p class="dim">The username and password above are saved and used to show video.</p>
      <div class="row"><button type="button" class="btn primary" id="nadd">${ic("plus")}<span id="ncount">Add NVR with ${f.count} cameras</span></button></div></div>`;
        const boxes = $$("[data-inc]"),
          sync = () => {
            const n = boxes.filter((x) => x.checked).length;
            $("#ncount").textContent = `Add NVR with ${n} camera${n === 1 ? "" : "s"}`;
          };
        $("#incall").onchange = (e) => {
          boxes.forEach((x) => (x.checked = e.target.checked));
          sync();
        };
        boxes.forEach((x) => (x.onchange = sync));
        $("#nadd").onclick = async () => {
          const cams = f.channels
            .map((c, i) => ({
              ...c,
              name: $(`[data-nm="${i}"]`).value.trim(),
              inc: $(`[data-inc="${i}"]`).checked,
            }))
            .filter((c) => c.inc)
            .map(({ inc, ...c }) => c);
          if (!cams.length) {
            toast("Tick at least one camera.", true);
            return;
          }
          if (!(await needSave())) return;
          run(
            () => api("admin/nvrs", "POST", { ...base(), cameras: cams }),
            `NVR added with ${cams.length} camera${cams.length === 1 ? "" : "s"}.`,
          );
        };
      };
      $("#nfind").onclick = async () => {
        const alt = isNvr && $("#fu").value.trim(),
          user = alt ? $("#fu").value.trim() : $("#nu").value.trim(),
          pass = alt ? $("#fp").value : $("#nw").value;
        if (!$("#ni").value.trim() || !user || !pass) {
          toast("Enter the IP address, username and password first.", true);
          return;
        }
        const btn = $("#nfind"),
          label = btn.textContent;
        btn.disabled = true;
        btn.textContent = isNvr ? "Looking for cameras…" : "Testing…";
        try {
          const body = {
            vendor: $("#nv").value,
            ip: $("#ni").value.trim(),
            port: +$("#np").value,
            web_port: isNvr ? +$("#nwp").value : 80,
            username: user,
            password: pass,
            max_channels: isNvr ? +$("#nmax").value || 32 : 1,
          };
          if (isNvr) {
            found = await api("admin/discover", "POST", body);
            renderFound();
          } else {
            const r = await api("admin/test-camera", "POST", body);
            msg(r.ok ? "ok" : "bad", r.message);
          }
        } catch (e) {
          found = null;
          msg("bad", e.message);
          if (isNvr)
            $("#nres").insertAdjacentHTML(
              "beforeend",
              `<p class="dim">Still want to add it? Use <b>Add without searching</b> above.</p>`,
            );
        }
        btn.disabled = false;
        btn.textContent = label;
      };
      const m0 = $("#nmanual0");
      if (m0)
        m0.onclick = async () => {
          if (!(await needSave())) return;
          if (!$("#ni").value.trim()) {
            toast("Enter the IP address first.", true);
            return;
          }
          const v = await ask({
            title: "Add without searching",
            text: "Enter how many cameras the NVR has. They are created as Camera 1, Camera 2 and so on.",
            fields: [{ label: "Number of cameras", type: "number", value: 8 }],
            ok: "Add NVR",
          });
          if (v)
            run(
              () => api("admin/nvrs", "POST", { ...base(), channels: +v[0] }),
              "NVR added with its cameras.",
            );
        };
      $("#fn").onsubmit = async (e) => {
        e.preventDefault();
        if (isNvr) return $("#nfind").click();
        if (await needSave()) run(() => api("admin/nvrs", "POST", base()), "Camera added.");
      };
    };
    if (adminTab === "nvrs") {
      P_.innerHTML = `<div class="panel" id="addpanel"></div>
    <div class="panel"><h2>Your NVRs</h2><div class="list">${
      o.nvrs
        .map((n) => {
          const cameras = o.cameras.filter((c) => c.nvr_id == n.id),
            coverage =
              [
                ...new Set(
                  cameras.map((c) =>
                    c.area_id ? o.areas.find((x) => x.id == c.area_id)?.name || "Unassigned" : "Unassigned",
                  ),
                ),
              ]
                .map(
                  (name) =>
                    `${name} (${cameras.filter((c) => (c.area_id ? o.areas.find((x) => x.id == c.area_id)?.name || "Unassigned" : "Unassigned") === name).length})`,
                )
                .join(", ") || "No cameras configured";
          return `<div class="item"><div class="main"><b>${esc(n.name)}</b><span class="dim">${esc(n.loc)} · ${n.kind === "camera" ? "Single camera · " : ""}${esc(n.ip)}:${n.port} · ${esc((BRANDS.find((b) => b[0] === n.vendor) || [0, n.vendor])[1])}</span><span class="dim">Areas: ${esc(coverage)}</span><span class="dim">Recording retention: ${n.retention_days ? `${n.retention_days} day${n.retention_days === 1 ? "" : "s"}` : "Not set"}</span></div>
    <div class="acts">${n.online ? '<span class="pill">Online</span>' : '<span class="pill off">Offline</span>'}${n.kind === "camera" ? "" : `<button class="btn sm" data-sync="${n.id}">${ic("refresh")}Refresh cameras</button>`}<button class="btn sm" data-en="${n.id}">Edit ${n.kind === "camera" ? "camera" : "NVR"}</button><button class="btn sm" data-cr="${n.id}">${ic("key")}Change login</button><button class="btn sm danger" data-dn="${n.id}" data-n="${esc(n.name)}">${ic("trash")}Delete</button></div></div>`;
        })
        .join("") || '<p class="mu">No NVRs yet.</p>'
    }</div></div>`;
      addDevicePanel();
      const gl = $("#gl");
      if (gl)
        gl.onclick = () => {
          adminTab = "locations";
          adminView();
        };

      $$("[data-sync]").forEach(
        (b) =>
          (b.onclick = async () => {
            const t = b.innerHTML;
            b.disabled = true;
            b.textContent = "Checking…";
            try {
              const r = await api(`admin/nvrs/${b.dataset.sync}/sync`, "POST");
              toast(
                r.added
                  ? `${r.added} new camera${r.added === 1 ? "" : "s"} added. ${r.found} found on the NVR.`
                  : `Up to date. ${r.found} cameras found on the NVR.`,
              );
              adminView();
            } catch (e) {
              toast(e.message, true);
              b.disabled = false;
              b.innerHTML = t;
            }
          }),
      );
      $$("[data-en]").forEach(
        (b) =>
          (b.onclick = async () => {
            const n = o.nvrs.find((x) => x.id == b.dataset.en);
            if (!n) return;
            const v = await ask({
              title: `Edit ${n.name}`,
              text: "Update this recorder’s settings. Connected cameras remain attached.",
              fields: [
                {
                  label: "Location",
                  type: "select",
                  value: n.location_id,
                  options: o.locations.map((l) => [l.id, l.name]),
                },
                { label: "NVR name", value: n.name },
                { label: "IP address", value: n.ip },
                { label: "Port", type: "number", value: n.port },
                { label: "Brand", type: "select", value: n.vendor, options: BRANDS },
                { label: "Web page port", type: "number", value: n.web_port || 80 },
                {
                  label: "Recording retention (days, optional)",
                  type: "number",
                  value: n.retention_days || "",
                  optional: true,
                },
              ],
              ok: "Save changes",
            });
            if (v)
              run(
                () =>
                  api(`admin/nvrs/${n.id}`, "PUT", {
                    location_id: +v[0],
                    name: v[1],
                    ip: v[2],
                    port: +v[3],
                    vendor: v[4],
                    web_port: +v[5],
                    retention_days: v[6] ? +v[6] : null,
                  }),
                "NVR settings updated.",
              );
          }),
      );
      $$("[data-cr]").forEach(
        (b) =>
          (b.onclick = async () => {
            const v = await ask({
              title: "Change NVR login",
              text: "Enter the new view-only username and password.",
              fields: [{ label: "Username" }, { label: "Password", type: "password" }],
              ok: "Save",
            });
            if (v)
              run(
                () =>
                  api(`admin/nvrs/${b.dataset.cr}/credentials`, "PUT", { username: v[0], password: v[1] }),
                "Login updated.",
              );
          }),
      );
      $$("[data-dn]").forEach(
        (b) =>
          (b.onclick = async () => {
            const confirm = await confirmDelete(
              `Delete ${b.dataset.n}?`,
              "Its cameras will be removed from this dashboard. Nothing changes on the real recorder.",
            );
            if (confirm) run(() => api("admin/nvrs/" + b.dataset.dn, "DELETE", confirm), "NVR deleted.");
          }),
      );
    }
    if (adminTab === "cameras") {
      P_.innerHTML = o.nvrs.length
        ? o.nvrs
            .map((n) => {
              const cameras = o.cameras.filter((c) => c.nvr_id == n.id),
                nextChannel = Math.max(0, ...cameras.map((c) => c.channel)) + 1;
              return `<div class="panel"><div class="row between"><h2>${esc(n.name)} <span class="dim" style="font-weight:500;font-size:15px">- ${esc(n.loc)}</span></h2><button class="btn sm" data-addcam="${n.id}" data-next="${nextChannel}">${ic("plus")}Add camera</button></div>
      <p class="mu">Edit camera names, recorder channels, location, area and User access. A camera can be placed in any location, not only the recorder's.</p>
<div class="camera-list">${
        cameras
          .map(
            (
              c,
            ) => `<div class="camrow"><div class="field"><label for="c${c.id}">Camera name</label><input id="c${c.id}" data-cn="${c.id}" value="${esc(c.name)}" maxlength="60">${c.src_ip ? `<small>Camera address ${esc(c.src_ip)}${c.src_port ? ":" + c.src_port : ""}</small>` : ""}</div>
      <div class="field"><label for="ch${c.id}">Recorder channel</label><input id="ch${c.id}" data-cc="${c.id}" data-old="${c.channel}" type="number" min="1" max="128" value="${c.channel}"></div>
      <div class="field"><label for="cl${c.id}">Location</label><select id="cl${c.id}" data-loc="${c.id}">${locOptions(c.loc_id)}</select></div>
      <div class="field"><label for="ca${c.id}">Area</label><select id="ca${c.id}" data-area="${c.id}">${areaOptions(c.loc_id, c.area_id)}<option value="__new">+ Add new area...</option></select></div>
      <label class="sw"><input type="checkbox" data-ce="${c.id}" ${c.enabled ? "checked" : ""}>Show to Users</label><button class="btn sm danger" data-dc="${c.id}" data-n="${esc(c.name)}">${ic("trash")}Delete</button></div>`,
          )
          .join("") || '<p class="mu">No cameras configured for this recorder yet.</p>'
      }</div></div>`;
            })
            .join("")
        : `<div class="empty">${ic("cam")}<p>Add an NVR first. Its cameras will appear here.</p></div>`;
      $$("[data-cn]").forEach(
        (i) =>
          (i.onchange = async () => {
            try {
              await api("admin/cameras/" + i.dataset.cn, "PATCH", { name: i.value.trim() || "Camera" });
              toast("Name saved.");
            } catch (e) {
              toast(e.message, true);
            }
          }),
      );
      $$("[data-cc]").forEach(
        (i) =>
          (i.onchange = async () => {
            const value = +i.value;
            if (!Number.isInteger(value) || value < 1 || value > 128) {
              toast("Channel must be between 1 and 128.", true);
              i.value = i.dataset.old;
              return;
            }
            try {
              await api("admin/cameras/" + i.dataset.cc, "PATCH", { channel: value });
              i.dataset.old = value;
              toast("Recorder channel updated.");
            } catch (e) {
              i.value = i.dataset.old;
              toast(e.message, true);
            }
          }),
      );
      $$("[data-ce]").forEach(
        (i) =>
          (i.onchange = async () => {
            try {
              await api("admin/cameras/" + i.dataset.ce, "PATCH", { enabled: i.checked });
              toast(i.checked ? "Camera is visible." : "Camera is hidden.");
            } catch (e) {
              toast(e.message, true);
            }
          }),
      );
      $$("[data-loc]").forEach(
        (i) =>
          (i.onchange = async () => {
            const cam = o.cameras.find((c) => c.id == i.dataset.loc);
            try {
              let id = i.value;
              if (id === "__new") {
                const v = await ask({
                  title: "Add new location",
                  text: "This camera will be moved to the new location. You can choose its area afterwards.",
                  fields: [{ label: "Location name" }],
                  ok: "Add and move",
                });
                if (!v || !v[0].trim()) {
                  i.value = cam.loc_id;
                  return;
                }
                id = (await api("admin/locations", "POST", { name: v[0].trim() })).id;
              }
              await api(`admin/cameras/${i.dataset.loc}`, "PATCH", { location_id: +id });
              toast("Camera location updated. Now choose its area.");
              adminView();
            } catch (e) {
              toast(e.message, true);
              adminView();
            }
          }),
      );
      $$("[data-area]").forEach(
        (i) =>
          (i.onchange = async () => {
            const cam = o.cameras.find((c) => c.id == i.dataset.area);
            try {
              let id = i.value,
                isNew = false;
              if (id === "__new") {
                const where = (o.locations.find((l) => l.id == cam.loc_id) || {}).name || "this location";
                const v = await ask({
                  title: "Add new area",
                  text: `The area will be created in ${where} and this camera will be placed in it.`,
                  fields: [{ label: "Area name" }],
                  ok: "Add and assign",
                });
                if (!v || !v[0].trim()) {
                  i.value = cam.area_id || "";
                  return;
                }
                id = (await api("admin/areas", "POST", { location_id: cam.loc_id, name: v[0].trim() })).id;
                isNew = true;
              }
              await api(`admin/cameras/${i.dataset.area}`, "PATCH", { area_id: id ? +id : null });
              toast("Camera area updated.");
              if (isNew) adminView();
            } catch (e) {
              toast(e.message, true);
              adminView();
            }
          }),
      );
      $$("[data-addcam]").forEach(
        (b) =>
          (b.onclick = async () => {
            const v = await ask({
              title: "Add camera",
              text: "Add a camera entry to this recorder. Channel numbers must be unique on the NVR.",
              fields: [
                { label: "Camera name", value: `Camera ${b.dataset.next}` },
                { label: "Recorder channel", type: "number", value: b.dataset.next },
              ],
              ok: "Add camera",
            });
            if (v)
              run(
                () => api("admin/cameras", "POST", { nvr_id: +b.dataset.addcam, name: v[0], channel: +v[1] }),
                "Camera added.",
              );
          }),
      );
      $$("[data-dc]").forEach(
        (b) =>
          (b.onclick = async () => {
            const confirm = await confirmDelete(
              `Delete ${b.dataset.n}?`,
              "This removes the camera entry from the dashboard. It does not change the recorder.",
            );
            if (confirm)
              run(() => api(`admin/cameras/${b.dataset.dc}`, "DELETE", confirm), "Camera deleted.");
          }),
      );
    }
    if (adminTab === "bulk") {
      const rules = await api("admin/bulk/rules");
      let prev = null;
      const statusTxt = {
        ok: "Ready",
        auth: "Wrong login",
        unreachable: "Not reachable",
        duplicate: "Already added",
        invalid: "Check row",
        error: "Problem",
        needs_location: "Needs location",
        empty: "No cameras",
      };
      const draw = () => {
        P_.innerHTML = `<div class="panel"><h2>1. Upload your NVR list</h2><p class="mu">One Excel or CSV file with many NVRs. The dashboard logs in to each one once, finds its cameras and places them using your keyword rules.</p>
      <div class="bulkcols"><b>File columns (first row = column names)</b>
      <table class="tbl"><thead><tr><th>Column</th><th>Needed?</th><th>Example / if empty</th></tr>
</thead><tbody>
      <tr><td><b>IP</b></td><td><span class="chip">Required</span></td><td>10.20.1.15</td></tr>
      <tr><td><b>Username</b></td><td><span class="chip">Required</span></td><td>view-only login of the NVR</td></tr>
      <tr><td><b>Password</b></td><td><span class="chip">Required</span></td><td>NVR password (stored encrypted)</td></tr>
      <tr><td>NVR name</td><td>Optional</td><td>If empty: "NVR &lt;IP&gt;"</td></tr>
      <tr><td>Brand</td><td>Optional</td><td>CP Plus / Hikvision / Dahua / Other. If empty: the brand chosen below</td></tr>
      <tr><td>RTSP port</td><td>Optional</td><td>If empty: 554</td></tr>
      <tr><td>Web port</td><td>Optional</td><td>If empty: 80</td></tr>
      <tr><td>Default location</td><td>Optional</td><td>If empty: keyword rules, then the default location below</td></tr>
      <tr><td>Type</td><td>Optional</td><td>NVR or Camera. If empty: NVR</td></tr>
</tbody></table>
      <p class="mu">Excel: put NVRs on a sheet named <b>NVRs</b>. Optional sheet <b>Rules</b> = Keyword | Location | Area. Max 200 rows. Rows with password "change-me" are ignored.</p>
</div>
      <div class="row"><a class="btn" href="/api/admin/bulk/template.xlsx" download>Excel template</a><a class="btn" href="/api/admin/bulk/template.csv" download>CSV template</a></div>
      <div class="row" style="margin-top:12px"><div class="field"><label for="bf">File (.xlsx or .csv)</label><input id="bf" type="file" accept=".xlsx,.xlsm,.csv,.txt"></div>
      <div class="field"><label for="bv">Brand if a row has none</label><select id="bv"><option value="cpplus">CP Plus</option>
<option value="hikvision">Hikvision</option><option value="dahua">Dahua</option>
<option value="generic">Other</option></select></div>
      <div class="field"><label for="bl">Default location (optional)</label><input id="bl" list="bll" placeholder="If no keyword matches"><datalist id="bll">${o.locations.map((l) => `<option value="${esc(l.name)}">`).join("")}</datalist></div></div>
      <label class="sw"><input type="checkbox" id="bg" checked> Guess areas from camera names (Gate, OPD, Basement...)</label>
      <div class="row" style="margin-top:12px"><button class="btn primary" id="bgo">Read file and find cameras</button></div>
</div>
      <div class="panel"><h2>Keyword rules</h2><p class="mu">If a camera name contains the keyword, it goes to that location/area. Example: O.B. = Old Block-A. Missing locations and areas are created automatically.</p>
      <div class="list" id="brl">${rules.map((r) => `<div class="item"><div class="main"><b>${esc(r.keyword)}</b><span class="dim">${esc(r.location || "-")} / ${esc(r.area || "-")}</span></div><div class="act"><button class="btn sm" data-br="${r.id}">Remove</button></div></div>`).join("") || '<p class="mu">No rules yet.</p>'}</div>
      <form id="bfr" class="row" autocomplete="off" style="margin-top:12px"><div class="field"><label for="bk">Keyword</label><input id="bk" placeholder="O.B." required></div>
<div class="field"><label for="bkl">Location</label><input id="bkl" placeholder="Old Block-A"></div>
<div class="field"><label for="bka">Area (optional)</label><input id="bka"></div>
<button class="btn">Save rule</button></form></div>
      <div id="bres"></div>`;
        $$("[data-br]").forEach(
          (b) =>
            (b.onclick = () => run(() => api("admin/bulk/rules/" + b.dataset.br, "DELETE"), "Rule removed.")),
        );
        $("#bfr").onsubmit = (e) => {
          e.preventDefault();
          run(
            () =>
              api("admin/bulk/rules", "POST", {
                keyword: $("#bk").value,
                location: $("#bkl").value,
                area: $("#bka").value,
              }),
            "Rule saved.",
          );
        };
        $("#bgo").onclick = async () => {
          const f = $("#bf").files[0];
          if (!f) {
            toast("Choose a file first.", true);
            return;
          }
          const btn = $("#bgo");
          btn.disabled = true;
          btn.textContent = "Logging in to NVRs...";
          try {
            const qs = new URLSearchParams({
              filename: f.name,
              vendor: $("#bv").value,
              location: $("#bl").value,
              guess_areas: $("#bg").checked ? 1 : 0,
            });
            const r = await fetch("/api/admin/bulk/preview?" + qs, {
              method: "POST",
              credentials: "same-origin",
              body: await f.arrayBuffer(),
            });
            const j = await r.json().catch(() => ({}));
            if (!r.ok) throw new Error(j.detail || "Could not read the file.");
            prev = j;
            result();
          } catch (e) {
            toast(e.message, true);
          } finally {
            btn.disabled = false;
            btn.textContent = "Read file and find cameras";
          }
        };
        if (prev) result();
      };
      const result = () => {
        const its = prev.items,
          okc = its.filter((i) => i.status === "ok"),
          cams = okc.reduce((n, i) => n + i.cameras.length, 0);
        $("#bres").innerHTML = `<div class="panel"><h2>2. Check and add</h2>
      <p class="mu"><b>${okc.length}</b> NVR ready, <b>${cams}</b> cameras. ${its.length - okc.length ? `${its.length - okc.length} row(s) need attention (shown below).` : ""}</p>
      ${prev.new_locations.length ? `<p class="mu">New locations: <b>${prev.new_locations.map(esc).join(", ")}</b></p>` : ""}
      ${prev.new_areas.length ? `<p class="mu">New areas: <b>${prev.new_areas.map(esc).join(", ")}</b></p>` : ""}
      ${its
        .map(
          (
            i,
          ) => `<details class="panel" ${i.status === "ok" ? "" : "open"} style="margin:8px 0"><summary><label class="sw"><input type="checkbox" data-bi="${i.row}" ${i.status === "ok" ? "checked" : "disabled"}> <b>${esc(i.name)}</b> <span class="dim">${esc(i.ip)}${i.location ? " · " + esc(i.location) : ""}${i.model ? " · " + esc(i.model) : ""}</span></label> <span class="chip ${i.status === "ok" ? "" : "warn"}">${statusTxt[i.status] || i.status}${i.status === "ok" ? " · " + i.cameras.length + " cameras" : ""}</span></summary>
      ${i.message ? `<p class="mu">${esc(i.message)}</p>` : ""}
      ${i.cameras.length ? `<table class="tbl"><thead><tr><th>Ch</th><th>Camera</th><th>Location</th><th>Area</th></tr>
</thead><tbody>${i.cameras.map((c) => `<tr><td>${c.channel}</td><td>${esc(c.name)}</td><td>${esc(c.location)}${c.new_location ? ' <span class="chip">new</span>' : ""}</td><td>${esc(c.area || "-")}${c.new_area ? ' <span class="chip">new</span>' : ""}</td></tr>`).join("")}</tbody></table>` : ""}</details>`,
        )
        .join("")}
      <div class="row"><button class="btn primary" id="bok" ${okc.length ? "" : "disabled"}>Add selected to dashboard</button></div></div>`;
        $("#bok").onclick = async () => {
          const rows = $$("[data-bi]")
            .filter((x) => x.checked)
            .map((x) => +x.dataset.bi);
          if (!rows.length) {
            toast("Select at least one NVR.", true);
            return;
          }
          try {
            const k = await api("admin/bulk/commit", "POST", { token: prev.token, rows });
            prev = null;
            toast(
              `Added ${k.nvrs} NVR, ${k.cameras} cameras. New locations: ${k.new_locations.length}, new areas: ${k.new_areas.length}.`,
            );
            adminView();
          } catch (e) {
            toast(e.message, true);
          }
        };
      };
      draw();
    }
    if (adminTab === "people") {
      P_.innerHTML = `<div class="panel"><h2>Add a person</h2><p class="mu">Only people you add here can sign in.</p>
    <form id="fu" class="form"><div class="field"><label for="uu">Name / username</label><input id="uu" placeholder="For example: Asha Sharma" autocomplete="off" autocapitalize="words" required minlength="3"><small>Use their name to sign in; assign their access level below.</small></div>
<div class="field"><label for="up">Password</label><input id="up" type="password" autocomplete="new-password" required minlength="8"><small>At least 8 characters.</small></div>
    <div class="field"><label for="ur">What can they do?</label><select id="ur"><option value="admin">Admin - full system access</option>
<option value="manager">Manager - manage User access, logs and approvals</option>
<option value="it_support">IT Support - view cameras and approve recordings</option>
<option value="office">Office (TV view) - fixed camera grid picked by IT Support</option>
<option value="user" selected>User - watch permitted cameras</option></select></div>
    <div class="field"><label for="ua">Which locations?</label><select id="ua"><option value="1">All locations</option>
<option value="0">Only the ones I pick</option></select></div>
    <div class="field full" id="uls" hidden><label>Pick locations</label><div class="checks">${o.locations.map((l) => `<label><input type="checkbox" value="${l.id}">${esc(l.name)}</label>`).join("") || '<span class="dim">Add a location first.</span>'}</div></div>
    <div class="field" id="viewer-area-control"><label for="uaa">Camera area access</label><select id="uaa"><option value="all">All areas in allowed locations</option>
<option value="selected">Only selected areas</option></select><small>Area limits apply to User and IT Support accounts.</small></div>
    <div class="field full" id="uasel" hidden><label>Choose allowed areas</label><p class="dim">Cameras without an area assignment will not be visible to this person.</p>
<div class="checks area-access-checks"></div></div>
    <div class="full"><button class="btn primary">${ic("plus")}Add person</button></div></form></div>
    <div class="panel"><h2>People who can sign in</h2>
<div class="list">${o.users
      .map((u) => {
        const locations = u.all_locations
          ? "all locations"
          : u.location_ids
              .map((i) => (o.locations.find((l) => l.id == i) || {}).name)
              .filter(Boolean)
              .join(", ") || "no locations";
        const areas = u.all_areas
          ? "all areas"
          : (u.area_ids || [])
              .map((i) => {
                const a = o.areas.find((x) => x.id == i);
                return a ? (u.all_locations ? `${a.location} · ${a.name}` : a.name) : "";
              })
              .filter(Boolean)
              .join(", ") || "no areas";
        return `<div class="item"><div class="main"><b>${esc(u.username)}</b><span class="dim">${u.role === "admin" ? "Admin · all locations" : u.role === "manager" ? "Manager · can manage User access" : `${roleTitle(u.role)} · ${locations}${u.all_areas ? "" : ` · allowed areas: ${areas}`}`}</span></div>
    <div class="acts">${u.disabled ? '<span class="pill off">Blocked</span>' : ""}${u.role === "office" ? `<button class="btn sm" data-ov="${esc(u.username)}">Configure TV view</button>` : ""}<button class="btn sm" data-eu="${u.id}">Edit access</button><button class="btn sm" data-du="${u.id}" data-d="${u.disabled ? 0 : 1}">${u.disabled ? "Allow sign in" : "Block"}</button><button class="btn sm danger" data-dp="${u.id}" data-n="${esc(u.username)}">${ic("trash")}Delete</button></div></div>`;
      })
      .join("")}</div></div>`;
      const drawAreaChecks = () => {
        const checked = new Set($$("#uasel input:checked").map((x) => +x.value)),
          locIds =
            $("#ua").value === "1"
              ? o.locations.map((l) => l.id)
              : $$("#uls input:checked").map((x) => +x.value),
          areas = o.areas.filter((a) => locIds.includes(+a.location_id));
        $("#uasel .area-access-checks").innerHTML = areas.length
          ? areas
              .map(
                (a) =>
                  `<label><input type="checkbox" value="${a.id}" ${checked.has(+a.id) ? "checked" : ""}><span>${esc(a.location)} · ${esc(a.name)}</span></label>`,
              )
              .join("")
          : '<span class="dim">No areas found in the selected locations. Add areas in Manage first.</span>';
      };
      const syncAreaControls = () => {
        const scoped = ["user", "it_support"].includes($("#ur").value);
        $("#viewer-area-control").hidden = !scoped;
        $("#uasel").hidden = !scoped || $("#uaa").value !== "selected";
        drawAreaChecks();
      };
      $("#ua").onchange = (e) => {
        $("#uls").hidden = e.target.value === "1";
        drawAreaChecks();
      };
      $$("#uls input").forEach((x) => (x.onchange = drawAreaChecks));
      $("#ur").onchange = syncAreaControls;
      $("#uaa").onchange = syncAreaControls;
      syncAreaControls();
      $("#fu").onsubmit = (e) => {
        e.preventDefault();
        const sel = e.target.querySelector("#ua").value === "0";
        const ids = $$("#uls input:checked").map((x) => +x.value),
          role = $("#ur").value,
          allAreas = !["user", "it_support"].includes(role) || $("#uaa").value === "all",
          areaIds = $$("#uasel input:checked").map((x) => +x.value);
        if (sel && !ids.length) {
          toast("Pick at least one location.", true);
          return;
        }
        if (["user", "it_support"].includes(role) && !allAreas && !areaIds.length) {
          toast("Choose at least one allowed area.", true);
          return;
        }
        run(
          () =>
            api("admin/users", "POST", {
              username: $("#uu").value.trim(),
              password: $("#up").value,
              role,
              all_locations: !sel,
              location_ids: ids,
              all_areas: allAreas,
              area_ids: areaIds,
            }),
          "Person added.",
        );
      };
      $$("[data-eu]").forEach(
        (b) =>
          (b.onclick = async () => {
            const u = o.users.find((x) => x.id == b.dataset.eu);
            if (!u) return;
            const areaOptions = o.areas.map((x) => [x.id, `${x.location} · ${x.name}`]),
              areaLocationMap = Object.fromEntries(o.areas.map((x) => [x.id, x.location_id]));
            const v = await ask({
              title: `Edit ${u.username}`,
              text: "Update this account’s role, location and area access. Area limits apply to User and IT Support accounts. Leave the optional password blank to keep the current password.",
              className: "access-dialog",
              fields: [
                {
                  label: "Role",
                  type: "select",
                  layout: "half",
                  value: u.role,
                  options:
                    u.id === me.id
                      ? [["admin", "Admin"]]
                      : [
                          ["admin", "Admin"],
                          ["manager", "Manager"],
                          ["it_support", "IT Support"],
                          ["office", "Office (TV view)"],
                          ["user", "User"],
                        ],
                },
                {
                  label: "Location access",
                  type: "select",
                  layout: "half",
                  value: u.all_locations ? "1" : "0",
                  options: [
                    ["1", "All locations"],
                    ["0", "Selected locations"],
                  ],
                },
                {
                  label: "Allowed locations",
                  type: "checkgroup",
                  layout: "full",
                  value: u.location_ids,
                  options: o.locations.map((l) => [l.id, l.name]),
                  optional: true,
                },
                {
                  label: "Camera area access",
                  type: "select",
                  layout: "half",
                  value: u.all_areas ? "all" : "selected",
                  options: [
                    ["all", "All areas in allowed locations"],
                    ["selected", "Only selected areas"],
                  ],
                },
                {
                  label: "Allowed areas",
                  type: "checkgroup",
                  layout: "full",
                  value: u.area_ids || [],
                  options: areaOptions,
                  optional: true,
                  locationMap: areaLocationMap,
                  locationScopeIndex: 1,
                  locationIdsIndex: 2,
                },
                { label: "Reset password (optional)", type: "password", layout: "half", optional: true },
              ],
              ok: "Save access",
            });
            if (!v) return;
            const locationIds = v[2].map(Number),
              areaIds = v[4].map(Number),
              restricted = ["user", "it_support"].includes(v[0]) && v[3] === "selected";
            if (v[1] === "0" && !locationIds.length) {
              toast("Select at least one location.", true);
              return;
            }
            if (restricted && !areaIds.length) {
              toast("Select at least one allowed area.", true);
              return;
            }
            if (
              restricted &&
              v[1] === "0" &&
              areaIds.some((id) => {
                const a = o.areas.find((x) => x.id == id);
                return !a || !locationIds.includes(+a.location_id);
              })
            ) {
              toast("Each allowed area must belong to a selected location.", true);
              return;
            }
            run(
              () =>
                api(`admin/users/${u.id}`, "PATCH", {
                  role: v[0],
                  all_locations: v[1] === "1",
                  location_ids: locationIds,
                  all_areas: !restricted,
                  area_ids: areaIds,
                  password: v[5] || undefined,
                }),
              "User access updated.",
            );
          }),
      );
      $$("[data-du]").forEach(
        (b) =>
          (b.onclick = () =>
            run(
              () => api(`admin/users/${b.dataset.du}?disabled=${b.dataset.d == 1}`, "PATCH"),
              b.dataset.d == 1 ? "Person blocked." : "Person can sign in again.",
            )),
      );
      $$("[data-ov]").forEach(
        (b) =>
          (b.onclick = async () => {
            const username = b.dataset.ov;
            let d;
            try {
              d = await api(`office-view/${encodeURIComponent(username)}`);
            } catch (e) {
              toast(e.message, true);
              return;
            }
            const v = await ask({
              title: `TV view for ${username}`,
              text: "Pick the cameras this TV should show (max 24), from any location or NVR. The TV grid auto-sizes to however many are picked.",
              className: "tv-view-dialog",
              fields: [
                {
                  label: "Cameras",
                  type: "checkgroup",
                  layout: "full",
                  split: true,
                  value: d.assigned,
                  options: d.cameras.map((c) => [c.id, c.name, `${c.location} · ${c.nvr}`]),
                  optional: true,
                },
              ],
              ok: "Save TV view",
            });
            if (!v) return;
            const checked = new Set(v[0].map(Number));
            const cameraIds = d.cameras.map((c) => c.id).filter((id) => checked.has(id));
            if (cameraIds.length > 24) {
              toast("Pick at most 24 cameras for one TV view.", true);
              return;
            }
            run(
              () => api(`office-view/${encodeURIComponent(username)}`, "PUT", { camera_ids: cameraIds }),
              "TV view saved.",
            );
          }),
      );
      $$("[data-dp]").forEach(
        (b) =>
          (b.onclick = async () => {
            const confirm = await confirmDelete(
              `Delete ${b.dataset.n}?`,
              "Their account is removed for good - they'll no longer be able to sign in. This cannot be undone.",
            );
            if (confirm) run(() => api("admin/users/" + b.dataset.dp, "DELETE", confirm), "Account deleted.");
          }),
      );
    }
  }

  /* ---------- logs ---------- */
  /* password-reset requests (shown on the Requests page for admin / manager / IT Support) */
  async function pwRequestsPanel(m) {
    let rows = [];
    try {
      rows = await api("password-requests");
    } catch {
      return;
    }
    const old = $("#pw-req-panel");
    if (old) old.remove();
    const when = (t) => new Date(t * 1000).toLocaleString(),
      pend = rows.filter((x) => x.status === "pending"),
      done = rows.filter((x) => x.status !== "pending" && !x.hidden).slice(0, 8);
    const lab = { approved: "Approved", declined: "Declined", done: "Password changed", expired: "Expired" };
    const html = `<section class="panel" id="pw-req-panel"><div class="request-queue-head"><div><h2>Password reset requests</h2>
<p class="mu">Users who forgot their password. Approve to let them set a new one on the login page. Everything is written in the logs.</p>
</div><span class="request-count">${pend.length} pending</span></div>
  ${pend.length ? pend.map((x) => `<div class="item"><div class="main"><b>${esc(x.username)}</b> <span class="dim">${esc(x.role)} · ${when(x.created_ts)}</span><span class="dim">Reason: ${esc(x.reason)}</span></div><div class="act"><button class="btn primary sm" data-pw-id="${x.id}" data-pw-st="approved">Approve</button> <button class="btn danger sm" data-pw-id="${x.id}" data-pw-st="declined">Decline</button></div></div>`).join("") : '<p class="mu">No password requests waiting.</p>'}
  ${done.length ? `<details style="margin-top:10px"><summary class="mu">Recent decisions</summary>${done.map((x) => `<div class="item"><div class="main"><b>${esc(x.username)}</b> <span class="dim">${lab[x.status] || esc(x.status)}${x.decided_by ? " by " + esc(x.decided_by) + " (" + esc(x.decided_role) + ")" : ""}${x.decision_reason ? " · " + esc(x.decision_reason) : ""}</span></div></div>`).join("")}</details>` : ""}</section>`;
    m.querySelector(".head").insertAdjacentHTML("afterend", html);
    $$("[data-pw-id]", m).forEach(
      (b) =>
        (b.onclick = async () => {
          const ok = b.dataset.pwSt === "approved";
          try {
            let reason = "";
            if (!ok) {
              reason = await askReason({
                title: "Decline password request",
                text: "The user will see this reason on the login page.",
                label: "Reason for declining",
                ok: "Decline request",
                danger: 1,
              });
              if (reason === null) return;
            }
            await api(`password-requests/${b.dataset.pwId}/decision`, "POST", {
              status: b.dataset.pwSt,
              reason,
            });
            toast(ok ? "Approved. The user can set a new password now." : "Request declined.");
            checkReviewPending(true);
            pwRequestsPanel(m);
          } catch (e) {
            toast(e.message, true);
          }
        }),
    );
  }
  /* sign-up requests (shown on the Requests page for admin / manager / IT Support) */
  async function signupRequestsPanel(m) {
    let rows = [];
    try {
      rows = await api("signup-requests");
    } catch {
      return;
    }
    const old = $("#su-req-panel");
    if (old) old.remove();
    const when = (t) => new Date(t * 1000).toLocaleString(),
      pend = rows.filter((x) => x.status === "pending"),
      done = rows.filter((x) => x.status !== "pending" && !x.hidden).slice(0, 8);
    const roleLabel = { admin: "Admin", manager: "Manager", it_support: "IT Support", user: "User" };
    const html = `<section class="panel" id="su-req-panel"><div class="request-queue-head"><div><h2>Sign-up requests</h2>
<p class="mu">New people asking for a dashboard account. Approve to pick their role (location/area access is set afterwards from Manage &gt; People), or decline with a reason. Everything is written in the logs.</p>
</div><span class="request-count">${pend.length} pending</span></div>
  ${pend.length ? pend.map((x) => `<div class="item"><div class="main"><b>${esc(x.username)}</b> <span class="dim">${when(x.created_ts)}</span></div><div class="act"><button class="btn primary sm" data-su-id="${x.id}" data-su-st="approved">Approve</button> <button class="btn danger sm" data-su-id="${x.id}" data-su-st="declined">Decline</button></div></div>`).join("") : '<p class="mu">No sign-up requests waiting.</p>'}
  ${done.length ? `<details style="margin-top:10px"><summary class="mu">Recent decisions</summary>${done.map((x) => `<div class="item"><div class="main"><b>${esc(x.username)}</b> <span class="dim">${x.status === "approved" ? "Approved as " + (roleLabel[x.role] || esc(x.role)) : "Declined"}${x.decided_by ? " by " + esc(x.decided_by) : ""}${x.decision_reason ? " · " + esc(x.decision_reason) : ""}</span></div></div>`).join("")}</details>` : ""}</section>`;
    m.querySelector(".head").insertAdjacentHTML("afterend", html);
    $$("[data-su-id]", m).forEach(
      (b) =>
        (b.onclick = async () => {
          const ok = b.dataset.suSt === "approved";
          try {
            let role = "user",
              reason = "";
            if (ok) {
              const r = await ask({
                title: "Approve sign-up",
                text: "Choose the role for this new account. Location/area access can be set afterwards from Manage > People.",
                fields: [
                  {
                    label: "Role",
                    type: "select",
                    options: [
                      ["user", "User"],
                      ["it_support", "IT Support"],
                      ["manager", "Manager"],
                      ["admin", "Admin"],
                    ],
                    value: "user",
                  },
                ],
                ok: "Approve",
              });
              if (!r) return;
              role = r[0];
            } else {
              reason = await askReason({
                title: "Decline sign-up request",
                text: "The person will see this reason on the login page.",
                label: "Reason for declining",
                ok: "Decline request",
                danger: 1,
              });
              if (reason === null) return;
            }
            await api(`signup-requests/${b.dataset.suId}/decision`, "POST", {
              status: b.dataset.suSt,
              role,
              reason,
            });
            toast(ok ? "Approved. The account was created." : "Request declined.");
            checkReviewPending(true);
            signupRequestsPanel(m);
          } catch (e) {
            toast(e.message, true);
          }
        }),
    );
  }
  async function clearReviewed(reload) {
    const ok = await ask({
      title: "Clear completed requests?",
      text: "Decided requests leave this list. Pending ones stay. The logs keep the full record.",
      ok: "Clear",
    });
    if (!ok) return;
    try {
      await api("requests/clear", "POST", { scope: "review" });
      toast("Cleared. Pending requests stay.");
      reload();
    } catch (e) {
      toast(e.message, true);
    }
  }
  async function recordingRequestsView() {
    const m = $("#main"),
      items = (await api("recording-requests")).filter((x) => !x.hidden_review),
      pending = items.filter((x) => x.status === "pending").length;
    const date = (ts) => new Date(ts * 1000).toLocaleString();
    m.innerHTML = `<div class="page"><div class="head"><h1>Recording requests</h1><p class="lead">Admins, managers and IT Support can review camera playback and clip export requests. Each action needs its own approval.</p>
</div><section class="panel request-queue-panel"><div class="request-queue-head"><div><h2>Awaiting review</h2>
<p class="mu">Approvals are limited to the requested camera and time window. You cannot approve your own request.</p>
</div><div class="request-queue-tools"><span class="request-count">${pending} pending</span>${items.some((x) => x.status !== "pending") ? '<button type="button" class="btn sm" data-clear-review>Clear completed</button>' : ""}</div></div>${items.length ? `<div class="request-table-wrap"><table class="request-table"><thead><tr><th>Requested</th><th>Requested by</th><th>Camera</th><th>Location / area</th><th>Requested time</th><th>Action</th><th>Reason</th><th>Status</th><th>Review</th></tr>
</thead><tbody>${items.map((x) => `<tr><td>${date(x.requested_ts)}</td><td><b>${esc(x.requester)}</b></td><td><b>${esc(x.camera_name)}</b></td><td>${esc(x.location)}${x.area ? `<small>${esc(x.area)}</small>` : ""}</td><td>${date(x.start_ts)}<small>to ${date(x.end_ts)}</small></td><td><span class="request-kind ${x.kind}">${x.kind === "view" ? "Playback" : "Download"}</span></td><td class="request-reason">${x.reason ? esc(x.reason) : "<small>-</small>"}</td><td><span class="request-status ${x.status}">${x.status === "denied" ? "declined" : x.status}</span>${x.decided_by ? `<small>by ${esc(x.decided_by)}</small>` : ""}${x.used_ts ? "<small>Used (done)</small>" : ""}${x.status === "denied" && x.decision_reason ? `<small>Reason: ${esc(x.decision_reason)}</small>` : ""}</td><td>${x.status === "pending" ? (x.requester === me.username && me.role !== "admin" ? "<small>You cannot approve your own request.</small>" : `<div class="request-review"><button class="btn sm primary" data-request-decision="approved" data-request-id="${x.id}">Approve</button><button class="btn sm danger" data-request-decision="denied" data-request-id="${x.id}">Decline</button></div>`) : "—"}</td></tr>`).join("")}</tbody></table></div>` : '<div class="request-empty"><h3>No recording requests yet</h3><p>When a user asks to review or export footage, the request will appear here.</p></div>'}</section></div>`;
    await pwRequestsPanel(m);
    await signupRequestsPanel(m);
    const cr = $("[data-clear-review]");
    if (cr) cr.onclick = () => clearReviewed(recordingRequestsView);
    $$("[data-request-decision]").forEach(
      (button) =>
        (button.onclick = async () => {
          const approve = button.dataset.requestDecision === "approved";
          try {
            let reason = "";
            if (!approve) {
              reason = await askReason({
                title: "Decline this request",
                text: "The person who asked will see this reason.",
                label: "Reason for declining",
                ok: "Decline request",
                danger: 1,
              });
              if (reason === null) return;
            }
            await api(`recording-requests/${button.dataset.requestId}/decision`, "POST", {
              status: button.dataset.requestDecision,
              reason,
            });
            toast(approve ? "Recording request approved." : "Recording request declined.");
            checkReviewPending(true);
            recordingRequestsView();
          } catch (error) {
            toast(error.message, true);
          }
        }),
    );
  }

  const ACT = {
    login: "Signed in",
    clear_requests: "Cleared finished requests",
    logout: "Signed out",
    login_failed: "Sign-in failed",
    view_camera: "Viewed camera",
    view_location: "Viewed location",
    recording_request: "Requested a recording",
    approve_recording_request: "Approved recording request",
    deny_recording_request: "Declined recording request",
    recording_playback_unavailable: "Playback unavailable",
    recording_export_unavailable: "Export unavailable",
    add_location: "Created location",
    edit_location: "Updated location",
    delete_location: "Deleted location",
    delete_denied: "Deletion confirmation failed",
    clear_audit: "Cleared logs",
    clear_audit_denied: "Log clear denied",
    add_area: "Created area",
    edit_area: "Updated area",
    delete_area: "Deleted area",
    add_nvr: "Added NVR",
    bulk_import: "Bulk import",
    pw_reset_request: "Password reset requested",
    approve_pw_reset: "Password reset approved",
    deny_pw_reset: "Password reset declined",
    pw_reset_done: "Password changed after approval",
    password_reset: "Password reset (forgot password)",
    pw_reset_failed: "Password reset failed",
    bulk_preview: "Bulk import preview",
    bulk_rule: "Keyword rule changed",
    discover_nvr: "Searched for cameras",
    sync_nvr: "Refreshed cameras",
    edit_nvr: "Updated NVR settings",
    delete_nvr: "Deleted NVR",
    update_nvr_creds: "Updated NVR login",
    update_nvr_network: "Updated NVR address",
    add_camera: "Added camera",
    edit_camera: "Updated camera",
    delete_camera: "Deleted camera",
    add_user: "Created user",
    edit_user: "Updated user access",
    disable_user: "Blocked user",
    enable_user: "Restored user access",
    password_changed: "Changed password",
  };
  async function clearAuditDialog(selectedIds = null) {
    if (!["admin", "manager"].includes(me.role)) {
      toast("You are not authorized to clear logs.", true);
      return;
    }
    const selecting = Array.isArray(selectedIds),
      selectedCount = selecting ? selectedIds.length : 0;
    if (selecting && !selectedCount) {
      toast("Select at least one log entry first.", true);
      return;
    }
    const overlay = document.createElement("div");
    overlay.className = "ovl";
    overlay.innerHTML = `<form class="dlg clear-audit-dialog" role="dialog" aria-modal="true" aria-labelledby="clear-audit-title" autocomplete="off">
    <div class="clear-audit-heading"><span class="clear-audit-icon">${ic("trash")}</span><div><h2 id="clear-audit-title">${selecting ? "Delete selected logs" : "Clear logs"}</h2><p class="mu">${selecting ? `${selectedCount} selected entr${selectedCount === 1 ? "y" : "ies"} will be removed. Verify your password to continue.` : "Choose which entries to remove, then verify your password."}</p></div></div>
    <div class="field" ${selecting ? "hidden" : ""}><label for="clear-mode">Time range</label><select id="clear-mode"><option value="last_24_hours">Last 24 hours</option>
<option value="last_hour">Last hour</option><option value="last_7_days">Last 7 days</option>
<option value="last_30_days">Last 30 days</option><option value="duration">Custom duration</option>
<option value="range">Custom date and time</option><option value="all">All time</option>
</select></div>
    <p class="clear-range-note" id="clear-preset-note" ${selecting ? "hidden" : ""}>This removes logs recorded in the selected recent time range.</p>
    <div class="clear-duration-grid" id="clear-duration" hidden><div class="field"><label for="clear-days">Days</label><input id="clear-days" type="number" min="0" max="36500" value="0" inputmode="numeric"></div>
<div class="field"><label for="clear-hours">Hours</label><input id="clear-hours" type="number" min="0" max="23" value="0" inputmode="numeric"></div>
<div class="field"><label for="clear-minutes">Minutes</label><input id="clear-minutes" type="number" min="0" max="59" value="0" inputmode="numeric"></div>
</div>
    <div class="clear-range-grid" id="clear-range" hidden><div class="field"><label for="clear-start">From</label><input id="clear-start" type="datetime-local"></div>
<div class="field"><label for="clear-end">To</label><input id="clear-end" type="datetime-local"></div>
</div>
    <p class="clear-all-note" id="clear-all-note" ${selecting ? "hidden" : ""}>This removes every existing log entry. A new record of this clear action will remain.</p>
<p class="clear-selected-note" ${selecting ? "" : "hidden"}>Only the checked rows will be removed. Other logs will stay in place.</p>
    <div class="field"><label for="clear-password">Your current password</label><input id="clear-password" type="password" autocomplete="current-password" required><span class="caps-warning" role="status" aria-live="polite" hidden>Caps Lock is on</span></div>
    <label class="clear-confirm"><input id="clear-confirm-check" type="checkbox" required><span>I understand this cannot be undone. A record of this action will remain in Logs.</span></label>
    <p class="clear-audit-error" id="clear-audit-error" role="alert" hidden></p>
    <div class="acts"><button type="button" class="btn" data-clear-cancel>Cancel</button><button class="btn danger" type="submit">${ic("trash")}${selecting ? "Delete selected" : "Clear logs"}</button></div>
  </form>`;
    const close = () => overlay.remove(),
      mode = $("#clear-mode", overlay),
      duration = $("#clear-duration", overlay),
      range = $("#clear-range", overlay),
      presetNote = $("#clear-preset-note", overlay),
      allNote = $("#clear-all-note", overlay),
      error = $("#clear-audit-error", overlay),
      password = $("#clear-password", overlay);
    const updateMode = () => {
      duration.hidden = selecting || mode.value !== "duration";
      range.hidden = selecting || mode.value !== "range";
      presetNote.hidden = selecting || !mode.value.startsWith("last_");
      allNote.hidden = selecting || mode.value !== "all";
      $("#clear-start", overlay).required = !selecting && mode.value === "range";
      $("#clear-end", overlay).required = !selecting && mode.value === "range";
    };
    mode.onchange = updateMode;
    updateMode();
    const caps = password.closest(".field").querySelector(".caps-warning");
    let capsOn = false;
    const capsUpdate = (e) => {
      capsOn = e.getModifierState("CapsLock");
      caps.hidden = !capsOn;
    };
    password.addEventListener("keydown", capsUpdate);
    password.addEventListener("keyup", capsUpdate);
    password.addEventListener("blur", () => {
      caps.hidden = true;
    });
    password.addEventListener("focus", () => {
      caps.hidden = !capsOn;
    });
    overlay.querySelector("[data-clear-cancel]").onclick = close;
    overlay.addEventListener("mousedown", (e) => {
      if (e.target === overlay) close();
    });
    overlay.querySelector("form").onsubmit = async (e) => {
      e.preventDefault();
      error.hidden = true;
      const selectedMode = mode.value,
        payload = { password: password.value };
      let summary = "all time";
      if (selecting) {
        payload.mode = "selected";
        payload.ids = selectedIds;
        summary = `${selectedCount} selected log entr${selectedCount === 1 ? "y" : "ies"}`;
      } else if (selectedMode.startsWith("last_") || selectedMode === "duration") {
        payload.mode = "duration";
        if (selectedMode === "last_hour") {
          payload.hours = 1;
          payload.days = 0;
          payload.minutes = 0;
        } else if (selectedMode === "last_24_hours") {
          payload.hours = 24;
          payload.days = 0;
          payload.minutes = 0;
        } else if (selectedMode === "last_7_days") {
          payload.hours = 0;
          payload.days = 7;
          payload.minutes = 0;
        } else if (selectedMode === "last_30_days") {
          payload.hours = 0;
          payload.days = 30;
          payload.minutes = 0;
        } else {
          payload.days = Math.max(0, Number($("#clear-days", overlay).value) || 0);
          payload.hours = Math.max(0, Number($("#clear-hours", overlay).value) || 0);
          payload.minutes = Math.max(0, Number($("#clear-minutes", overlay).value) || 0);
        }
        const seconds = payload.days * 86400 + payload.hours * 3600 + payload.minutes * 60;
        if (seconds < 60) {
          error.textContent = "Choose at least one minute.";
          error.hidden = false;
          return;
        }
        summary = `the past ${[payload.days && `${payload.days} day${payload.days === 1 ? "" : "s"}`, payload.hours && `${payload.hours} hour${payload.hours === 1 ? "" : "s"}`, payload.minutes && `${payload.minutes} minute${payload.minutes === 1 ? "" : "s"}`].filter(Boolean).join(", ")}`;
      } else if (selectedMode === "range") {
        payload.mode = "range";
        payload.start_ts = Date.parse($("#clear-start", overlay).value) / 1000;
        payload.end_ts = Date.parse($("#clear-end", overlay).value) / 1000;
        if (
          !Number.isFinite(payload.start_ts) ||
          !Number.isFinite(payload.end_ts) ||
          payload.start_ts >= payload.end_ts ||
          payload.end_ts > Date.now() / 1000
        ) {
          error.textContent = "Choose a valid date and time range that ends now or earlier.";
          error.hidden = false;
          return;
        }
        const fmt = (ts) =>
          new Date(ts * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
        summary = `${fmt(payload.start_ts)} to ${fmt(payload.end_ts)}`;
      } else payload.mode = "all";
      const submit = $('button[type="submit"]', overlay);
      submit.disabled = true;
      submit.innerHTML = "Verifying…";
      try {
        const result = await api("admin/audit/clear", "POST", payload);
        close();
        toast(
          `Cleared ${result.deleted} entr${result.deleted === 1 ? "y" : "ies"} from ${summary}. The clear record was retained.`,
        );
        await render();
      } catch (err) {
        error.textContent = err.message;
        error.hidden = false;
        password.value = "";
        password.focus();
        submit.disabled = false;
        submit.innerHTML = `${ic("trash")}Clear logs`;
      }
    };
    document.body.appendChild(overlay);
    $("#clear-mode", overlay).focus();
  }
  async function activityView() {
    const m = $("#main");
    const r = await api("admin/audit?limit=1000");
    const choices = (items) => [...new Set(items.filter(Boolean))].sort((a, b) => a.localeCompare(b));
    const dateLabel = (x) =>
      new Date(x.ts * 1000).toLocaleDateString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
      });
    const whenChoices = choices([
      "Today",
      "Last 24 hours",
      "Last 7 days",
      "Last 30 days",
      "Last 90 days",
      ...r.map(dateLabel),
    ]);
    const filterOptions = {
      when: whenChoices,
      who: choices(r.map((x) => x.username)),
      what: choices(r.map((x) => ACT[x.action] || x.action)),
      location: choices(r.map((x) => x.location)),
    };
    const combo = (key, label, placeholder) =>
      `<div class="log-filter"><label for="filter-${key}">${label}</label><div class="log-input-wrap log-combo" data-combo="${key}" data-open="false">${ic("search")}<input id="filter-${key}" type="text" placeholder="${placeholder}" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="suggestions-${key}"><button class="combo-chevron" type="button" aria-label="Show ${label} suggestions" aria-expanded="false"></button><div class="log-suggestions" id="suggestions-${key}" role="listbox" hidden></div></div></div>`;
    m.innerHTML = `<div class="page logs-page"><div class="head"><h1>Logs</h1><p class="lead">Sign-ins, camera views and dashboard changes, newest first.</p>
</div>
  <section class="log-tools" aria-label="Filter logs"><div class="log-filters">
    ${combo("when", "When", "Any time")}${combo("who", "Who", "Anyone")}${combo("what", "What", "Any action")}${combo("location", "Location", "Any location")}
  </div><div class="log-tool-foot"><span id="log-result-count" aria-live="polite"></span><div class="log-tool-actions"><button class="btn sm ghost" id="log-clear" type="button">Clear filters</button>${["admin", "manager"].includes(me.role) ? `<button class="btn sm danger" id="log-clear-history" type="button">${ic("trash")}Clear logs</button>` : ""}</div></div></section>
  <div class="log-selection-bar" id="log-selection-bar" hidden><span id="log-selection-count" aria-live="polite"></span><button class="btn sm danger" id="log-delete-selected" type="button">${ic("trash")}Delete selected</button><button class="btn sm ghost" id="log-deselect-all" type="button">Clear selection</button></div>
  <div class="tablewrap"><table class="log-table"><thead><tr><th class="log-select-cell"><input id="log-select-page" type="checkbox" aria-label="Select all logs on this page"></th><th>When</th><th>Who</th><th>What</th><th>Location</th><th>Details</th></tr>
</thead><tbody id="log-rows"></tbody></table></div>
  <div class="log-pager"><div class="log-page-info"><strong id="log-range">0 entries</strong></div>
    <div class="log-page-nav"><button class="btn sm" id="log-prev" type="button">← Previous</button><span>Page <b id="log-page-current">1</b> of <b id="log-page-total">1</b></span><button class="btn sm" id="log-next" type="button">Next →</button></div>
    <form class="log-page-jump" id="log-jump"><label for="log-page-input">Go to page</label><input id="log-page-input" type="number" min="1" value="1" aria-label="Page number"><button class="btn sm primary">Go</button></form>
    <label class="log-page-size" for="log-page-size">Rows per page<select id="log-page-size"><option value="auto">Auto fit</option>
<option value="10">10</option><option value="25">25</option><option value="50">50</option>
</select></label>
  </div></div>`;
    const filters = ["when", "who", "what", "location"].map((k) => $("#filter-" + k));
    let page = 1,
      pageSize = "auto";
    const selectedIds = new Set();
    let visibleIds = [];
    const getFiltered = () => {
      const [when, who, what, location] = filters.map((i) => i.value.trim().toLowerCase());
      const now = Date.now() / 1000;
      return r.filter((x) => {
        const age = Math.max(0, now - x.ts),
          date = dateLabel(x).toLowerCase(),
          relative = ago(x.ts).toLowerCase();
        let timeMatch = true;
        if (when === "today") {
          const d = new Date(x.ts * 1000),
            n = new Date();
          timeMatch =
            d.getFullYear() === n.getFullYear() &&
            d.getMonth() === n.getMonth() &&
            d.getDate() === n.getDate();
        } else if (when === "last 24 hours") timeMatch = age <= 86400;
        else if (when === "last 7 days") timeMatch = age <= 7 * 86400;
        else if (when === "last 30 days") timeMatch = age <= 30 * 86400;
        else if (when === "last 90 days") timeMatch = age <= 90 * 86400;
        else if (when) timeMatch = date.includes(when) || relative.includes(when);
        return (
          timeMatch &&
          (!who ||
            String(x.username || "")
              .toLowerCase()
              .includes(who)) &&
          (!what || (ACT[x.action] || x.action).toLowerCase().includes(what)) &&
          (!location ||
            String(x.location || "")
              .toLowerCase()
              .includes(location))
        );
      });
    };
    const getPageSize = () => {
      if (pageSize !== "auto") return +pageSize;
      const table = $(".tablewrap"),
        pager = $(".log-pager"),
        head = $(".log-table thead");
      const tableTop = table.getBoundingClientRect().top + window.scrollY;
      const pagerHeight = pager.getBoundingClientRect().height,
        headHeight = head.getBoundingClientRect().height;
      const sample = [...$("#log-rows").querySelectorAll("tr:not(.log-empty)")];
      const rowHeight = sample.length
        ? sample.reduce((sum, row) => sum + row.getBoundingClientRect().height, 0) / sample.length
        : 58;
      const room = window.innerHeight - tableTop - pagerHeight - 28 - headHeight;
      return Math.max(3, Math.min(50, Math.floor(room / Math.max(48, rowHeight))));
    };
    const updateSelection = () => {
      const count = selectedIds.size,
        selectionBar = $("#log-selection-bar");
      selectionBar.hidden = !count;
      $("#log-selection-count").textContent = `${count} log entr${count === 1 ? "y" : "ies"} selected`;
      const selectPage = $("#log-select-page"),
        selectedOnPage = visibleIds.filter((id) => selectedIds.has(id)).length;
      selectPage.checked = visibleIds.length > 0 && selectedOnPage === visibleIds.length;
      selectPage.indeterminate = selectedOnPage > 0 && selectedOnPage < visibleIds.length;
      selectPage.disabled = !visibleIds.length;
      $$(".log-row-select").forEach(
        (input) =>
          (input.onchange = () => {
            const id = Number(input.dataset.logId);
            if (input.checked) selectedIds.add(id);
            else selectedIds.delete(id);
            input.closest("tr").classList.toggle("is-selected", input.checked);
            updateSelection();
          }),
      );
      selectPage.onchange = () => {
        visibleIds.forEach((id) => (selectPage.checked ? selectedIds.add(id) : selectedIds.delete(id)));
        $$(".log-row-select").forEach((input) => {
          input.checked = selectedIds.has(Number(input.dataset.logId));
          input.closest("tr").classList.toggle("is-selected", input.checked);
        });
        updateSelection();
      };
    };
    const update = () => {
      const size = getPageSize(),
        rows = getFiltered(),
        pages = Math.max(1, Math.ceil(rows.length / size));
      page = Math.min(page, pages);
      const start = rows.length ? (page - 1) * size : 0,
        end = Math.min(start + size, rows.length);
      visibleIds = rows.slice(start, end).map((x) => Number(x.id));
      $("#log-rows").innerHTML = rows.length
        ? rows
            .slice(start, end)
            .map(
              (x) =>
                `<tr class="${selectedIds.has(Number(x.id)) ? "is-selected" : ""}"><td class="log-select-cell"><input class="log-row-select" type="checkbox" data-log-id="${Number(x.id)}" aria-label="Select ${esc(x.username || "unknown user")}: ${esc(ACT[x.action] || x.action)}, ${esc(ago(x.ts))}" ${selectedIds.has(Number(x.id)) ? "checked" : ""}></td><td class="t">${ago(x.ts)}</td><td><span class="log-user">${esc(x.username || "—")}</span></td><td><span class="log-action">${esc(ACT[x.action] || x.action)}</span></td><td>${x.location ? `<span class="log-place">${esc(x.location)}</span>` : '<span class="dim">—</span>'}</td><td class="log-detail">${esc(x.detail || "—")}</td></tr>`,
            )
            .join("")
        : '<tr><td class="log-empty" colspan="6">No logs match these filters. Try a different search.</td></tr>';
      $("#log-range").textContent = rows.length ? `${start + 1}–${end} of ${rows.length}` : "0 entries";
      $("#log-page-current").textContent = page;
      $("#log-page-total").textContent = pages;
      $("#log-page-input").max = pages;
      $("#log-page-input").value = page;
      $("#log-prev").disabled = page <= 1;
      $("#log-next").disabled = page >= pages;
      $("#log-result-count").textContent = `${rows.length} of ${r.length} entries`;
      $("#log-clear").hidden = filters.every((i) => !i.value.trim());
      updateSelection();
    };
    const closeCombo = (key) => {
      const input = $("#filter-" + key),
        box = $("#suggestions-" + key),
        wrap = $(`[data-combo="${key}"]`),
        toggle = $(".combo-chevron", wrap);
      if (input && box) {
        box.hidden = true;
        input.setAttribute("aria-expanded", "false");
        toggle?.setAttribute("aria-expanded", "false");
        wrap?.setAttribute("data-open", "false");
      }
    };
    const drawCombo = (key) => {
      const input = $("#filter-" + key),
        box = $("#suggestions-" + key),
        query = input.value.trim().toLowerCase();
      const matches = filterOptions[key]
        .filter((value) => !query || value.toLowerCase().includes(query))
        .slice(0, 12);
      box.innerHTML = matches.length
        ? matches
            .map(
              (value) =>
                `<button class="log-suggestion" type="button" role="option" data-value="${esc(value)}">${esc(value)}</button>`,
            )
            .join("")
        : `<div class="log-suggestions-empty">No suggestions. Keep typing to search.</div>`;
      box.hidden = false;
      input.setAttribute("aria-expanded", "true");
      $(".combo-chevron", $(`[data-combo="${key}"]`))?.setAttribute("aria-expanded", "true");
      $(`[data-combo="${key}"]`)?.setAttribute("data-open", "true");
    };
    filters.forEach((input, index) => {
      const key = ["when", "who", "what", "location"][index],
        box = $("#suggestions-" + key);
      input.addEventListener("focus", () => drawCombo(key));
      input.addEventListener("click", () => {
        if (box.hidden) drawCombo(key);
      });
      input.addEventListener("input", () => {
        drawCombo(key);
        page = 1;
        update();
      });
      input.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
          closeCombo(key);
          return;
        }
        if (e.key === "ArrowDown") {
          if (box.hidden) drawCombo(key);
          box.querySelector(".log-suggestion")?.focus();
          e.preventDefault();
        }
        if (e.key === "Enter" && !box.hidden) {
          const option = box.querySelector(".log-suggestion");
          if (option) {
            e.preventDefault();
            option.click();
          }
        }
      });
      input.addEventListener("blur", () =>
        setTimeout(() => {
          if (!box.contains(document.activeElement)) closeCombo(key);
        }, 100),
      );
      const toggle = $(".combo-chevron", $(`[data-combo="${key}"]`));
      toggle.addEventListener("mousedown", (e) => e.preventDefault());
      toggle.addEventListener("click", () => {
        if (box.hidden) {
          input.focus({ preventScroll: true });
          drawCombo(key);
        } else closeCombo(key);
      });
      box.addEventListener("mousedown", (e) => e.preventDefault());
      box.addEventListener("click", (e) => {
        const option = e.target.closest(".log-suggestion");
        if (!option) return;
        input.value = option.dataset.value;
        closeCombo(key);
        page = 1;
        update();
        input.focus({ preventScroll: true });
      });
      box.addEventListener("keydown", (e) => {
        const options = [...box.querySelectorAll(".log-suggestion")],
          index = options.indexOf(document.activeElement);
        if (e.key === "ArrowDown") {
          options[Math.min(index + 1, options.length - 1)]?.focus();
          e.preventDefault();
        }
        if (e.key === "ArrowUp") {
          if (index <= 0) input.focus({ preventScroll: true });
          else options[index - 1]?.focus();
          e.preventDefault();
        }
        if (e.key === "Escape") {
          closeCombo(key);
          input.focus({ preventScroll: true });
        }
      });
    });
    const closeOutside = (e) => {
      if (!e.target.closest(".log-combo"))
        filters.forEach((_, index) => closeCombo(["when", "who", "what", "location"][index]));
    };
    document.addEventListener("pointerdown", closeOutside);
    cleanups.push(() => document.removeEventListener("pointerdown", closeOutside));
    const movePage = (nextPage) => {
      const x = window.scrollX,
        y = window.scrollY,
        focusId = document.activeElement?.id;
      document.activeElement?.blur();
      page = nextPage;
      update();
      const target = focusId ? $("#" + focusId) : null;
      if (target && !target.disabled) target.focus({ preventScroll: true });
      requestAnimationFrame(() => window.scrollTo(x, y));
    };
    $("#log-page-size").onchange = (e) => {
      const x = window.scrollX,
        y = window.scrollY;
      pageSize = e.target.value;
      page = 1;
      update();
      requestAnimationFrame(() => window.scrollTo(x, y));
    };
    $("#log-prev").onclick = () => movePage(Math.max(1, page - 1));
    $("#log-next").onclick = () =>
      movePage(Math.min(Math.ceil(getFiltered().length / getPageSize()), page + 1));
    $("#log-jump").onsubmit = (e) => {
      e.preventDefault();
      const max = Math.max(1, Math.ceil(getFiltered().length / getPageSize()));
      movePage(Math.max(1, Math.min(max, +$("#log-page-input").value || 1)));
    };
    $("#log-clear").onclick = () => {
      filters.forEach((i) => (i.value = ""));
      page = 1;
      update();
    };
    if ($("#log-clear-history")) $("#log-clear-history").onclick = clearAuditDialog;
    $("#log-delete-selected")?.addEventListener("click", () => clearAuditDialog([...selectedIds]));
    $("#log-deselect-all")?.addEventListener("click", () => {
      selectedIds.clear();
      update();
      $("#log-select-page")?.focus({ preventScroll: true });
    });
    const resize = () => {
      if (pageSize === "auto") update();
    };
    window.addEventListener("resize", resize);
    cleanups.push(() => window.removeEventListener("resize", resize));
    update();
  }

  /* ---------- office TV view: fixed grid picked by IT Support, double-click to full screen ---------- */
  async function officeView() {
    const m = $("#main");
    let cams;
    try {
      cams = await api("office-view");
    } catch (e) {
      return errorView(e.message);
    }
    if (!cams.length) {
      m.innerHTML = `<div class="kiosk-empty">No cameras have been set up for this view yet. Ask IT Support to add some.</div>`;
      return;
    }
    const n = cams.length;
    // pick the column count (near sqrt(n)) that keeps a short last row from looking
    // stretched: score = how much wider than normal the last row's tiles would be
    // (a lone leftover tile spanning the whole row is the worst case) + closeness to square
    function scoreCols(c) {
      const r = Math.ceil(n / c);
      const lrc = n - c * (r - 1);
      const stretch = c / lrc; // 1 = last row is full width already, no stretch
      return (stretch - 1) * 50 + Math.abs(c - r) * 2 + r * 0.1;
    }
    const ideal = Math.max(1, Math.ceil(Math.sqrt(n)));
    const loWin = Math.max(1, Math.min(n, ideal - 1));
    const hiWin = Math.max(loWin, Math.min(n, ideal + 1));
    let cols = loWin,
      bestScore = Infinity;
    for (let c = loWin; c <= hiWin; c++) {
      const s = scoreCols(c);
      if (s < bestScore) {
        bestScore = s;
        cols = c;
      }
    }
    // lay out as real rows (not one grid with column-spans): every row, including a
    // short last row, is its own flex row whose tiles split the width evenly between
    // them - so a short last row gets a few evenly-sized, slightly larger tiles
    // instead of one tile stretched across the whole row
    const rowsHtml = [];
    for (let start = 0; start < n; start += cols) {
      const rowCams = cams.slice(start, start + cols);
      rowsHtml.push(
        `<div class="kiosk-row">${rowCams
          .map(
            (c) =>
              `<button class="cam" data-ov-cam="${c.id}" aria-label="${esc(c.name)}, ${c.active ? "live" : "offline"}. Open full screen">${mediaTag(c)}
  <span class="cam-foot"><span class="cam-name">${esc(c.name)}</span><span class="pill ${c.active ? "live" : "off"}">${c.active ? "Live" : "Offline"}</span></span></button>`
          )
          .join("")}</div>`
      );
    }
    m.innerHTML = `<div class="camgrid kiosk-grid" id="ov-grid">${rowsHtml.join("")}</div>`;
    mountMedia($("#ov-grid"), "grid", "My View");
    $$("[data-ov-cam]", $("#ov-grid")).forEach((b) => {
      b.onclick = () => openOfficeFullscreen(cams.find((c) => c.id == b.dataset.ovCam));
    });
  }
  function openOfficeFullscreen(cam) {
    if (!cam) return;
    const o = document.createElement("div");
    o.className = "ovl playback-ovl";
    o.innerHTML = `<div class="playback-win" role="dialog" aria-modal="true" aria-label="${esc(cam.name)} full screen"><div class="playback-bar"><div><b>${esc(cam.name)}</b></div>
<div class="playback-btns"><button class="btn sm" type="button" data-close aria-label="Close full screen">${ic("cross")}Close</button></div></div><div class="playback-stage" id="ov-fs-stage"><button class="btn sm fs-back-btn" type="button" data-back aria-label="Back to camera grid">${ic("back")}Back</button></div></div>`;
    document.body.appendChild(o);
    $("#ov-fs-stage", o).insertAdjacentHTML("beforeend", mediaTag(cam));
    mountMedia(o, "grid", cam.name, true); // single tile in full screen -> request the main (HD) stream
    const close = () => {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      o.remove();
    };
    $("[data-close]", o).onclick = close;
    $("[data-back]", o).onclick = close;
    const onFsChange = () => {
      if (!document.fullscreenElement) {
        document.removeEventListener("fullscreenchange", onFsChange);
        close();
      }
    };
    document.addEventListener("fullscreenchange", onFsChange);
    $("#ov-fs-stage", o)
      .requestFullscreen?.()
      .catch(() => {});
  }

  /* ---------- feedback (admin-only inbox) ---------- */
  async function feedbackView() {
    const m = $("#main");
    const items = await api("admin/feedback");
    if (feedbackUnseen) {
      api("admin/feedback/mark-seen", "POST")
        .then(() => {
          feedbackUnseen = 0;
          renderFeedbackBadge();
        })
        .catch(() => {});
    }
    m.innerHTML = `<div class="page"><div class="head"><h1>Feedback</h1><p class="lead">Sent by anyone signed in - only you can see this.</p></div>
  ${
    items.length
      ? `<div class="recording-request-list" id="fb-list">${items
          .map(
            (x) =>
              `<article class="recording-request" data-fb="${x.id}"><div><b>${esc(x.username)} · ${esc(roleTitle(x.role))}</b><small>${new Date(x.ts * 1000).toLocaleString()}</small><small>${esc(x.message)}</small></div><button class="btn sm danger" data-fb-del="${x.id}">${ic("trash")}Delete</button></article>`,
          )
          .join("")}</div>`
      : `<p class="mu">No feedback yet.</p>`
  }</div>`;
    $$("[data-fb-del]").forEach(
      (b) =>
        (b.onclick = async () => {
          const v = await ask({
            title: "Delete this feedback?",
            text: "This just removes it from your inbox.",
            fields: [],
            ok: "Delete",
            danger: 1,
          });
          if (!v) return;
          try {
            await api(`admin/feedback/${b.dataset.fbDel}`, "DELETE");
            toast("Feedback deleted.");
            feedbackView();
          } catch (e) {
            toast(e.message, true);
          }
        }),
    );
  }

  async function retentionView() {
    const m = $("#main");
    const rows = await api("admin/retention-report");
    const low = rows.filter((r) => r.retention_days && r.retention_days < 7).length;
    const missing = rows.filter((r) => !r.retention_days).length;
    m.innerHTML = `<div class="page"><div class="head"><h1>Recording retention</h1><p class="lead">How many days of recordings each recorder actually keeps, and the oldest date currently available to request.</p></div>
  <div class="row" style="gap:16px;flex-wrap:wrap;margin-bottom:16px">
    <div class="stat"><b>${rows.length}</b><span>Total recorders</span></div>
    <div class="stat"><b>${low}</b><span>Low retention (&lt; 7 days)</span></div>
    <div class="stat"><b>${missing}</b><span>Retention not set</span></div>
  </div>
  <div class="row" style="margin-bottom:12px"><button class="btn primary" id="retention-export">${ic("download")}Export to Excel</button></div>
  ${
    rows.length
      ? `<div class="tablewrap"><table class="tbl"><thead><tr><th>NVR / recorder</th><th>Location</th><th>Cameras</th><th>Retention (days)</th><th>Oldest available recording</th></tr></thead><tbody>${rows
          .map(
            (r) =>
              `<tr><td>${esc(r.name)}</td><td>${esc(r.location)}</td><td>${r.cameras}</td><td>${r.retention_days ? `${r.retention_days}${r.retention_days < 7 ? ' <span class="pill warn">Low</span>' : ""}` : '<span class="pill off">Not set</span>'}</td><td>${r.oldest_available ? esc(r.oldest_available) : "-"}</td></tr>`,
          )
          .join("")}</tbody></table></div>`
      : '<p class="mu">No recorders configured yet.</p>'
  }
  <p class="dim" style="margin-top:12px">Set or change a recorder's retention from Manage &gt; NVRs (Edit). Users are stopped from requesting playback/download older than this automatically.</p>
  </div>`;
    $("#retention-export").onclick = () => {
      const a = document.createElement("a");
      a.href = "/api/admin/retention-report.xlsx";
      a.download = "";
      document.body.appendChild(a);
      a.click();
      a.remove();
    };
  }

  /* ---------- router ---------- */
  async function render() {
    cleanups.forEach((f) => f());
    cleanups = [];
    if (me === undefined) {
      A.innerHTML = skeleton(2, "Restoring your session");
      try {
        me = await api("me");
      } catch {
        me = null;
      }
    }
    if (!me) {
      return loginView();
    }
    shell();
    const p = cur(),
      m = $("#main"),
      seg = p.split("/").filter(Boolean);
    try {
      if (!seg.length) await (me.role === "office" ? officeView() : homeView());
      else if (me.role === "office") errorView("This account only shows the TV view.", "/");
      else if (seg[0] === "location" && seg[2] === "camera") await cameraView(+seg[1], +seg[3]);
      else if (seg[0] === "location") await locationView(+seg[1]);
      else if (seg[0] === "admin" && me.role === "admin") await adminView();
      else if (seg[0] === "requests" && ["admin", "manager", "it_support"].includes(me.role))
        await recordingRequestsView();
      else if ((seg[0] === "logs" || seg[0] === "activity") && ["admin", "manager"].includes(me.role))
        await activityView();
      else if ((seg[0] === "logs" || seg[0] === "activity") && ["user", "it_support"].includes(me.role))
        errorView("You are not authorized to view or clear logs.");
      else if (seg[0] === "retention" && ["admin", "manager", "it_support"].includes(me.role))
        await retentionView();
      else if (seg[0] === "feedback" && me.role === "admin") await feedbackView();
      else errorView("We could not find that page.");
    } catch (e) {
      if (me) errorView(e.message, seg[0] === "location" && seg[1] && seg[2] ? `/location/${seg[1]}` : "/");
    }
    m.focus({ preventScroll: true });
  }
  if (DEMO) {
    const b = document.createElement("div");
    b.className = "demo-bar";
    b.textContent = "Test mode · Sample data only. No real cameras are connected.";
    document.body.prepend(b);
  }
  render();
})();
