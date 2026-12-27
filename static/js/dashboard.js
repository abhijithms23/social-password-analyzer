"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const el = (tag, className, text) => {
    const node = document.createElement(tag);
    node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };

  function bars(container, items, colors) {
    const sum = items.reduce((n, i) => n + i.value, 0);
    const max = Math.max(1, ...items.map((i) => i.value));
    container.replaceChildren(...items.map((item, index) => {
      const row = el("div", "group");
      const percent = sum ? Math.round((item.value / sum) * 100) : 0;
      row.title = `${item.label}: ${item.value} (${percent}% of this chart)`;
      const head = el("div", "mb-1 flex justify-between gap-3 text-sm");
      head.append(el("span", "", item.label), el("span", "font-semibold text-white", item.value));
      const track = el("div", "h-2.5 overflow-hidden rounded-full bg-white/10");
      const fill = el("div", `h-full rounded-full transition-all duration-500 group-hover:brightness-125 ${colors[index % colors.length]}`);
      fill.style.width = `${(item.value / max) * 100}%`;
      track.append(fill);
      row.append(head, track);
      return row;
    }));
  }

  function daily(days) {
    const max = Math.max(1, ...days.map((d) => d.value));
    const format = (iso) => new Date(iso + "T00:00:00").toLocaleDateString(undefined, { day: "numeric", month: "short" });
    $("daily").replaceChildren(...days.map((day) => {
      const label = `${format(day.date)}: ${day.value} ${day.value === 1 ? "analysis" : "analyses"}`;
      const column = el("button", "flex h-full flex-1 items-end rounded hover:bg-white/5");
      column.type = "button";
      column.title = label;
      column.setAttribute("aria-label", label);
      const bar = el("span", "block w-full rounded-t bg-gradient-to-t from-violet-600 to-sky-400");
      bar.style.height = day.value ? `${Math.max(4, (day.value / max) * 100)}%` : "2px";
      column.append(bar);
      ["click", "mouseenter", "focus"].forEach((type) =>
        column.addEventListener(type, () => { $("readout").textContent = label; }));
      return column;
    }));
    $("first-day").textContent = format(days[0].date);
    $("last-day").textContent = format(days[days.length - 1].date);
  }

  async function load() {
    $("loading").hidden = false;
    $("content").hidden = true;
    $("empty").hidden = true;
    try {
      const response = await fetch("/api/stats/", { credentials: "same-origin" });
      if (!response.ok) throw new Error("bad response");
      const data = await response.json();
      if (!data.total) {
        $("empty").hidden = false;
        return;
      }
      $("content").hidden = false;
      $("total").textContent = data.total.toLocaleString();
      bars($("platforms"), data.platforms, ["bg-violet-500", "bg-blue-500", "bg-sky-400"]);
      bars($("strengths"), data.strengths, ["bg-rose-500", "bg-orange-500", "bg-amber-400", "bg-emerald-400", "bg-sky-400"]);
      bars($("weaknesses"), data.weaknesses, ["bg-violet-500"]);
      daily(data.daily);
    } catch {
      showError("Statistics could not be loaded. Please try again.");
    } finally {
      $("loading").hidden = true;
    }
  }

  $("refresh").addEventListener("click", load);
  load();
})();
