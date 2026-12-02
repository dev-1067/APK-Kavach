/* APK Kavach console. No framework: hash router + small render helpers. */
(function () {
  "use strict";

  // ------------------------------------------------------------------ helpers
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const S = { user: null, lang: "en", nav: 0, samples: [] };
  const root = $("#root");

  const ICON = {
    home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    scan: '<path d="M4 7V5a1 1 0 0 1 1-1h2M17 4h2a1 1 0 0 1 1 1v2M20 17v2a1 1 0 0 1-1 1h-2M7 20H5a1 1 0 0 1-1-1v-2"/><path d="M8 12h8"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12l6-6"/>',
    users: '<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6"/><path d="M16 4a4 4 0 0 1 0 8M22 21c0-3-2-5-4-6"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    upload: '<path d="M12 16V4M6 10l6-6 6 6"/><path d="M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
    alert: '<path d="M12 3l10 18H2z"/><path d="M12 10v4M12 18h.01"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
    check: '<path d="M5 12l5 5L20 7"/>',
    trash: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
    phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z"/>',
    send: '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',
    download: '<path d="M12 4v12M6 10l6 6 6-6M4 20h16"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z"/>',
    out: '<path d="M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4M10 17l5-5-5-5M15 12H3"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    speaker: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12"/>',
    copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>',
    menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    link: '<path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1"/><path d="M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1"/>',
    file: '<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5"/>',
  };
  const ic = (n, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[n] || ""}</svg>`;
  const KAVU = (cls = "kavu", mood = "happy") => `<svg class="${cls}" viewBox="0 0 120 120" aria-hidden="true">
    <defs><linearGradient id="kg${mood}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffd683"/><stop offset="1" stop-color="#e98a1d"/></linearGradient></defs>
    <ellipse cx="60" cy="112" rx="30" ry="5" fill="rgba(0,0,0,.12)"/>
    <path d="M60 10 98 24v30c0 26-16 44-38 52C38 98 22 80 22 54V24z" fill="url(#kg${mood})" stroke="#c46f10" stroke-width="2"/>
    <path d="M60 18 90 29v25c0 21-12 36-30 43" fill="none" stroke="rgba(255,255,255,.45)" stroke-width="4" stroke-linecap="round"/>
    <g class="blink"><ellipse cx="46" cy="54" rx="5.5" ry="7" fill="#1a2a2a"/><ellipse cx="74" cy="54" rx="5.5" ry="7" fill="#1a2a2a"/>
    <circle cx="48" cy="51" r="2" fill="#fff"/><circle cx="76" cy="51" r="2" fill="#fff"/></g>
    ${mood === "worried" ? '<path d="M48 78q12-9 24 0" stroke="#1a2a2a" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M38 42l14 4M82 42l-14 4" stroke="#1a2a2a" stroke-width="3.5" stroke-linecap="round"/>'
      : '<path d="M46 72q14 12 28 0" stroke="#1a2a2a" stroke-width="4" fill="none" stroke-linecap="round"/>'}
    <circle cx="36" cy="66" r="5" fill="#ff9f8a" opacity=".55"/><circle cx="84" cy="66" r="5" fill="#ff9f8a" opacity=".55"/></svg>`;

  // ------------------------------------------------------------------ i18n (interface labels)
  const T = {
    en: { dashboard: "Dashboard", scan: "Scan an APK", scans: "My scans", campaigns: "Scam campaigns", family: "Family circle", model: "Model & accuracy", settings: "Settings",
      protect: "Protect", community: "Community", insights: "Insights", account: "Account", hello: "Hello", files: "Files scanned", caught: "Dangerous caught",
      seen: "Campaigns you met", famP: "Family protected", what: "What to do now", why: "Why Kavach says this", facts: "App facts", listen: "Listen", signout: "Sign out",
      del: "Delete the file", warn: "Warn the sender", alertFam: "Alert your family", report: "Report to 1930" },
    hi: { dashboard: "डैशबोर्ड", scan: "APK जाँचें", scans: "मेरी जाँचें", campaigns: "धोखाधड़ी अभियान", family: "परिवार", model: "मॉडल और सटीकता", settings: "सेटिंग्स",
      protect: "सुरक्षा", community: "समुदाय", insights: "जानकारी", account: "खाता", hello: "नमस्ते", files: "जाँची गई फ़ाइलें", caught: "ख़तरनाक पकड़े",
      seen: "मिले अभियान", famP: "सुरक्षित परिवार", what: "अब क्या करें", why: "Kavach ऐसा क्यों कह रहा है", facts: "ऐप की जानकारी", listen: "सुनें", signout: "साइन आउट",
      del: "फ़ाइल हटाएँ", warn: "भेजने वाले को बताएँ", alertFam: "परिवार को सूचित करें", report: "1930 पर शिकायत" },
    mr: { dashboard: "डॅशबोर्ड", scan: "APK तपासा", scans: "माझ्या तपासण्या", campaigns: "फसवणूक मोहिमा", family: "कुटुंब", model: "मॉडेल व अचूकता", settings: "सेटिंग्ज",
      protect: "संरक्षण", community: "समुदाय", insights: "माहिती", account: "खाते", hello: "नमस्कार", files: "तपासलेल्या फाइल्स", caught: "धोकादायक पकडल्या",
      seen: "भेटलेल्या मोहिमा", famP: "सुरक्षित कुटुंब", what: "आता काय करावे", why: "Kavach असे का म्हणते", facts: "ॲपची माहिती", listen: "ऐका", signout: "साइन आउट",
      del: "फाइल हटवा", warn: "पाठवणाऱ्याला सांगा", alertFam: "कुटुंबाला कळवा", report: "1930 वर तक्रार" },
  };
  const t = (k) => (T[S.lang] && T[S.lang][k]) || T.en[k] || k;
  const VWORD = { en: { dangerous: "Dangerous", suspicious: "Suspicious", low: "Low risk" }, hi: { dangerous: "ख़तरनाक", suspicious: "संदिग्ध", low: "कम जोखिम" },
    mr: { dangerous: "धोकादायक", suspicious: "संशयास्पद", low: "कमी धोका" } };
  const vpill = (v) => `<span class="pill v-${v}" data-testid="verdict-pill"><span class="dot"></span>${esc(VWORD[S.lang][v] || v)}</span>`;
  const SAMPLE_INFO = {
    "wedding_invitation.apk": ["Wedding invitation", "Imitates the 2025 fake wedding-card APKs"], "rto_echallan.apk": ["RTO e-challan", "Imitates fake traffic-fine apps"],
    "sbi_kyc_update.apk": ["SBI YONO KYC update", "Imitates fake bank KYC apps"], "pm_kisan_status.apk": ["PM-Kisan status", "Imitates fake subsidy apps"],
    "electricity_bill.apk": ["Electricity bill update", "A borderline, data-grabbing app"], "pocket_calculator.apk": ["Pocket calculator", "A normal app, no permissions"],
    "daily_notes.apk": ["Daily notes", "A normal app, internet only"], "family_photos.apk": ["Parivar photos", "A normal gallery app"],
  };

  // ------------------------------------------------------------------ API + UI utilities
  async function api(path, opts = {}) {
    const o = { method: opts.method || "GET", headers: {}, credentials: "same-origin" };
    if (opts.json !== undefined) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(opts.json); }
    if (opts.form) o.body = opts.form;
    const r = await fetch(path, o);
    let data = null;
    try { data = await r.json(); } catch (e) { data = null; }
    if (r.status === 401 && !opts.allow401) { S.user = null; go("#/login"); throw new Error("Please sign in"); }
    if (!r.ok) { const m = (data && data.detail) || `Request failed (${r.status})`; throw new Error(typeof m === "string" ? m : "Please check the form"); }
    return data;
  }
  function toast(msg, err) {
    const el = document.createElement("div");
    el.className = "toast" + (err ? " err" : "");
    el.dataset.testid = "toast";
    el.innerHTML = (err ? ic("alert") : ic("check")) + `<span>${esc(msg)}</span>`;
    $("#toasts").appendChild(el);
    setTimeout(() => el.remove(), 3200);
  }
  function modal(title, body, foot, testid) {
    close();
    const bg = document.createElement("div");
    bg.className = "modal-bg";
    bg.innerHTML = `<div class="modal" role="dialog" aria-modal="true" data-testid="${testid || "modal"}"><div class="modal-h"><h3>${esc(title)}</h3>
      <button class="icon-btn" data-testid="modal-close" aria-label="Close">${ic("x")}</button></div><div class="modal-b">${body}</div>${foot ? `<div class="modal-f">${foot}</div>` : ""}</div>`;
    document.body.appendChild(bg);
    bg.addEventListener("click", (e) => { if (e.target === bg) close(); });
    $("[data-testid=modal-close]", bg).onclick = close;
    return bg;
  }
  function close() { $$(".modal-bg").forEach((m) => m.remove()); }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  const when = (ts) => { const d = new Date(ts * 1000); return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" }) + ", " + d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }); };
  const ago = (ts) => { const s = Date.now() / 1000 - ts; if (s < 60) return "just now"; if (s < 3600) return Math.floor(s / 60) + " min ago"; if (s < 86400) return Math.floor(s / 3600) + " h ago"; return Math.floor(s / 86400) + " d ago"; };
  const size = (n) => n > 1048576 ? (n / 1048576).toFixed(1) + " MB" : (n / 1024).toFixed(1) + " KB";
  const appIcon = (label, v) => { const c = { dangerous: ["var(--danger-soft)", "var(--danger)"], suspicious: ["var(--warn-soft)", "var(--warn)"], low: ["var(--ok-soft)", "var(--ok)"] }[v] || ["var(--soft)", "var(--ink)"];
    return `<div class="app-ic" style="background:${c[0]};color:${c[1]}">${esc((label || "?").trim().charAt(0).toUpperCase())}</div>`; };
  const go = (h) => { if (location.hash !== h) location.hash = h; else route(); };

  // ------------------------------------------------------------------ shell
  const NAV = [["protect", [["dashboard", "home", "#/dashboard"], ["scan", "scan", "#/scan"], ["scans", "list", "#/scans"]]],
    ["community", [["campaigns", "radar", "#/campaigns"], ["family", "users", "#/family"]]],
    ["insights", [["model", "chart", "#/model"]]], ["account", [["settings", "gear", "#/settings"]]]];

  function shell() {
    const u = S.user;
    root.innerHTML = `<div class="shell">
      <aside class="side" id="side">
        <div class="logo"><div class="mark">${ic("shield")}</div><div>APK Kavach<small>Know before you install</small></div></div>
        <nav class="nav" id="nav">${NAV.map(([sec, items]) => `<div class="nav-sec">${esc(t(sec))}</div>` + items.map(([k, i, h]) =>
          `<a href="${h}" data-testid="nav-${k}" data-route="${h.split("/")[1]}">${ic(i)}<span>${esc(t(k))}</span></a>`).join("")).join("")}</nav>
        <div class="side-tip">${KAVU()}<div><b style="color:#fff">Kavu's tip</b><br>Banks and the government never send apps on WhatsApp. If it came as a file, check it here first.</div></div>
      </aside>
      <div class="main">
        <header class="top">
          <button class="icon-btn menu-btn" id="menuBtn" aria-label="Menu" data-testid="menu-btn">${ic("menu")}</button>
          <div class="crumb" id="crumb"></div><div class="grow"></div>
          <div class="lang" role="group" aria-label="Language">${[["en", "EN"], ["hi", "हिं"], ["mr", "मरा"]].map(([k, l]) =>
            `<button data-lang="${k}" data-testid="lang-${k}" class="${S.lang === k ? "on" : ""}">${l}</button>`).join("")}</div>
          <button class="icon-btn" id="themeBtn" data-testid="theme-toggle" aria-label="Toggle theme">${ic(document.documentElement.dataset.theme === "dark" ? "sun" : "moon")}</button>
          <div class="avatar" id="avatar" data-testid="avatar" tabindex="0"><div class="ini">${esc(u.name.split(" ").map((x) => x[0]).join("").slice(0, 2).toUpperCase())}</div>
            <div class="who"><b data-testid="user-name">${esc(u.name)}</b><small>${u.demo ? "Demo account" : esc(u.email)}</small></div></div>
        </header>
        <main class="page" id="page"></main>
      </div></div>`;
    $$(".lang button").forEach((b) => b.onclick = () => setLang(b.dataset.lang));
    $("#themeBtn").onclick = () => { const n = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; document.documentElement.dataset.theme = n;
      try { localStorage.setItem("kv_theme", n); } catch (e) {} $("#themeBtn").innerHTML = ic(n === "dark" ? "sun" : "moon"); };
    $("#menuBtn").onclick = () => $("#side").classList.toggle("open");
    $("#avatar").onclick = (e) => {
      e.stopPropagation();
      if ($(".menu")) { $(".menu").remove(); return; }
      const m = document.createElement("div"); m.className = "menu";
      m.innerHTML = `<button data-testid="menu-settings">${ic("gear")}${esc(t("settings"))}</button><button data-testid="logout">${ic("out")}${esc(t("signout"))}</button>`;
      $("#avatar").appendChild(m);
      $("[data-testid=menu-settings]", m).onclick = (ev) => { ev.stopPropagation(); m.remove(); go("#/settings"); };
      $("[data-testid=logout]", m).onclick = async (ev) => { ev.stopPropagation(); await api("/api/auth/logout", { method: "POST" }); S.user = null; toast("Signed out"); go("#/login"); };
    };
    document.addEventListener("click", () => { const m = $(".menu"); if (m) m.remove(); });
  }
  async function setLang(l) {
    S.lang = l;
    try { localStorage.setItem("kv_lang", l); } catch (e) {}
    if (S.user) { try { await api("/api/me", { method: "PATCH", json: { lang: l } }); S.user.lang = l; } catch (e) {} }
    shell(); route();
  }
  function crumb(title, sub) {
    const c = $("#crumb"); if (c) c.innerHTML = `${esc(title)}<small>${esc(sub || "")}</small>`;
    document.title = `${title} · APK Kavach`;
    $$("#nav a").forEach((a) => a.classList.toggle("on", location.hash.startsWith("#/" + a.dataset.route) || (a.dataset.route === "scans" && location.hash.startsWith("#/report"))));
    $("#side") && $("#side").classList.remove("open");
  }

  // ------------------------------------------------------------------ router
  async function route() {
    const h = location.hash || "#/dashboard";
    const [path, query] = h.slice(2).split("?");
    const parts = path.split("/");
    const q = new URLSearchParams(query || "");
    const token = ++S.nav;
    if (!S.user && !["login", "signup"].includes(parts[0])) {
      try { S.user = await api("/api/me", { allow401: true }); S.lang = S.user.lang || S.lang; } catch (e) { S.user = null; }
      if (!S.user) return go("#/login" + (parts[0] ? "?next=" + encodeURIComponent(path) : ""));
    }
    if (["login", "signup"].includes(parts[0])) {
      if (!S.user && !S.checked) { S.checked = true; try { S.user = await api("/api/me", { allow401: true }); S.lang = S.user.lang || S.lang; } catch (e) { S.user = null; } }
      if (S.user) return go("#/dashboard");
      return parts[0] === "login" ? login(q) : signup();
    }
    if (!$("#page")) shell();
    const page = $("#page");
    page.innerHTML = '<div class="empty">Loading…</div>';
    const live = () => token === S.nav && document.body.contains(page);
    try {
      const view = { dashboard, scan, scans, report: () => report(parts[1], live), campaigns, family, model, settings }[parts[0]];
      if (!view) return go("#/dashboard");
      await view(page, live, q);
    } catch (e) { if (live() && e.message !== "Please sign in") page.innerHTML = `<div class="err-box">${esc(e.message)}</div>`; }
    page.style.animation = "none"; void page.offsetWidth; page.style.animation = "";
  }
  window.addEventListener("hashchange", route);

  // ------------------------------------------------------------------ auth pages
  function authArt() {
    return `<div class="auth-art"><div class="logo"><div class="mark">${ic("shield")}</div><div>APK Kavach<small style="color:#cde5e0">Know before you install</small></div></div>
      <div class="big">${KAVU("kavu float")}<h2>That “wedding card” on WhatsApp might be an OTP thief.</h2>
      <p>Kavach opens APK files safely, without installing them, and tells you in English, हिंदी or मराठी what they would do to your phone.</p></div>
      <div class="quote">Built for The Forge 2026 by Team Caffeinated Compilers. Static analysis plus a model trained on 29,332 real apps.</div></div>`;
  }
  function login(q) {
    root.innerHTML = `<div class="auth">${authArt()}<div class="auth-form"><form id="f" novalidate>
      <h1>Welcome back</h1><p class="lead">Sign in to check files and protect your family.</p>
      <div class="err-box hidden" id="err" data-testid="login-error"></div>
      <div class="field"><label for="em">Email</label><input class="input" id="em" type="email" autocomplete="email" data-testid="email" placeholder="you@example.com"></div>
      <div class="field"><label for="pw">Password</label><div class="pw-wrap"><input class="input" id="pw" type="password" autocomplete="current-password" data-testid="password" placeholder="••••••••">
        <button type="button" id="eye" data-testid="toggle-password">Show</button></div></div>
      <button class="btn primary lg" style="width:100%;justify-content:center" data-testid="signin">Sign in</button>
      <div class="or">or</div>
      <div class="demo-box"><div><b>Try the demo account</b><br><span class="muted">Riya’s account, with sample scans and family</span></div>
        <button type="button" class="btn gold sm" data-testid="demo-fill">Use demo</button></div>
      <p class="muted" style="text-align:center;margin-top:18px">New here? <a href="#/signup" data-testid="to-signup">Create an account</a> · <a href="/">Home</a></p></form></div></div>`;
    $("#eye").onclick = () => { const p = $("#pw"); p.type = p.type === "password" ? "text" : "password"; $("#eye").textContent = p.type === "password" ? "Show" : "Hide"; };
    $("[data-testid=demo-fill]").onclick = () => { $("#em").value = "demo@kavach.app"; $("#pw").value = "Kavach@2026"; $("#f").requestSubmit(); };
    $("#f").onsubmit = async (e) => {
      e.preventDefault();
      const em = $("#em").value.trim(), pw = $("#pw").value, err = $("#err");
      err.classList.add("hidden");
      if (!em || !pw) { err.textContent = "Please enter your email and password."; err.classList.remove("hidden"); return; }
      try {
        const r = await api("/api/auth/login", { method: "POST", json: { email: em, password: pw }, allow401: true });
        S.user = r.user; S.lang = r.user.lang || "en"; root.innerHTML = "";
        toast("Welcome, " + r.user.name.split(" ")[0]);
        go("#/" + (q.get("next") || "dashboard"));
      } catch (x) { err.textContent = x.message; err.classList.remove("hidden"); }
    };
  }
  function signup() {
    root.innerHTML = `<div class="auth">${authArt()}<div class="auth-form"><form id="f" novalidate>
      <h1>Create your account</h1><p class="lead">Free. Your files are checked, never installed.</p>
      <div class="err-box hidden" id="err" data-testid="signup-error"></div>
      <div class="field"><label for="nm">Full name</label><input class="input" id="nm" data-testid="su-name" autocomplete="name"></div>
      <div class="field"><label for="em">Email</label><input class="input" id="em" type="email" data-testid="su-email" autocomplete="email"></div>
      <div class="field"><label for="ph">Mobile (optional)</label><input class="input" id="ph" inputmode="numeric" data-testid="su-phone" placeholder="10-digit number"></div>
      <div class="field"><label for="pw">Password</label><input class="input" id="pw" type="password" data-testid="su-password" autocomplete="new-password" placeholder="8+ characters, letters and numbers"></div>
      <div class="field"><label for="lg">Language for verdicts</label><select class="input" id="lg" data-testid="su-lang"><option value="en">English</option><option value="hi">हिंदी</option><option value="mr">मराठी</option></select></div>
      <button class="btn primary lg" style="width:100%;justify-content:center" data-testid="signup">Create account</button>
      <p class="muted" style="text-align:center;margin-top:18px">Have an account? <a href="#/login" data-testid="to-login">Sign in</a></p></form></div></div>`;
    $("#f").onsubmit = async (e) => {
      e.preventDefault();
      const err = $("#err"); err.classList.add("hidden");
      try {
        await api("/api/auth/signup", { method: "POST", json: { name: $("#nm").value, email: $("#em").value, phone: $("#ph").value, password: $("#pw").value, lang: $("#lg").value } });
        S.user = await api("/api/me"); S.lang = S.user.lang; root.innerHTML = "";
        toast("Account created"); go("#/scan");
      } catch (x) { err.textContent = x.message; err.classList.remove("hidden"); }
    };
  }

  // ------------------------------------------------------------------ dashboard
  function barChart(days) {
    const W = 680, H = 230, P = 30, peak = Math.max(0, ...days.map((d) => d.dangerous + d.suspicious + d.low)), max = Math.max(4, Math.ceil(peak / 4) * 4);
    const bw = (W - P - 10) / days.length;
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Scans per day by verdict">`;
    for (let i = 0; i <= 4; i++) { const y = 10 + (H - 40) * i / 4; s += `<line x1="${P}" x2="${W}" y1="${y}" y2="${y}" stroke="var(--line)" stroke-dasharray="3 4"/><text x="${P - 8}" y="${y + 4}" font-size="11" text-anchor="end" fill="var(--muted)">${Math.round(max * (1 - i / 4))}</text>`; }
    days.forEach((d, i) => {
      let y = H - 30; const x = P + 6 + i * bw;
      [["low", "var(--ok)"], ["suspicious", "var(--warn)"], ["dangerous", "var(--danger)"]].forEach(([k, c]) => {
        const h = (H - 40) * d[k] / max; if (h > 0) { y -= h; s += `<rect x="${x}" y="${y}" width="${bw - 12}" height="${h}" rx="4" fill="${c}"><animate attributeName="height" from="0" to="${h}" dur=".6s"/><animate attributeName="y" from="${H - 30}" to="${y}" dur=".6s"/><title>${d.date}: ${d[k]} ${k}</title></rect>`; }
      });
      if (i % 2 === 0) s += `<text x="${x + (bw - 12) / 2}" y="${H - 10}" font-size="10.5" text-anchor="middle" fill="var(--muted)">${d.date}</text>`;
    });
    return s + "</svg>";
  }
  async function dashboard(page, live) {
    crumb(t("dashboard"), "Your protection at a glance");
    const d = await api("/api/dashboard");
    if (!live()) return;
    const k = d.kpi, first = S.user.name.split(" ")[0];
    const hr = new Date().getHours(), greet = S.lang === "en" ? (hr < 12 ? "Good morning" : hr < 17 ? "Good afternoon" : "Good evening") : t("hello");
    page.innerHTML = `
      <section class="hero-band" data-testid="hero"><div class="ring"></div>${KAVU("kavu float")}
        <h2>${esc(greet)}, ${esc(first)}</h2>
        <p>${k.dangerous ? `Kavach has stopped <b>${k.dangerous}</b> dangerous file${k.dangerous > 1 ? "s" : ""} before install. ` : ""}Got an APK on WhatsApp? Check it before you tap install.</p>
        <div class="actions"><a class="btn gold" href="#/scan" data-testid="hero-scan">${ic("upload")}${esc(t("scan"))}</a>
        <a class="btn" href="#/campaigns" data-testid="hero-campaigns">${ic("radar")}${esc(t("campaigns"))}</a>
        <a class="btn" href="#/family" data-testid="hero-family">${ic("users")}${esc(t("family"))}</a></div></section>
      <section class="kpis">
        ${kpiCard(t("files"), k.scans, "file", "var(--brand-soft)", "var(--brand)", `${k.suspicious} suspicious`, "kpi-scans")}
        ${kpiCard(t("caught"), k.dangerous, "alert", "var(--danger-soft)", "var(--danger)", `${k.reported} reported to 1930`, "kpi-dangerous", k.dangerous > 0)}
        ${kpiCard(t("seen"), k.campaigns, "radar", "var(--gold-soft)", "#b46a00", "linked across users", "kpi-campaigns")}
        ${kpiCard(t("famP"), k.family, "users", "var(--ok-soft)", "var(--ok)", `${k.warned} warnings sent`, "kpi-family")}
      </section>
      <section class="grid-2">
        <div class="card"><div class="card-h"><div><h3>Files checked, last 14 days</h3><div class="sub">By verdict</div></div>
          <div class="legend"><span><i style="background:var(--danger)"></i>Dangerous</span><span><i style="background:var(--warn)"></i>Suspicious</span><span><i style="background:var(--ok)"></i>Low risk</span></div></div>
          <div class="card-b chart" data-testid="chart">${barChart(d.days)}</div></div>
        <div class="card"><div class="card-h"><div><h3>Tricks found in your files</h3><div class="sub">Most common reasons</div></div></div>
          <div class="card-b">${d.tricks.length ? d.tricks.map(([n, c]) => `<div class="trick"><div class="t">${esc(n)}</div><div class="bar"><i style="width:${Math.round(100 * c / d.tricks[0][1])}%"></i></div><div class="n">${c}</div></div>`).join("")
            : `<div class="empty">No risky tricks found yet.</div>`}</div></div>
      </section>
      <section class="card"><div class="card-h"><div><h3>Recent checks</h3><div class="sub">Click a row to open the report</div></div><a class="btn sm" href="#/scans" data-testid="see-all">See all</a></div>
        <div class="card-b" style="padding:12px 0 0">${scanTable(d.recent, "recent")}</div></section>`;
    bindRows(page);
  }
  const kpiCard = (lbl, val, icon, bg, fg, foot, id, alert) => `<div class="card kpi${alert ? " alert" : ""}" data-testid="${id}"><div class="ic" style="background:${bg};color:${fg}">${ic(icon)}</div>
    <div class="lbl">${esc(lbl)}</div><div class="val">${val}</div><div class="foot">${esc(foot)}</div></div>`;
  function scanTable(rows, id) {
    if (!rows.length) return `<div class="empty" data-testid="no-scans">${KAVU()}<div>No files checked yet.</div><a class="btn primary sm" href="#/scan" style="margin-top:10px">${ic("upload")}${esc(t("scan"))}</a></div>`;
    const st = { new: "", deleted: "Deleted", reported: "Reported", trusted: "Trusted by you" };
    return `<div class="tbl-wrap"><table class="table" data-testid="table-${id}"><thead><tr><th>App</th><th>Verdict</th><th>Risk</th><th class="hide-sm">Status</th><th class="hide-sm">Checked</th></tr></thead><tbody>
      ${rows.map((r) => `<tr class="row" data-id="${r.id}" data-testid="row-${r.id}"><td><div class="app-cell">${appIcon(r.label, r.verdict)}<div><b>${esc(r.label)}</b><small>${esc(r.filename)}</small></div></div></td>
      <td>${vpill(r.verdict)}</td><td><b>${r.score}</b><span class="muted">/100</span></td><td class="hide-sm">${st[r.status] ? `<span class="chip">${esc(st[r.status])}</span>` : '<span class="muted">—</span>'}</td>
      <td class="hide-sm muted">${esc(ago(r.created))}</td></tr>`).join("")}</tbody></table></div>`;
  }
  const bindRows = (page) => $$("tr.row", page).forEach((tr) => tr.onclick = () => go("#/report/" + tr.dataset.id));

  // ------------------------------------------------------------------ scan
  async function scan(page, live, q) {
    crumb(t("scan"), "The file is read, never installed or run");
    if (!S.samples.length) S.samples = await api("/api/samples");
    if (!live()) return;
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("scan"))}</h1><p>Drop the APK you received on WhatsApp, SMS or email. Kavach never installs or runs it.</p></div></div>
      ${q.get("error") ? `<div class="err-box" data-testid="scan-error">${esc(q.get("error"))}</div>` : ""}
      <div class="err-box hidden" id="err" data-testid="scan-error-live"></div>
      <label class="drop" id="drop" data-testid="dropzone">${KAVU("kavu float")}<h3>Drop an APK here, or click to choose</h3>
        <p class="muted">Up to 80 MB · on Android, you can also share the file straight from WhatsApp to Kavach</p>
        <span class="btn primary" style="margin-top:6px">${ic("upload")}Choose file</span>
        <input type="file" id="file" accept=".apk,application/vnd.android.package-archive" hidden data-testid="file-input"></label>
      <div id="prog" class="card progress hidden" data-testid="progress"><h3>Checking <span id="pname"></span></h3><ul class="steps" id="steps">
        ${["Opening the file safely (no install)", "Reading the manifest and permissions", "Checking the signing certificate", "Looking for hidden servers and Telegram bots", "Asking the trained model", "Writing your report"].map((s, i) => `<li data-i="${i}"><span class="s"></span>${s}</li>`).join("")}</ul></div>
      <div class="page-h" style="margin-top:26px"><div><h3 style="font-size:18px">No APK handy? Try a test sample</h3><p>Harmless files with no code that copy the permissions and hidden strings of real 2025 scam campaigns.</p></div></div>
      <div class="samples">${S.samples.map((s) => { const [n, d] = SAMPLE_INFO[s.name] || [s.name, ""];
        return `<button class="sample" data-name="${esc(s.name)}" data-testid="sample-${esc(s.name.replace(".apk", ""))}">${appIcon(n, "")}<b>${esc(n)}</b><small>${esc(d)}</small></button>`; }).join("")}</div>`;
    const drop = $("#drop"), inp = $("#file");
    ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
    ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
    drop.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) send(f); });
    inp.onchange = () => { if (inp.files[0]) send(inp.files[0]); };
    $$(".sample", page).forEach((b) => b.onclick = () => run(b.dataset.name, () => api("/api/scan/sample/" + encodeURIComponent(b.dataset.name), { method: "POST" })));
    function send(f) {
      const err = $("#err"); err.classList.add("hidden");
      if (f.size > 80 * 1024 * 1024) { err.textContent = "The file is larger than 80 MB."; err.classList.remove("hidden"); return; }
      const fd = new FormData(); fd.append("file", f);
      run(f.name, () => api("/api/scan", { method: "POST", form: fd }));
    }
    async function run(name, call) {
      const err = $("#err"); err.classList.add("hidden");
      $("#prog").classList.remove("hidden"); $("#pname").textContent = name; drop.classList.add("hidden");
      const lis = $$("#steps li"); let i = 0;
      const tick = setInterval(() => { if (i < lis.length - 1) { lis[i].className = "done"; lis[i].querySelector(".s").textContent = "✓"; i++; lis[i].className = "now"; } }, 260);
      lis[0].className = "now";
      try {
        const [r] = await Promise.all([call(), new Promise((res) => setTimeout(res, 1600))]);
        clearInterval(tick); lis.forEach((l) => { l.className = "done"; l.querySelector(".s").textContent = "✓"; });
        if (live()) go("#/report/" + r.id);
      } catch (x) {
        clearInterval(tick); $("#prog").classList.add("hidden"); drop.classList.remove("hidden"); inp.value = "";
        lis.forEach((l) => { l.className = ""; l.querySelector(".s").textContent = ""; });
        err.textContent = x.message; err.classList.remove("hidden");
      }
    }
  }

  // ------------------------------------------------------------------ report
  function gauge(score, v) {
    const c = { dangerous: "var(--danger)", suspicious: "var(--warn)", low: "var(--ok)" }[v], R = 54, L = 2 * Math.PI * R;
    return `<div class="gauge" data-testid="gauge"><svg viewBox="0 0 132 132"><circle cx="66" cy="66" r="${R}" stroke="var(--line)" stroke-width="12" fill="none"/>
      <circle cx="66" cy="66" r="${R}" stroke="${c}" stroke-width="12" fill="none" stroke-linecap="round" stroke-dasharray="${L}" stroke-dashoffset="${L}">
      <animate attributeName="stroke-dashoffset" from="${L}" to="${L * (1 - score / 100)}" dur="1s" fill="freeze"/></circle></svg>
      <div class="num"><div><b data-testid="score">${score}</b><small>RISK / 100</small></div></div></div>`;
  }
  async function report(id, live) {
    const page = $("#page");
    const s = await api("/api/scans/" + encodeURIComponent(id));
    if (!live()) return;
    const r = s.report, v = r.verdict, L = S.lang, acts = new Set(s.actions.map((a) => a.action));
    crumb(r.app.label, "Report · " + s.filename);
    const done = (k) => acts.has(k) ? " done" : "";
    page.innerHTML = `
      <div class="verdict ${v}" data-testid="verdict">${gauge(r.score, v)}
        <div>${vpill(v)}<h1 data-testid="app-label">${esc(r.app.label)}</h1><div class="head" data-testid="headline">${esc(r.headline[L])}</div>
          <div class="meta"><span class="chip mono">${esc(r.app.package)}</span><span class="chip">${esc(s.filename)}</span><span class="chip">${size(r.file.size)}</span>
          ${s.seen_by > 1 ? `<span class="chip seen" data-testid="seen-by">This exact file reached ${s.seen_by} people on Kavach</span>` : ""}
          ${r.engine.known_bad ? `<span class="chip v-dangerous">Known bad: ${esc(r.engine.known_bad)}</span>` : ""}</div></div>
        <div style="display:flex;flex-direction:column;gap:8px">${KAVU("kavu", v === "low" ? "happy" : "worried").replace('class="kavu"', 'class="kavu" style="width:86px;height:86px"')}
          <button class="btn sm" id="listen" data-testid="listen">${ic("speaker")}${esc(t("listen"))}</button></div></div>
      ${r.intel && r.intel.hits && r.intel.hits.length ? `<div class="banner">${ic("alert")}Threat intelligence: ${r.intel.hits.map((h) => esc(h.source + " — " + h.name)).join("; ")}</div>` : ""}
      <div class="rep-grid">
        <div>
          <div class="card" style="margin-bottom:16px"><div class="card-h"><div><h3>${esc(t("why"))}</h3><div class="sub">${r.findings.length} finding${r.findings.length === 1 ? "" : "s"} · weights add up to the rule score</div></div></div>
            <div style="padding-top:8px" data-testid="findings">${r.findings.length ? r.findings.map((f) => `<div class="find" data-testid="finding-${f.id}"><div class="sev ${f.severity}"></div>
              <div><h4>${esc(f.title[L])}</h4><p>${esc(f.why[L])}</p>${f.evidence.map((e) => `<span class="chip mono">${esc(e)}</span>`).join("")}</div><div class="w">+${f.weight}</div></div>`).join("")
              : `<div class="empty" data-testid="no-findings">${KAVU()}<div>No risky behaviour found in this file.</div></div>`}</div></div>
          <div class="card" style="margin-bottom:16px"><div class="card-h"><h3>Permissions requested</h3><div class="sub">${r.permissions.filter((p) => p.risky).length} sensitive of ${r.permissions.length}</div></div>
            <div class="card-b perm-list" data-testid="perms">${r.permissions.length ? r.permissions.map((p) => `<span class="chip mono ${p.risky ? "risky" : ""}" title="${esc(p.full)}">${esc(p.name)}</span>`).join("") : '<span class="muted">None</span>'}</div></div>
          <div class="card"><div class="card-h"><h3>Hidden indicators</h3><div class="sub">Found in the app's code strings</div></div><div class="card-b" data-testid="iocs">
            ${iocBlock("Telegram bots", r.iocs.telegram_tokens)}${iocBlock("Bare-IP servers", r.iocs.ip_urls)}${iocBlock("Web addresses", r.iocs.urls)}${iocBlock("UPI IDs", r.iocs.upi_ids)}
            ${!r.iocs.urls.length && !r.iocs.telegram_tokens.length && !r.iocs.upi_ids.length ? '<span class="muted">None found</span>' : ""}</div></div>
        </div>
        <div>
          <div class="card" style="margin-bottom:16px"><div class="card-h"><h3>${esc(t("what"))}</h3></div><div class="card-b" data-testid="todo">
            <div class="todo${done("deleted_file")}"><div class="n">${acts.has("deleted_file") ? "✓" : 1}</div><div><b>${esc(t("del"))}</b><p>Delete it from WhatsApp and from Downloads. Do not tap install.</p>
              <div class="btns"><button class="btn sm" data-act="deleted_file" data-testid="act-deleted">${ic("trash")}I deleted it</button></div></div></div>
            <div class="todo${done("warned_sender")}"><div class="n">${acts.has("warned_sender") ? "✓" : 2}</div><div><b>${esc(t("warn"))}</b><p>Their WhatsApp may be hacked and forwarding this to everyone.</p>
              <div class="btns"><button class="btn sm" id="warnBtn" data-testid="warn-sender">${ic("send")}Write message</button></div></div></div>
            <div class="todo${done("alerted_family")}"><div class="n">${acts.has("alerted_family") ? "✓" : 3}</div><div><b>${esc(t("alertFam"))}</b><p>Elders lose the most to these apps. One tap per person on WhatsApp.</p>
              <div class="btns"><button class="btn sm" id="famBtn" data-testid="alert-family">${ic("users")}Alert family</button></div></div></div>
            <div class="todo${done("reported_1930")}"><div class="n">${acts.has("reported_1930") ? "✓" : 4}</div><div><b>${esc(t("report"))}</b><p>If money left your account, call 1930 at once. Attach the evidence file to your complaint.</p>
              <div class="btns"><a class="btn sm danger" href="tel:1930" data-testid="call-1930">${ic("phone")}Call 1930</a>
              <a class="btn sm" href="https://cybercrime.gov.in" target="_blank" rel="noopener" data-testid="portal">${ic("link")}cybercrime.gov.in</a>
              <a class="btn sm" href="/api/scans/${s.id}/evidence.txt" data-testid="evidence-txt">${ic("download")}Evidence .txt</a>
              <a class="btn sm" href="/api/scans/${s.id}/evidence.json" data-testid="evidence-json">${ic("download")}.json</a>
              <button class="btn sm" data-act="reported_1930" data-testid="act-reported">${ic("check")}I reported it</button></div></div></div>
            ${v !== "dangerous" && !acts.has("marked_safe") ? `<div style="margin-top:10px"><button class="btn sm ghost" data-act="marked_safe" data-testid="act-trust">I know the maker, I trust it</button></div>` : ""}
          </div></div>
          <div class="card" style="margin-bottom:16px"><div class="card-h"><h3>How the score was made</h3></div><div class="card-b">
            <div class="engine"><div><b data-testid="rule-score">${r.engine.rules}</b><small>Rule score / 100</small></div><div><b data-testid="ml-score">${Math.round(r.engine.model_probability * 100)}%</b><small>Model: malware chance</small></div>
            <div><b>${r.engine.ms} ms</b><small>Scan time</small></div></div>
            <p class="note" style="margin:12px 0 0">Risk = 0.75 × rules + 25 × model. The model only knows ${r.engine.model_known_permissions} of this app's permissions from its 86-permission training data, so newer tricks (Accessibility abuse, Telegram exfiltration) are caught by the rules.</p></div></div>
          <div class="card" style="margin-bottom:16px"><div class="card-h"><h3>${esc(t("facts"))}</h3></div><div class="card-b"><dl class="kv">
            <dt>Package</dt><dd class="mono">${esc(r.app.package)}</dd><dt>Version</dt><dd>${esc(r.app.version || "—")} (${r.app.version_code})</dd>
            <dt>Android</dt><dd>min ${r.app.min_sdk || "?"} · target ${r.app.target_sdk || "?"}</dd><dt>Home icon</dt><dd>${r.app.launcher ? "Yes" : "<b style='color:var(--danger)'>No (hidden)</b>"}</dd>
            <dt>Components</dt><dd>${Object.entries(r.app.components).map(([k, n]) => `${n} ${k}`).join(" · ")}</dd>
            <dt>SHA-256</dt><dd class="mono" data-testid="sha">${esc(r.file.sha256)} <button class="btn sm ghost" id="copySha" data-testid="copy-sha" title="Copy">${ic("copy")}</button></dd>
            <dt>Signed by</dt><dd>${r.certs.length ? esc(r.certs[0].subject_text || "(empty)") + `<br><span class="muted">${esc(r.certs[0].not_before)} → ${esc(r.certs[0].not_after)} · scheme ${esc(r.schemes.join(", "))}</span>` : "<b style='color:var(--danger)'>Not signed</b>"}</dd></dl></div></div>
          ${s.actions.length ? `<div class="card"><div class="card-h"><h3>Activity</h3></div><div class="card-b"><ul class="timeline" data-testid="timeline">${s.actions.map((a) => `<li><i></i><div><b>${esc({ deleted_file: "Deleted the file", reported_1930: "Reported to 1930", warned_sender: "Warned the sender", alerted_family: "Alerted family", marked_safe: "Marked as trusted" }[a.action] || a.action)}</b>${a.detail ? " · " + esc(a.detail) : ""}<br><span class="muted">${when(a.created)}</span></div></li>`).join("")}</ul></div></div>` : ""}
        </div></div>
      <div style="margin-top:18px;display:flex;gap:8px;flex-wrap:wrap"><a class="btn" href="#/scan" data-testid="scan-another">${ic("upload")}Check another file</a>
        <button class="btn" id="delScan" data-testid="delete-scan">${ic("trash")}Remove this report</button></div>`;
    $("#listen").onclick = () => speak(r, L);
    $("#copySha").onclick = async () => { try { await navigator.clipboard.writeText(r.file.sha256); toast("SHA-256 copied"); } catch (e) { toast("Copy failed", true); } };
    $$("[data-act]", page).forEach((b) => b.onclick = () => act(s.id, b.dataset.act));
    $("#warnBtn").onclick = () => warnSender(s);
    $("#famBtn").onclick = () => alertFamily(s);
    $("#delScan").onclick = () => {
      const m = modal("Remove this report?", "<p>This deletes the report from your history. It does not delete the file on your phone.</p>",
        `<button class="btn" data-testid="del-cancel">Cancel</button><button class="btn danger" data-testid="del-confirm">Remove</button>`, "delete-modal");
      $("[data-testid=del-cancel]", m).onclick = close;
      $("[data-testid=del-confirm]", m).onclick = async () => { await api("/api/scans/" + s.id, { method: "DELETE" }); close(); toast("Report removed"); go("#/scans"); };
    };
  }
  const iocBlock = (label, arr) => arr && arr.length ? `<div style="margin-bottom:8px"><div class="sub" style="margin-bottom:4px">${esc(label)}</div>${arr.slice(0, 8).map((x) => `<span class="chip mono">${esc(x)}</span>`).join("")}</div>` : "";
  async function act(id, action, detail) {
    try { await api(`/api/scans/${id}/actions`, { method: "POST", json: { action, detail: detail || "" } });
      toast({ deleted_file: "Marked as deleted", reported_1930: "Marked as reported. Others will now see this file as known bad.", marked_safe: "Marked as trusted", warned_sender: "Sender warning recorded", alerted_family: "Family alert recorded" }[action]);
      route();
    } catch (e) { toast(e.message, true); }
  }
  function speak(r, L) {
    if (!("speechSynthesis" in window)) { toast("Your browser cannot read aloud", true); return; }
    speechSynthesis.cancel();
    const text = r.headline[L] + " " + r.findings.slice(0, 3).map((f) => f.title[L]).join(". ");
    const u = new SpeechSynthesisUtterance(text); u.lang = { en: "en-IN", hi: "hi-IN", mr: "mr-IN" }[L]; u.rate = .95;
    speechSynthesis.speak(u); toast("Reading the verdict aloud");
  }
  async function warnSender(s) {
    const m = modal(t("warn"), `<div class="field"><label>Sender's name (optional)</label><input class="input" id="who" data-testid="sender-name" placeholder="e.g. Sunil mama"></div>
      <div class="field"><label>Language</label><div class="seg" id="wl">${[["en", "English"], ["hi", "हिंदी"], ["mr", "मराठी"]].map(([k, l]) => `<button data-l="${k}" class="${S.lang === k ? "on" : ""}" data-testid="wl-${k}">${l}</button>`).join("")}</div></div>
      <div class="field"><label>Message</label><div class="msg-preview" id="msg" data-testid="msg-preview">…</div></div>`,
      `<button class="btn" id="cp" data-testid="copy-msg">${ic("copy")}Copy</button><a class="btn primary" id="wa" target="_blank" rel="noopener" data-testid="open-whatsapp">${ic("send")}Open WhatsApp</a>`, "warn-modal");
    let lang = S.lang;
    const load = async () => { const d = await api(`/api/scans/${s.id}/message?to=sender&lang=${lang}&who=${encodeURIComponent($("#who", m).value)}`); $("#msg", m).textContent = d.text; $("#wa", m).href = d.share_url; };
    $$("#wl button", m).forEach((b) => b.onclick = () => { lang = b.dataset.l; $$("#wl button", m).forEach((x) => x.classList.toggle("on", x === b)); load(); });
    let tm; $("#who", m).oninput = () => { clearTimeout(tm); tm = setTimeout(load, 250); };
    $("#cp", m).onclick = async () => { try { await navigator.clipboard.writeText($("#msg", m).textContent); toast("Message copied"); } catch (e) { toast("Copy failed", true); } };
    $("#wa", m).onclick = () => { act(s.id, "warned_sender", $("#who", m).value.trim()); close(); };
    await load();
  }
  async function alertFamily(s) {
    const d = await api(`/api/scans/${s.id}/message?to=family&lang=${S.lang}`);
    const m = modal(t("alertFam"), `<div class="field"><label>Message</label><div class="msg-preview" data-testid="fam-msg">${esc(d.text)}</div></div>
      ${d.links.length ? `<div class="field"><label>Send to each person (opens WhatsApp)</label>${d.links.map((l, i) => `<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--line-2)">
        <div><b>${esc(l.name)}</b> <span class="muted">${esc(l.relation)}</span></div><a class="btn sm primary" href="${esc(l.url)}" target="_blank" rel="noopener" data-fam="${esc(l.name)}" data-testid="fam-send-${i}">${ic("send")}Send</a></div>`).join("")}</div>`
        : `<div class="banner" data-testid="no-family">${ic("users")}<span>No family members yet. <a href="#/family" data-testid="go-family">Add them</a> to send one-tap alerts.</span></div>`}`,
      `<a class="btn" href="${esc(d.share_url)}" target="_blank" rel="noopener" data-testid="fam-share">${ic("send")}Share to a group</a><button class="btn primary" data-testid="fam-done">Done</button>`, "family-modal");
    $$("[data-fam]", m).forEach((a) => a.addEventListener("click", () => { a.textContent = "Sent ✓"; a.classList.remove("primary"); }));
    $("[data-testid=fam-share]", m).addEventListener("click", () => { m.dataset.sent = "1"; });
    $("[data-testid=fam-done]", m).onclick = () => { const n = $$("[data-fam]", m).filter((a) => a.textContent.includes("Sent")).length; close();
      if (n || m.dataset.sent) act(s.id, "alerted_family", n ? `${n} member${n > 1 ? "s" : ""}` : "group"); };
    const g = $("[data-testid=go-family]", m); if (g) g.onclick = close;
  }

  // ------------------------------------------------------------------ scans list
  async function scans(page, live) {
    crumb(t("scans"), "Every file you checked");
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("scans"))}</h1><p>Search by name, package or SHA-256.</p></div><a class="btn primary" href="#/scan" data-testid="new-scan">${ic("plus")}New check</a></div>
      <div class="card"><div class="toolbar"><div class="search">${ic("search")}<input class="input" id="q" placeholder="Search files" data-testid="scan-search"></div>
      <div class="seg" id="vf">${[["", "All"], ["dangerous", "Dangerous"], ["suspicious", "Suspicious"], ["low", "Low risk"]].map(([k, l]) => `<button data-v="${k}" class="${k ? "" : "on"}" data-testid="filter-${k || "all"}">${l}</button>`).join("")}</div></div>
      <div id="tbl"></div></div>`;
    let v = "", tm;
    const load = async () => { const rows = await api(`/api/scans?verdict=${v}&q=${encodeURIComponent($("#q").value)}`); if (!live()) return; $("#tbl").innerHTML = scanTable(rows, "scans"); bindRows(page); };
    $("#q").oninput = () => { clearTimeout(tm); tm = setTimeout(load, 200); };
    $$("#vf button").forEach((b) => b.onclick = () => { v = b.dataset.v; $$("#vf button").forEach((x) => x.classList.toggle("on", x === b)); load(); });
    await load();
  }

  // ------------------------------------------------------------------ campaigns
  async function campaigns(page, live) {
    crumb(t("campaigns"), "Same attacker, different lures");
    const cs = await api("/api/campaigns");
    if (!live()) return;
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("campaigns"))}</h1><p>Kavach links risky files from all users when they share a Telegram bot, signing key, server or exact file. Names of the people who reported them are never shown.</p></div></div>
      ${cs.length ? cs.map((c) => `<div class="card camp" data-testid="campaign-${c.id}"><div class="camp-top"><div class="ic">${ic("radar")}</div>
        <div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><h3>${esc(c.name)}</h3>${vpill(c.worst)}<span class="chip mono">${esc(c.id)}</span></div>
        <div class="muted" style="font-size:13px;margin-top:2px">Linked by ${c.links.map((l) => `<b>${esc(l)}</b>`).join(", ")} · first seen ${esc(ago(c.first_seen))}, last ${esc(ago(c.last_seen))}</div></div>
        <div class="stats"><div><b>${c.files}</b><small>Files</small></div><div><b>${c.people}</b><small>People</small></div><div><b>${c.reports}</b><small>Reports</small></div></div></div>
        <div class="members">${c.members.map((m) => `<div class="m${m.mine ? " mine" : ""}"><b>${esc(m.label)}</b><br><span class="muted">${esc(m.file)} · <span class="mono">${esc(m.sha)}</span></span>
          ${m.mine ? `<br><a href="#/report/${m.scan_id}" data-testid="camp-open-${m.scan_id}">Your report →</a>` : ""}</div>`).join("")}</div></div>`).join("")
      : `<div class="card empty" data-testid="no-campaigns">${KAVU()}<div>No risky files reported yet.</div></div>`}`;
  }

  // ------------------------------------------------------------------ family
  async function family(page, live) {
    crumb(t("family"), "One-tap WhatsApp alerts");
    const fs = await api("/api/family");
    if (!live()) return;
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("family"))}</h1><p>When you find a dangerous file, Kavach writes the warning and opens WhatsApp for each person. Elders lost about 18% of the money reported in 2025 while filing about 4% of complaints.</p></div>
      <button class="btn primary" id="add" data-testid="add-member">${ic("plus")}Add member</button></div>
      <div class="fam-grid" data-testid="family-list">${fs.length ? fs.map((f) => `<div class="card fam" data-testid="member-${f.id}"><div class="ini">${esc(f.name.charAt(0).toUpperCase())}</div>
        <div style="flex:1;min-width:0"><b>${esc(f.name)}</b><span class="muted">${esc(f.relation || "Family")} · +91 ${esc(f.phone)}</span></div>
        <button class="icon-btn" data-del="${f.id}" data-testid="del-member-${f.id}" aria-label="Remove ${esc(f.name)}">${ic("trash")}</button></div>`).join("")
        : `<div class="card empty" data-testid="no-members" style="grid-column:1/-1">${KAVU()}<div>No family members yet.</div></div>`}</div>`;
    $("#add").onclick = () => {
      const m = modal("Add family member", `<div class="err-box hidden" id="merr" data-testid="member-error"></div>
        <div class="field"><label>Name</label><input class="input" id="mn" data-testid="m-name" placeholder="e.g. Aai"></div>
        <div class="field"><label>Relation</label><select class="input" id="mr" data-testid="m-rel"><option>Mother</option><option>Father</option><option>Grandmother</option><option>Grandfather</option><option>Spouse</option><option>Sibling</option><option>Other</option></select></div>
        <div class="field"><label>WhatsApp number</label><input class="input" id="mp" inputmode="numeric" data-testid="m-phone" placeholder="10-digit mobile"></div>`,
        `<button class="btn" data-testid="m-cancel">Cancel</button><button class="btn primary" data-testid="m-save">Save</button>`, "member-modal");
      $("[data-testid=m-cancel]", m).onclick = close;
      $("[data-testid=m-save]", m).onclick = async () => {
        try { await api("/api/family", { method: "POST", json: { name: $("#mn", m).value, relation: $("#mr", m).value, phone: $("#mp", m).value } }); close(); toast("Family member added"); route(); }
        catch (e) { const er = $("#merr", m); er.textContent = e.message; er.classList.remove("hidden"); }
      };
    };
    $$("[data-del]", page).forEach((b) => b.onclick = () => {
      const m = modal("Remove this person?", "<p>They will no longer get one-tap alerts.</p>", `<button class="btn" data-testid="dm-cancel">Cancel</button><button class="btn danger" data-testid="dm-confirm">Remove</button>`, "del-member-modal");
      $("[data-testid=dm-cancel]", m).onclick = close;
      $("[data-testid=dm-confirm]", m).onclick = async () => { await api("/api/family/" + b.dataset.del, { method: "DELETE" }); close(); toast("Removed"); route(); };
    });
  }

  // ------------------------------------------------------------------ model
  async function model(page, live) {
    crumb(t("model"), "How the trained model was tested");
    const m = await api("/api/model");
    if (!live()) return;
    const te = m.test[m.chosen], pct = (x) => (100 * x).toFixed(1) + "%", c = te.confusion;
    const names = { logistic_regression: "Logistic regression", random_forest: "Random forest", gradient_boosting: "Gradient boosting", neural_net: "Neural network (MLP)", ensemble: "Ensemble (RF + GB + MLP)" };
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("model"))}</h1><p>A permission-based malware model trained on ${m.dataset.rows.toLocaleString("en-IN")} real Android apps (${esc(m.dataset.name)}). Trained ${esc(m.trained_at)}.</p></div></div>
      <div class="metric-grid" data-testid="metrics">
        ${kpiCard("Test accuracy", pct(te.accuracy), "check", "var(--ok-soft)", "var(--ok)", `${te.n.toLocaleString("en-IN")} unseen apps`, "m-acc")}
        ${kpiCard("Precision", pct(te.precision), "shield", "var(--brand-soft)", "var(--brand)", "flagged that were malware", "m-prec")}
        ${kpiCard("Recall", pct(te.recall), "radar", "var(--gold-soft)", "#b46a00", "malware that was caught", "m-rec")}
        ${kpiCard("ROC-AUC", te.roc_auc.toFixed(3), "chart", "var(--brand-soft)", "var(--brand)", "ranking quality", "m-auc")}
        ${kpiCard("Strict check", pct(m.dedup_cv.mean), "alert", "var(--warn-soft)", "var(--warn)", `5-fold CV, duplicates removed`, "m-cv")}
      </div>
      <div class="grid-2">
        <div class="card"><div class="card-h"><div><h3>Neural network training</h3><div class="sub">Accuracy per epoch; the dashed line marks the epoch kept (best validation)</div></div></div>
          <div class="card-b"><img src="/models/training_curve.png" alt="Training curve" style="width:100%;border-radius:10px;background:#fff" data-testid="curve"></div></div>
        <div class="card"><div class="card-h"><div><h3>Confusion matrix (test)</h3><div class="sub">Chosen model: ${esc(names[m.chosen] || m.chosen)}</div></div></div>
          <div class="card-b"><div class="cm" data-testid="confusion"><div class="h"></div><div class="h">Predicted benign</div><div class="h">Predicted malware</div>
            <div class="h" style="align-self:center">Benign</div><div class="tp"><span class="big">${c.tn.toLocaleString("en-IN")}</span>correct</div><div class="fp"><span class="big">${c.fp}</span>false alarms</div>
            <div class="h" style="align-self:center">Malware</div><div class="fp"><span class="big">${c.fn}</span>missed</div><div class="tp"><span class="big">${c.tp.toLocaleString("en-IN")}</span>caught</div></div>
            <p class="note">False-alarm rate ${pct(te.false_positive_rate)}.</p></div></div></div>
      <div class="grid-2">
        <div class="card"><div class="card-h"><h3>Models compared on the same test split</h3></div><div class="card-b mbars">
          ${Object.entries(m.test).map(([k, v]) => `<div class="r${k === m.chosen ? " best" : ""}"><span>${esc(names[k] || k)}</span><div class="b"><i style="width:${(v.accuracy - .85) / .15 * 100}%"></i></div><b>${pct(v.accuracy)}</b></div>`).join("")}
          <p class="note muted" style="margin-top:8px">Bars start at 85%. The ensemble was picked on the validation split before the test split was scored.</p></div></div>
        <div class="card"><div class="card-h"><h3>How we kept the numbers honest</h3></div><div class="card-b"><ul class="note" style="padding-left:18px;margin:0">
          <li>${m.dataset.rows.toLocaleString("en-IN")} rows but only ${m.dataset.distinct_vectors.toLocaleString("en-IN")} distinct permission patterns, so we split by pattern: no test app shares its exact permissions with a training app.</li>
          <li>Split ${m.split.train.toLocaleString("en-IN")} train / ${m.split.val.toLocaleString("en-IN")} validation / ${m.split.test.toLocaleString("en-IN")} test, seed ${m.split.seed}. Model choice and the epoch used validation only.</li>
          <li>Strictest view: one row per distinct pattern, 5-fold cross-validation: ${pct(m.dedup_cv.mean)} ± ${(100 * m.dedup_cv.std).toFixed(1)}%.</li>
          <li>Limits: the dataset's apps are from 2010–2019 and the model sees only 86 permissions. That is why the final verdict leans on explainable rules for newer tricks.</li></ul></div></div></div>
      <div class="card"><div class="card-h"><h3>Permissions that matter most to the model</h3><div class="sub">Random-forest importance</div></div><div class="card-b mbars">
        ${m.top_features.slice(0, 10).map((f) => `<div class="r"><span class="mono" style="font-size:12px">${esc(f.feature.replace("android.permission.", ""))}</span><div class="b"><i style="width:${f.importance / m.top_features[0].importance * 100}%"></i></div><b>${(100 * f.importance).toFixed(1)}%</b></div>`).join("")}</div></div>`;
  }

  // ------------------------------------------------------------------ settings
  async function settings(page) {
    crumb(t("settings"), "Profile, language and theme");
    const u = S.user;
    page.innerHTML = `<div class="page-h"><div><h1>${esc(t("settings"))}</h1></div></div>
      <div class="grid-2"><div class="card"><div class="card-h"><h3>Profile</h3></div><div class="card-b"><form id="pf" novalidate>
        <div class="err-box hidden" id="perr" data-testid="profile-error"></div>
        <div class="field"><label>Name</label><input class="input" id="pn" value="${esc(u.name)}" data-testid="p-name"></div>
        <div class="field"><label>Mobile</label><input class="input" id="pp" value="${esc(u.phone || "")}" data-testid="p-phone"></div>
        <div class="field"><label>Email</label><input class="input" value="${esc(u.email)}" disabled></div>
        <div class="field"><label>Verdict language</label><select class="input" id="pl" data-testid="p-lang">${[["en", "English"], ["hi", "हिंदी"], ["mr", "मराठी"]].map(([k, l]) => `<option value="${k}" ${u.lang === k ? "selected" : ""}>${l}</option>`).join("")}</select></div>
        <button class="btn primary" data-testid="p-save">Save changes</button></form></div></div>
      <div><div class="card" style="margin-bottom:16px"><div class="card-h"><h3>Appearance</h3></div><div class="card-b"><div class="seg"><button data-th="light" data-testid="theme-light">${ic("sun")} Light</button><button data-th="dark" data-testid="theme-dark">${ic("moon")} Dark</button></div></div></div>
      <div class="card" style="margin-bottom:16px"><div class="card-h"><h3>Install on Android</h3></div><div class="card-b note">Open this site in Chrome on Android and choose <b>Add to Home screen</b>. Kavach then appears in WhatsApp's <b>Share</b> menu, so you can send an APK straight to it without opening it.</div></div>
      ${u.demo ? `<div class="card"><div class="card-h"><h3>Demo data</h3></div><div class="card-b"><p class="note">Restore the demo account's sample scans and family list.</p><button class="btn" id="reset" data-testid="reset-demo">Reset demo data</button></div></div>` : ""}</div></div>`;
    $$("[data-th]").forEach((b) => b.onclick = () => { document.documentElement.dataset.theme = b.dataset.th; try { localStorage.setItem("kv_theme", b.dataset.th); } catch (e) {} const tb = $("#themeBtn"); if (tb) tb.innerHTML = ic(b.dataset.th === "dark" ? "sun" : "moon"); });
    $("#pf").onsubmit = async (e) => {
      e.preventDefault(); const er = $("#perr"); er.classList.add("hidden");
      try { S.user = { ...S.user, ...(await api("/api/me", { method: "PATCH", json: { name: $("#pn").value, phone: $("#pp").value, lang: $("#pl").value } })) };
        S.lang = S.user.lang; toast("Saved"); shell(); route(); }
      catch (x) { er.textContent = x.message; er.classList.remove("hidden"); }
    };
    const r = $("#reset");
    if (r) r.onclick = () => {
      const m = modal("Reset demo data?", "<p>This replaces the demo account's scans, actions and family list with the original sample data.</p>",
        `<button class="btn" data-testid="reset-cancel">Cancel</button><button class="btn danger" data-testid="reset-confirm">Reset</button>`, "reset-modal");
      $("[data-testid=reset-cancel]", m).onclick = close;
      $("[data-testid=reset-confirm]", m).onclick = async () => { r.disabled = true; close(); await api("/api/demo/reset", { method: "POST" }); toast("Demo data restored"); go("#/dashboard"); };
    };
  }

  // ------------------------------------------------------------------ boot
  try { S.lang = localStorage.getItem("kv_lang") || "en"; } catch (e) {}
  route();
})();
