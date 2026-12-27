/* All password processing happens in this file, in the browser.
   The only network request (recordStatistics) sends fixed category codes. */
"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const input = $("pw");
  // zxcvbn score 0-4 maps one-to-one onto the five categories; no invented percentages.
  const LEVELS = [
    { key: "very_weak", label: "Very Weak", color: "bg-rose-500" },
    { key: "weak", label: "Weak", color: "bg-orange-500" },
    { key: "medium", label: "Medium", color: "bg-amber-400" },
    { key: "strong", label: "Strong", color: "bg-emerald-400" },
    { key: "very_strong", label: "Very Strong", color: "bg-sky-400" },
  ];
  // Words an attacker would try first for these sites.
  const SITE_WORDS = ["instagram", "insta", "tiktok", "facebook", "meta", "social"];
  // zxcvbn 4.4.2 only recognises years up to 2019, so later years are added as guessable words.
  const RECENT_YEARS = [];
  for (let y = 2020; y <= new Date().getFullYear() + 1; y++) RECENT_YEARS.push(String(y));
  let current = null; // Derived findings only, never the password.

  function analyse(password) {
    const result = zxcvbn(password, [...SITE_WORDS, ...RECENT_YEARS]);
    const length = Array.from(password).length;
    const types = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^a-zA-Z0-9]/].filter((r) => r.test(password)).length;
    const has = (test) => result.sequence.some(test);
    const flags = {
      too_short: length < 12,
      low_variety: types < 3 && length < 16,
      common: result.score <= 2 && has((m) => m.pattern === "dictionary" && m.token.length >= 4 && !RECENT_YEARS.includes(m.token)),
      repeated: /(.)\1\1/u.test(password) || has((m) => m.pattern === "repeat" && m.token.length >= 3),
      sequence: has((m) => (m.pattern === "sequence" && m.token.length >= 3) || (m.pattern === "spatial" && m.token.length >= 4)),
      date: RECENT_YEARS.some((y) => password.includes(y)) || has((m) => m.pattern === "date" || (m.pattern === "regex" && m.regex_name === "recent_year")),
    };
    const patterns = [
      flags.common && "common words or passwords",
      flags.repeated && "repetition",
      flags.sequence && "sequences or keyboard patterns",
      flags.date && "dates or years",
    ].filter(Boolean);

    const suggestions = [];
    if (flags.too_short) suggestions.push("Use at least 12 characters; 16 or more is better.");
    if (flags.common) suggestions.push("Avoid common passwords, names and single words. Try several unrelated words.");
    if (flags.repeated) suggestions.push("Remove repeated characters or repeated chunks.");
    if (flags.sequence) suggestions.push("Avoid runs such as 1234, abcd or keyboard rows.");
    if (flags.date) suggestions.push("Leave out birthdays and years.");
    if (flags.low_variety) suggestions.push("Mix in other character types, or make it much longer.");
    if (result.score < 3) result.feedback.suggestions.forEach((s) => suggestions.push(s));
    if (!suggestions.length) suggestions.push("Good. Keep it unique to this account and store it in a password manager.");

    return {
      score: result.score,
      length,
      types,
      flags,
      patterns,
      warning: result.feedback.warning,
      guesses: Math.max(0, Math.round(result.guesses_log10)),
      offline: result.crack_times_display.offline_slow_hashing_1e4_per_second,
      online: result.crack_times_display.online_throttling_100_per_hour,
      suggestions: [...new Set(suggestions)],
    };
  }

  function paintMeter(meter, score) {
    [...meter.children].forEach((segment, i) => {
      segment.className = "segment" + (i <= score ? " " + LEVELS[score].color : "");
    });
  }

  function fillList(list, items) {
    list.replaceChildren(...items.map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }));
  }

  function rows(a) {
    return [
      ["Password length", `${a.length} characters`],
      ["Character variety", `${a.types} of 4 types`],
      ["Common password detection", a.flags.common ? "Common word or password found" : "No obvious match"],
      ["Repeated characters", a.flags.repeated ? "Repetition found" : "None found"],
      ["Predictability", a.patterns.length ? `Contains ${a.patterns.join(", ")}` : "No obvious patterns"],
      ["Estimated guesses needed", `About 10^${a.guesses}`],
      ["Online guessing (rate limited)", a.online],
      ["Offline guessing (leaked database)", a.offline],
    ];
  }

  function update() {
    const password = input.value;
    current = password ? analyse(password) : null;
    $("finish").disabled = !current || !selectedPlatform();
    $("empty").hidden = Boolean(current);
    $("live").hidden = !current;
    if (!current) {
      // Remove findings from the previous password.
      $("category").textContent = "";
      $("checks").replaceChildren();
      $("suggestions").replaceChildren();
      return;
    }
    $("category").textContent = LEVELS[current.score].label;
    $("meter").setAttribute("aria-valuenow", current.score + 1);
    $("meter").setAttribute("aria-valuetext", LEVELS[current.score].label);
    paintMeter($("meter"), current.score);
    $("checks").replaceChildren(...rows(current).map(([term, value]) => {
      const row = document.createElement("div");
      row.className = "flex justify-between gap-4 py-2";
      const dt = document.createElement("dt");
      dt.className = "text-slate-400";
      dt.textContent = term;
      const dd = document.createElement("dd");
      dd.className = "text-right text-white";
      dd.textContent = value;
      row.append(dt, dd);
      return row;
    }));
    fillList($("suggestions"), current.suggestions);
  }

  function selectedPlatform() {
    return document.querySelector('input[name="platform"]:checked');
  }

  function setVisible(visible) {
    input.type = visible ? "text" : "password";
    const button = $("toggle");
    button.setAttribute("aria-pressed", String(visible));
    button.setAttribute("aria-label", visible ? "Hide password" : "Show password");
    button.querySelector(".icon-show").classList.toggle("hidden", visible);
    button.querySelector(".icon-hide").classList.toggle("hidden", !visible);
  }

  function clearInput() {
    input.value = "";
    setVisible(false);
    update();
  }

  async function recordStatistics(platform, a) {
    const token = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    try {
      const response = await fetch("/api/analytics/", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": token ? token[1] : "" },
        body: JSON.stringify({
          platform,
          strength_category: LEVELS[a.score].key,
          weaknesses: Object.keys(a.flags).filter((k) => a.flags[k]),
        }),
      });
      if (!response.ok) throw new Error("rejected");
    } catch {
      showError("Your report is ready, but the anonymous statistic could not be saved.");
    }
  }

  let resultPassword = ""; // kept only in memory, in this tab, for the report below

  function paintResultPassword(visible) {
    $("r-password").textContent = visible ? resultPassword : "•".repeat(resultPassword.length);
    const button = $("r-password-toggle");
    button.setAttribute("aria-pressed", String(visible));
    button.setAttribute("aria-label", visible ? "Hide password in report" : "Show password in report");
    button.querySelector(".icon-show").classList.toggle("hidden", visible);
    button.querySelector(".icon-hide").classList.toggle("hidden", !visible);
  }

  function finish() {
    const platform = selectedPlatform();
    if (!current || !platform) return;
    const a = current;
    resultPassword = input.value; // captured before the input is cleared below
    $("r-platform").textContent = platform.parentElement.textContent.trim();
    $("r-category").textContent = LEVELS[a.score].label;
    paintMeter($("r-meter"), a.score);
    const observations = rows(a).map(([term, value]) => `${term}: ${value}`);
    if (a.warning) observations.unshift(a.warning);
    fillList($("r-observations"), observations);
    fillList($("r-recommendations"), [...a.suggestions, `Turn on two-factor authentication in your ${$("r-platform").textContent} settings.`]);
    paintResultPassword(false);
    clearInput();
    $("results").hidden = false;
    $("results").focus({ preventScroll: true });
    $("results").scrollIntoView();
    const share = $("share");
    if (share && share.checked) recordStatistics(platform.value, a);
  }

  if (typeof zxcvbn !== "function") {
    $("loading").hidden = true;
    showError("The analyzer could not load. Please refresh the page.");
    return;
  }
  input.value = "";
  input.disabled = false;
  $("loading").hidden = true;
  update();

  input.addEventListener("input", () => { $("results").hidden = true; update(); });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") finish(); });
  $("toggle").addEventListener("click", () => setVisible(input.type === "password"));
  $("clear").addEventListener("click", () => { clearInput(); input.focus(); });
  $("finish").addEventListener("click", finish);
  $("r-password-toggle").addEventListener("click", () =>
    paintResultPassword($("r-password-toggle").getAttribute("aria-pressed") !== "true"));
  window.addEventListener("pagehide", () => { clearInput(); resultPassword = ""; });
})();
