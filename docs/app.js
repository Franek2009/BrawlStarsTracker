import {
  stats, rivalry, recommendations, rankedSeasons,
  group,
  enrich,
  mean,
  diff,
  gear,
  values,
  select,
  sessions,
} from "./stats.js";
const $ = (s) => document.querySelector(s),
  root = $("main");
function pref(k, v) {
  try {
    if (v == null) return localStorage.getItem("bst-" + k);
    localStorage.setItem("bst-" + k, v);
  } catch {}
}
let lang = pref("lang") || (navigator.language.startsWith("pl") ? "pl" : "en"),
  theme = pref("theme") || "system";
const t = (pl, en) => (lang === "pl" ? pl : en);
const el = (tag, cls, ...kids) => {
  const x = document.createElement(tag);
  if (cls) x.className = cls;
  x.append(...kids.flat().filter((x) => x != null));
  return x;
};
const div = (cls, ...kids) => el("div", cls, ...kids),
  h = (...kids) => el("h2", "", ...kids),
  small = (x) => el("small", "", x),
  bold = (x) => el("strong", "", x),
  panel = (...kids) => el("section", "panel", ...kids),
  grid = (...kids) => div("grid", ...kids),
  row = (...kids) =>
    div(
      "row",
      ...kids.map((x) => (typeof x === "string" ? el("span", "", x) : x)),
    );
const num = (x) =>
  x == null
    ? "—"
    : typeof x === "number"
      ? x.toLocaleString(lang, { maximumFractionDigits: 1 })
      : String(x);
const delta = (x) =>
  el("b", x > 0 ? "up" : x < 0 ? "down" : "", (x > 0 ? "+" : "") + num(x));
const pct = (x) => (x == null ? "—" : num(x) + "%");
const dateFmt = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Europe/Warsaw",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
});
const stamp = (x) => dateFmt.format(new Date(x)),
  day = (x) => stamp(x).slice(0, 10);
const shift = (d, n) =>
  new Date(Date.parse(d) + 86400000 * n).toISOString().slice(0, 10);
function button(label, fn, cls = "") {
  let b = el("button", cls, label);
  b.onclick = fn;
  return b;
}
function link(label, to, cls = "") {
  let b = el("a", cls, label);
  b.href = to;
  return b;
}
function control(title, options, value, fn) {
  const input = el("select");
  for (const [k, v] of Object.entries(options)) input.add(new Option(v, k));
  input.value = value;
  input.onchange = () => fn(input.value);
  return el("label", "", small(title), input);
}
function input(title, type, value, fn) {
  const field = el("input");
  field.type = type;
  field.value = value;
  field.onchange = () => fn(field.value);
  return el("label", "", small(title), field);
}
function table(headers, rows) {
  const line = (tag, cells) =>
    el(
      "tr",
      "",
      cells.map((c) => el(tag, "", c ?? "—")),
    );
  const box = div(
    "scroll",
    el(
      "table",
      "",
      el("thead", "", line("th", headers)),
      el(
        "tbody",
        "",
        rows.map((r) => line("td", r)),
      ),
    ),
  );
  box.tabIndex = 0;
  return box;
}
const empty = () =>
  div("empty", t("Brak danych w tym zakresie", "No data in this range"));
const iconPaths = {
  home: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  vs: "M3 3l4 1 13 16 M4 20L20 3l-1 5 M3 16l5 5 M16 21l5-5",
  roster: "M3 7l9-5 9 5-9 5z M3 12l9 5 9-5 M3 17l9 5 9-5",
  history: "M3 3v18h18 M6 16l5-6 4 3 6-9",
  battles: "M12 2l9 4v6q-1 6-9 10-8-4-9-10V6z M9 11l2 2 4-4",
  duo: "M5 10a3 3 0 1 1 1 0z M17 10a3 3 0 1 1 1 0z M1 20q0-12 10-6v6z M14 14q9-6 9 6h-9z",
  pearl: "M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z",
  planner:"M4 3h16v18H4z M8 8h8 M8 12h8 M8 16h4",
  ranked:"M3 7l5 4 4-8 4 8 5-4-2 12H5z",
  cup: "M6 3h12v5q0 7-6 7T6 8z M6 5H2q0 7 6 7 M18 5h4q0 7-6 7 M12 15v5 M7 21h10",
};
function svg(tag, attr, ...kids) {
  let x = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attr)) x.setAttribute(k, v);
  x.append(...kids);
  return x;
}
function icon(k) {
  return svg(
    "svg",
    {
      viewBox: "0 0 24 24",
      width: 19,
      height: 19,
      fill: "none",
      stroke: "currentColor",
      "stroke-width": 2,
      "stroke-linejoin": "round",
      "stroke-linecap": "round",
      "aria-hidden": true,
    },
    svg("path", { d: iconPaths[k] }),
  );
}
function badge(id, name, kind = "b") {
  const hue =
    kind === "p"
      ? id === P[0].icon
        ? 182
        : 276
      : id === 16000072
        ? 29
        : (id * 71) % 360;
  const face = svg(
    "svg",
    { viewBox: "0 0 88 88", role: "img", "aria-label": name },
    svg("path", {
      d: "M44 3 80 20 82 59 44 85 6 59 8 20Z",
      fill: "hsl(" + hue + " 83% 53%)",
      stroke: "#101327",
      "stroke-width": 5,
    }),
    svg("path", { d: "M10 22 44 7 78 22 44 17Z", fill: "#ffffff99" }),
    svg("path", {
      d: [
        "M14 37 44 42 74 37 63 63H25Z",
        "M14 46Q44 23 74 46L67 60H21Z",
        "M14 33 44 43 74 33 68 60 44 68 20 60Z",
      ][Math.abs(id || 0) % 3],
      fill: "#12152c",
    }),
    ...[32, 56].map((cx) =>
      svg("ellipse", {
        cx,
        cy: 50,
        rx: 4,
        ry: 7,
        fill: "white",
        transform: "rotate(" + (cx === 32 ? -20 : 20) + " " + cx + " 50)",
      }),
    ),
    svg(
      "text",
      {
        x: 44,
        y: 33,
        "font-size": 16,
        "font-weight": 1000,
        fill: "#13152c",
        "text-anchor": "middle",
      },
      name.slice(0, 2).toUpperCase(),
    ),
  );
  const box = div("badge", face);
  if (id != null && assets.has(kind + id)) {
    const img = new Image();
    img.loading = "lazy";
    img.alt = name;
    img.onerror = () => box.replaceChildren(face);
    img.src = "./art/" + kind + id + ".webp";
    box.replaceChildren(img);
  }
  return box;
}
let data,
  H,
  P,
  G,
  C,
  route,
  assets = new Set();
const keys = () => ({
  trophies: t("Puchary", "Trophies"),
  highestTrophies: t("Rekord", "Peak"),
  rankedRank: "Ranked",
  rankedPoints: t("Punkty Ranked","Ranked points"),
  highestRankedRank: t("Rekord Ranked", "Peak Ranked"),
  expLevel: t("Poziom XP", "XP level"),
  expPoints: "XP",
  "3vs3Victories": "3v3 ✓",
  soloVictories: "Solo ✓",
  duoVictories: "Duo ✓",
  powerPlayPoints: "Power Play",
  highestPowerPlayPoints: t("Rekord Power Play", "Peak Power Play"),
  isQualifiedFromChampionshipChallenge: t(
    "Kwalifikacja Championship (1 = tak)",
    "Championship qualified (1 = yes)",
  ),
  bestRoboRumbleTime: "Robo Rumble (s)",
  bestTimeAsBigBrawler: "Big Brawler (s)",
  count: t("Postacie", "Brawlers"),
  power: t("Śr. moc", "Avg power"),
  average: t("Śr. puchary", "Avg trophies"),
  median: t("Mediana", "Median"),
  500: "≥ 500",
  750: "≥ 750",
  1000: "≥ 1000",
  gadgets: t("Gadżety", "Gadgets"),
  starPowers: t("Gwiezdne moce", "Star powers"),
  gears: t("Sprzęt", "Gears"),
  hyperCharges: t("Hiperszarże", "Hypercharges"),
});
const names = () => P.map((p) => p.name);
const bname = (id) => C[id]?.name ?? (id == null ? "—" : "#" + id);
const rel = () => ({
  together: t("W drużynie", "Teammates"),
  against: t("Przeciwko", "Opponents"),
  apart: t("Bez drugiego gracza", "Other player absent"),
  unknown: t("Nieustalone", "Unknown"),
});
const results = () => ({
  victory: t("Wygrana", "Victory"),
  defeat: t("Porażka", "Defeat"),
  draw: t("Remis", "Draw"),
});
const darkMode = matchMedia("(prefers-color-scheme: dark)");
const effectiveTheme = () =>
  theme === "system" ? (darkMode.matches ? "dark" : "light") : theme;
darkMode.onchange = () =>
  (document.documentElement.dataset.theme = effectiveTheme());
let pair = [], accounts, samples, download="./data.json"
function prepareAccounts() {
  const legacy=data.version===1
  const tags=legacy?data.history[0].players.map(p=>p.tag):data.active
  samples=data.history.map(s=>({time:s.time,players:new Map(s.players.map(p=>[p.tag,enrich(p)]))}))
  accounts=new Map()
  for (const tag of tags) {
    const p=samples.findLast(s=>s.players.has(tag))?.players.get(tag)
    if(p) accounts.set(tag,p)
  }
  if(!accounts.size) throw Error()
  C={...data.catalog}
  for(const s of samples)for(const p of s.players.values())Object.assign(C,p.roster)
  if(legacy){
    data.games=Object.fromEntries(tags.map((tag,i)=>[tag,data.games[i].map(g=>({...g,peers:{[tags[1-i]]:{relation:g.relation,other:g.other}}}))]))
    data.active=tags
  }
  let saved=[]
  try {saved=JSON.parse(pref("pair-"+data.demo)||"[]")}catch{}
  pair=Array.from(new Set([...(Array.isArray(saved)?saved:[]),...accounts.keys()])).filter(k=>accounts.has(k)).slice(0,2)
  choosePair()
}
function choosePair(){
  P=pair.map(tag=>accounts.get(tag))
  H=samples.map(s=>({time:s.time,players:pair.map(tag=>s.players.get(tag))})).filter(s=>s.players.some(Boolean))
  G=pair.map((tag,i)=>data.games[tag].map(g=>({...g,other:null,relation:"unknown",...g.peers?.[pair[1-i]]})))
}
function picker(){
  const labels=Object.fromEntries(Array.from(accounts,([tag,p])=>[tag,p.name+" · "+tag]))
  const selectors=pair.map((tag,i)=>control(i?t("Rywal","Rival"):t("Gracz","Player"),labels,tag,value=>{
    if(value===pair[1-i])pair.reverse()
    else pair[i]=value
    pref("pair-"+data.demo,JSON.stringify(pair))
    choosePair()
    render()
  }))
  const status=pair.map((tag,i)=>{
    const fresh=data.fresh?.[tag]
    const date=fresh?.profile
    const stale=date&&!data.demo&&Date.now()-Date.parse(date)>12*3600000
    return div("check",el("b","p"+i,accounts.get(tag).name),
      small(t("Profil ","Profile ")+(date?stamp(date):"—")+" · "+t("Bitwy ","Battles ")+(fresh?.log?stamp(fresh.log):"—")),
      stale?el("b","down",t("Starsze niż 12 h","Older than 12 h")):null)
  })
  return div("picker",...selectors,...status)
}
function allAccounts(){
  const list=Array.from(accounts.values()).sort((a,b)=>b.trophies-a.trophies)
  return panel(h(t("Wszystkie konta","All accounts")),
    table([t("Gracz","Player"),keys().trophies,keys().highestTrophies,keys().count,"Ranked"],
      list.map(p=>[button(p.name+" · "+p.tag,()=>{
        pair=[p.tag,...pair.filter(tag=>tag!==p.tag)].slice(0,2)
        pref("pair-"+data.demo,JSON.stringify(pair))
        choosePair()
        render()
      }),num(p.trophies),num(p.highestTrophies),p.count,num(p.rankedRank)])))
}
function leader(id){
  const list=Array.from(accounts.values()).filter(p=>Number.isFinite(p.roster[id]?.trophies))
  if(!list.length)return "—"
  const best=Math.max(...list.map(p=>p.roster[id].trophies))
  return t("Lider","Leader")+" · "+list.filter(p=>p.roster[id].trophies===best).map(p=>p.name).join(" / ")+" · "+num(best)
}

function shell() {
  document.documentElement.lang = lang;
  document.documentElement.dataset.theme = effectiveTheme();

  const labels = {
    home: t("Pulpit", "Overview"),
    vs: "1 vs 1",
    roster: t("Zadymiarze", "Brawlers"),
    planner:t("Planer","Planner"),
    ranked:"Ranked",
    history: t("Historia", "History"),
    battles: t("Bitwy", "Battles"),
    duo: t("Wspólna gra", "Duo"),
    pearl: "Pearl",
  };
  route = location.hash.slice(1).split("/")[0] || "home";
  if (!Object.hasOwn(labels, route)) route = "home";
  const nav = el(
    "nav",
    "",
    Object.entries(labels).map(([k, v]) =>
      link([icon(k), v], "#" + k, route === k ? "active" : ""),
    ),
  );
  const tools = row(
    control(
      t("Motyw", "Theme"),
      {
        system: t("Systemowy", "System"),
        light: t("Jasny", "Light"),
        dark: t("Ciemny", "Dark"),
      },
      theme,
      (x) => {
        pref("theme", (theme = x));
        shell();
      },
    ),
    button(lang === "pl" ? "EN" : "PL", () => {
      pref("lang", (lang = t("en", "pl")));
      if (H) render();
      else location.reload();
    }),
  );
  $("header").replaceChildren(
    div("bar", link([el("i", "", "ϟ"), "BST"], "#home", "brand"), nav, tools),
  );
  $("footer").replaceChildren(
    t(
      "Nieoficjalny projekt bez poparcia Supercell. Prawa do gry należą do Supercell. ",
      "Unofficial fan project, not endorsed by Supercell. Game rights belong to Supercell. ",
    ),
    link(
      "Supercell Fan Content Policy",
      "https://supercell.com/en/fan-content-policy/",
    ),
  );
  return labels[route];
}
function setupGuide() {
  const portal = link("Supercell", "https://developer.brawlstars.com/");
  portal.referrerPolicy = "no-referrer";
  const item = (...parts) => el("li", "", ...parts);
  return el(
    "details", "setup-guide",
    el("summary", "", t("Jak śledzić własne konto?", "How do I track my own account?")),
    el("p", "", t(
      "To demo używa fikcyjnych danych. Do własnych pomiarów uruchom BST na swoim komputerze. Nigdy nie wpisuj tutaj klucza API.",
      "This demo uses fictional data. Run BST on your own computer to track real accounts. Never enter an API key here.",
    )),
    el("ol", "",
      item(t("Otwórz README.md w publicznym repozytorium BST. Wykonaj kroki 1 i 2 z OPERATIONS.md, aby zainstalować kolektor.",
             "Open README.md in the public BST repository. Follow steps 1 and 2 in OPERATIONS.md to install the collector.")),
      item(t("W portalu ", "Sign in to the "), portal, t(
        " zaloguj się i utwórz własny klucz dla publicznego adresu IP kolektora.",
        " developer portal and create a key for your collector’s public IP address.")),
      item(t("W kroku 3 zapisz klucz w ukrytym monicie Fish poza repozytorium i wpisz tagi do prywatnego players.json.",
             "In step 3, save the key outside the repository using the hidden Fish prompt and add tags to your private players.json.")),
      item(t("W kroku 4 pobierz dane i otwórz lokalny podgląd. Krok 5 włącza automatyczne pomiary. Hosting jest opcjonalny.",
             "In step 4, sync and open the local preview. Step 5 enables scheduled updates. Hosting is optional.")),
    ),
  );
}
function render() {
  const title = shell();
  document.title = title + " • Brawl Stars Tracker";
  root.replaceChildren(
    div(
      "status",
      data.demo
        ? el("b", "demo", t("DEMO • DANE SYNTETYCZNE", "DEMO • SYNTHETIC DATA"))
        : null,
      small(
        t("Ostatnia pełna synchronizacja • ", "Last complete sync • ") +
          (data.complete?stamp(data.complete)+" · Europe/Warsaw":"—"),
      ),
      link("JSON ↓", download),
    ),
    data.demo && route === "home" ? setupGuide() : "",
    picker(),
    el("h1", "", title),
  );
  if(data.failures)root.append(div("warning",t("Niepełna synchronizacja. Brak odpowiedzi: ","Partial sync. Missing responses: ")+data.failures))
  for(const tag of data.active)if(!accounts.has(tag))root.append(div("warning",tag+" · "+t("Brak pomiarów","No profile samples")))
  if(P.length<2 && ["vs","duo"].includes(route)){root.append(panel(t("Dodaj drugiego gracza, aby porównać konta.","Add a second player to compare accounts.")));return}
  ({
    planner,ranked,
    home,
    vs,
    roster,
    history: timeline,
    battles: () => battles(),
    duo: () => battles(true),
    pearl: () => detail(16000072, true),
  })[route]();
}
const field = (p, k, id) => (id ? p?.roster[id]?.[k] : p?.[k]);
const change = (i, k = "trophies", id = null, d = null, list = H) => {
  list=list.filter(s=>s.players[i])
  if(!list.length)return null
  const last = list.at(-1),
    first =
      d === "all"
        ? list[0]
        : d
          ? list.findLast((x) => day(x.time) === shift(day(last.time), -d))
          : list.at(-2);
  return first && first !== last
    ? diff(field(last.players[i], k, id), field(first.players[i], k, id))
    : null;
};
function chart(list, k = "trophies", id = null) {
  if (!list.length) return empty();
  const read = (x) =>
    k === "gap"
      ? [diff(...x.players.map((p) => field(p,"trophies",id)))]
      : x.players.map((p) => field(p, k, id));
  const points = list.map(read),
    all = points.flat().filter(Number.isFinite);
  if (!all.length) return empty();
  const lo = Math.min(...all),
    hi = Math.max(...all),
    start = Date.parse(list[0].time),
    span = Date.parse(list.at(-1).time) - start;
  const width = matchMedia("(max-width:600px)").matches ? 350 : 780,
    left = 60;
  const X = (i) =>
    left +
    ((width - left - 15) * (Date.parse(list[i].time) - start)) / (span || 1);
  const Y = (y) => (hi === lo ? 102 : 180 - (154 * (y - lo)) / (hi - lo));
  const plot = svg("svg", {
    viewBox: "0 0 " + width + " 215",
    class: "plot",
    role: "img",
    "aria-label": keys()[k] || t("Przewaga", "Lead"),
  });
  for (let i = 0; i <= (hi === lo ? 0 : 4); i++) {
    const v = lo + ((hi - lo) * i) / 4;
    plot.append(
      svg("line", {
        x1: left,
        x2: width - 10,
        y1: Y(v),
        y2: Y(v),
        stroke: "currentColor",
        opacity: 0.14,
        "stroke-dasharray": "4 4",
      }),
      svg("text", { x: 0, y: Y(v) + 4 }, num(v)),
    );
  }
  const step = Math.max(1, Math.ceil(list.length / (width < 400 ? 3 : 6)));
  for (let i = 0; i < list.length; i += step)
    plot.append(
      svg(
        "text",
        { x: Math.min(X(i) - 15, width - 42), y: 206 },
        day(list[i].time).slice(5),
      ),
    );
  const labels = k === "gap" ? [names().join(" − ")] : names();
  const readout = div("readout");
  readout.setAttribute("aria-live", "polite");
  const marker = svg("line", {
    y1: 10,
    y2: 185,
    stroke: "currentColor",
    opacity: 0.4,
  });
  plot.append(marker);
  labels.forEach((name, j) => {
    let prev;
    points.forEach((pair, i) => {
      const v = pair[j],
        color = "var(--p" + j + ")";
      if (v != null) {
        if (
          prev != null &&
          Date.parse(list[i].time) - Date.parse(list[i - 1].time) < 36 * 3600000
        )
          plot.append(
            svg("line", {
              x1: X(i - 1),
              x2: X(i),
              y1: Y(prev),
              y2: Y(v),
              stroke: color,
              "stroke-width": 3,
            }),
          );
        plot.append(svg("circle", { cx: X(i), cy: Y(v), r: 3, fill: color }));
      }
      prev = v;
    });
  });
  function show(i) {
    marker.setAttribute("x1", X(i));
    marker.setAttribute("x2", X(i));
    readout.replaceChildren(
      small(stamp(list[i].time)),
      ...labels.map((n, j) => el("b", "p" + j, n + "  " + num(points[i][j]))),
    );
  }
  const range = el("input");
  range.type = "range";
  range.min = 0;
  range.max = list.length - 1;
  range.value = list.length - 1;
  range.setAttribute("aria-label", t("Pomiar", "Sample"));
  range.oninput = () => show(+range.value);
  plot.onpointermove = (e) => {
    let x =
      ((e.clientX - plot.getBoundingClientRect().left) * width) /
      plot.getBoundingClientRect().width;
    let i = 0;
    while (i + 1 < points.length && x > (X(i) + X(i + 1)) / 2) i++;
    range.value = i;
    show(i);
  };
  show(list.length - 1);
  return div(
    "",
    readout,
    plot,
    range,
    el(
      "details",
      "",
      el("summary", "", t("Tabela pomiarów", "Data table")),
      table(
        [t("Pomiar", "Sample"), ...labels],
        list.map((x, i) => [stamp(x.time), ...points[i].map(num)]),
      ),
    ),
  );
}
function periods(id) {
  return table(
    ["Δ", ...names()],
    [
      [null, t("Od poprzedniego", "Previous")],
      [1, "1 d"],
      [7, "7 d"],
      [30, "30 d"],
      ["all", t("Od początku", "Since start")],
    ].map(([d, n]) => [
      n,
      ...P.map((_, i) => delta(change(i, "trophies", id, d))),
    ]),
  );
}
function duel() {
  return div(
    P.length===1?"duel solo":"duel",
    P.map((p, i) =>
      div(
        "fighter f" + i,
        badge(p.icon, p.name, "p"),
        div(
          "",
          small(p.tag),
          el("h2", "", p.name),
          div("score", icon("cup"), num(p.trophies)),
          row(
            delta(change(i)),
            small(" • " + t("Rekord ", "Peak ") + num(p.highestTrophies)),
          ),
        ),
      ),
    ),
    P.length===2?div(
      "versus",
      bold("VS"),
      el("span", "", num(Math.abs(P[0].trophies - P[1].trophies))),
    ):null,
  );
}
function distribution(p) {
  return div(
    "bars",
    Array.from(Map.groupBy(Object.values(p.roster), (x) => x.power))
      .sort(([a], [b]) => a - b)
      .map(([v, list]) => {
        let meter = el("progress");
        meter.max = p.count;
        meter.value = list.length;
        return row("⚡ " + num(v), meter, bold(list.length));
      }),
  );
}
const sorted = (p, k) =>
  Object.values(p.roster)
    .filter((x) => x[k] != null)
    .sort((a, b) => b[k] - a[k]);
const bLink = (id) => link(bname(id), "#roster/" + id);
function compare() {
  return table(
    [t("Statystyka", "Stat"), ...names(), "Δ"],
    Object.entries(keys())
      .filter(([k]) => P.some((p) => p[k] != null))
      .map(([k, label]) => {
        let a = P.map((p) => p[k]);
        return [
          label,
          ...a.map((v, i) =>
            el(
              "b",
              v != null && a[1 - i] != null && v > a[1 - i] ? "p" + i : "",
              num(v),
            ),
          ),
          delta(diff(...a)),
        ];
      }),
  );
}
function home() {
  root.append(
    duel(),
    allAccounts(),
    div(
      "wide",
      panel(h(t("Wyścig pucharowy", "Trophy race")), chart(H.slice(-30))),
      panel(
        h(t("Zmiany pucharów", "Trophy changes")),
        periods(),
        small(
          t(
            "Porównujemy zapisane dni. Kreska oznacza brak pomiaru.",
            "Recorded days only. A dash means no sample.",
          ),
        ),
      ),
    ),
    grid(
      P.map((p, i) => {
        const prev = H.filter(s=>s.players[i]).at(-2)?.players[i];
        const changes = Object.entries(keys())
          .filter(([k]) => change(i, k))
          .map(([k, label]) => row(label, delta(change(i, k))));
        const picks = sorted(p, "trophies")
          .filter((x) => change(i, "trophies", x.id))
          .sort(
            (a, b) =>
              Math.abs(change(i, "trophies", b.id)) -
              Math.abs(change(i, "trophies", a.id)),
          );
        return panel(
          el("h2", "p" + i, p.name),
          row(
            p.club === null ? t("Bez klubu", "No club") : num(p.club),
            " • ",
            num(p.count) +
              " / " +
              Object.keys(data.catalog).length +
              " • " +
              pct((100 * p.count) / Object.keys(data.catalog).length),
          ),
          h(t("Od poprzedniego pomiaru", "Since previous sample")),
          prev
            ? div(
                "chips",
                changes,
                picks
                  .slice(0, 3)
                  .map((x) =>
                    row(bLink(x.id), delta(change(i, "trophies", x.id))),
                  ),
                prev.club !== p.club
                  ? row(num(prev.club) + " → " + num(p.club))
                  : null,
              )
            : empty(),
          h(t("Najwięcej pucharów", "Most trophies")),
          sorted(p, "trophies")
            .slice(0, 3)
            .map((x) =>
              div(
                "top",
                badge(x.id, x.name),
                bLink(x.id),
                bold(num(x.trophies)),
              ),
            ),
          h(t("Poziomy mocy", "Power levels")),
          distribution(p),
          h(t("Rozkład pucharów","Trophy distribution")),
          row(...[0,500,750,1000].map((lo,n)=>lo+"–"+([499,749,999,"∞"][n])+" · "+values(Object.values(p.roster),"trophies").filter(v=>v>=lo&&v<([500,750,1000,Infinity][n])).length)),
        );
      }),
    ),
    panel(h(t("Konta i wyposażenie", "Accounts & equipment")), compare()),
  );
}
function vs() {
  root.append(
    duel(),
    competition(),
    panel(h(names().join(" − ")), chart(H, "gap")),
    panel(h(t("Porównanie kont", "Account comparison")), compare()),
    grid(
      P.map((p, i) => {
        const advantages = Object.values(p.roster)
          .map((x) => [x.id, diff(x.trophies, P[1 - i].roster[x.id]?.trophies)])
          .filter((x) => x[1] > 0)
          .sort((a, b) => b[1] - a[1]);
        return panel(
          el("h2", "p" + i, p.name),
          h(t("Największe przewagi", "Biggest leads")),
          advantages.length
            ? advantages
                .slice(0, 5)
                .map(([id, d]) => div("top", bLink(id), delta(d)))
            : empty(),
          h(t("Moc", "Power")),
          distribution(p),
          h(t("Wybory i skuteczność", "Picks and performance")),
          breakdown(G[i], (g) => bname(g.pick)),
          performance(H, i),
        );
      }),
    ),
    notice(),
  );
}
function performance(list, i, id) {
  list=list.filter(s=>s.players[i]&&(!id||s.players[i].roster[id]))
  if(!list.length)return empty()
  const elapsed =
    (Date.parse(list.at(-1).time) - Date.parse(list[0].time)) / 86400000;
  const diffs = list
    .slice(1)
    .map((s, j) => [
      day(s.time),
      diff(
        field(s.players[i], "trophies", id),
        field(list[j].players[i], "trophies", id),
      ),
    ])
    .filter((x) => x[1] != null)
    .sort((a, b) => b[1] - a[1]);
  const net = change(i, "trophies", id, "all", list);
  return div(
    "",
    h(t("Tempo • puchary", "Pace • trophies")),
    row(
      "Δ",
      delta(net),
      t("Na dobę", "Per day"),
      delta(elapsed && net != null ? net / elapsed : null),
    ),
    diffs.length
      ? div(
          "",
          [diffs[0], diffs.at(-1)].map(([d, n], j) =>
            row(j ? t("Min.", "Min.") : t("Maks.", "Max."), d, delta(n)),
          ),
        )
      : null,
  );
}
function timeline() {
  let end = day(H.at(-1).time),
    start = day(H[0].time),
    k = "trophies",
    id = "";
  const result = div(""),
    filters = div("filters");
  function draw() {
    const list = H.filter((s) => day(s.time) >= start && day(s.time) <= end);
    const options = id
      ? {
          trophies: keys().trophies,
          power: t("Moc", "Power"),
          highestTrophies: keys().highestTrophies,
          rank: "rank",
          ...(P.length===2?{gap:t("Przewaga","Lead")}:{}) ,
        }
      : { trophies: keys().trophies, ...(P.length===2?{gap:t("Przewaga","Lead")}:{}), ...keys() };
    filters.replaceChildren(
      ...[7, 14, 30, 90, 0].map((n) =>
        button(n ? n + " d" : t("Całość", "All"), () => {
          end = day(H.at(-1).time);
          start = n ? shift(end, 1 - n) : day(H[0].time);
          draw();
        }),
      ),
      input(t("Od", "From"), "date", start, (x) => {
        start = x;
        draw();
      }),
      input(t("Do", "To"), "date", end, (x) => {
        end = x;
        draw();
      }),
      control(
        t("Obiekt", "Subject"),
        {
          ...Object.fromEntries(Object.values(C).map((x) => [x.id, x.name])),
          "": t("Konta", "Accounts"),
        },
        id,
        (x) => {
          id = x;
          k = "trophies";
          draw();
        },
      ),
      control(t("Miara", "Metric"), options, k, (x) => {
        k = x;
        draw();
      }),
    );
    if (!list.length) {
      result.replaceChildren(empty());
      return;
    }
    const days =
      (Date.parse(day(list.at(-1).time)) - Date.parse(day(list[0].time))) /
        86400000 +
      1;
    const before = H.filter(
      (s) =>
        day(s.time) >= shift(day(list[0].time), -days) &&
        day(s.time) < day(list[0].time),
    );
    const periods = [list, before].filter((a) => a.length);
    result.replaceChildren(
      panel(h(options[k]), chart(list, k, id)),
      panel(
        h(
          t(
            "Okres i poprzednie okno • Δ pucharów",
            "Period and previous window • trophy change",
          ),
        ),
        table(
          [t("Zapisy", "Records"), ...names()],
          periods.map((a) => [
            day(a[0].time) + " – " + day(a.at(-1).time),
            ...P.map((_, i) => delta(change(i, "trophies", id, "all", a))),
          ]),
        ),
      ),
      grid(
        P.map((p, i) =>
          panel(
            el("h2", "p" + i, p.name),
            performance(list, i, id),
            h(t("Zmiany klubu", "Club changes")),
            list.filter(s=>s.players[i])
              .filter(
                (s, j, rows) =>
                  !j || s.players[i].club !== rows[j - 1].players[i].club,
              )
              .map((s) => row(day(s.time), num(s.players[i].club))),
          ),
        ),
      ),
      small(
        t(
          "Ekstrema dotyczą zmian między kolejnymi zapisami. Spadki mogą wynikać z resetów.",
          "Extremes use consecutive records. Drops can reflect resets.",
        ),
      ),
    );
  }
  draw();
  root.append(filters, result);
}
function roster() {
  const id = Number(location.hash.split("/")[1]);
  if (C[id]) return detail(id);
  let q = "",
    access = "all",
    mode = "grid",
    sort = "trophies",
    i = 0,
    min = 0,
    power = 0,
    games = 0,
    wr = 0;
  const area = div("");
  const items = Object.values(C).map((x) => {
    const picks = P.map((p) => p.roster[x.id]);
    const samples = G.map((g) => stats(g.filter((m) => m.pick === x.id)));
    return { ...x, picks, samples };
  });
  function draw() {
    const list = items.filter(
      (x) =>
        x.name.toLowerCase().includes(q.toLowerCase()) &&
        {
          all: true,
          both: x.picks.every(Boolean),
          only: x.picks[i] && !x.picks[1 - i],
          owned: x.picks[i],
          missing: !x.picks[i],
        }[access] &&
        (!min || x.picks[i]?.trophies >= min) &&
        (!power || x.picks[i]?.power >= power) &&
        (!games || x.samples[i].games >= games) &&
        (!wr || x.samples[i].wr >= wr),
    );
    const value = (x) =>
      ({
        gap: diff(x.picks[i]?.trophies, x.picks[1 - i]?.trophies),
        progress: change(i, "trophies", x.id),
        ...x.picks[i],
        ...x.samples[i],
      })[sort] ?? -Infinity;
    list.sort((a, b) =>
      sort === "name" ? a.name.localeCompare(b.name) : value(b) - value(a),
    );
    const info = (x, j) => {
      const b = x.picks[j],
        s = x.samples[j];
      return div(
        "pick",
        el("b", "p" + j, P[j].name),
        b
          ? row(
              icon("cup"),
              num(b.trophies) + " / " + num(b.highestTrophies),
              delta(change(j, "trophies", x.id)),
              "⚡ " + num(b.power),
            )
          : small(t("Poza kolekcją", "Not in collection")),
        small(
          s.games +
            " " +
            t("bitew", "battles") +
            " • " +
            pct(s.wr) +
            " (n=" +
            s.n +
            ")",
        ),
      );
    };
    area.replaceChildren(
      !list.length
        ? empty()
        : mode === "grid"
          ? div(
              "cards",
              list.map((x) =>
                link(
                  [
                    row(badge(x.id, x.name), h(x.name)),
                    small(leader(x.id)),
                    ...P.map((_, j) => info(x, j)),
                  ],
                  "#roster/" + x.id,
                  "panel card",
                ),
              ),
            )
          : panel(
              table(
                [t("Postać", "Brawler"), ...names(), "Δ"],
                list.map((x) => [
                  bLink(x.id),
                  ...P.map((_,j)=>info(x,j)),
                  delta(diff(...x.picks.map((b) => b?.trophies))),
                ]),
              ),
            ),
    );
  }
  const search = input(t("Szukaj", "Search"), "search", "", () => {});
  search.lastChild.oninput = (e) => {
    q = e.target.value;
    draw();
  };
  root.append(
    div(
      "filters",
      search,
      control(t("Gracz", "Player"), names(), i, (v) => {
        i = +v;
        draw();
      }),
      control(
        t("Kolekcja", "Ownership"),
        {
          all: t("Wszyscy", "All"),
          both: t("Obaj", "Both"),
          owned: t("Posiadane", "Owned"),
          only: t("Tylko ten gracz", "Exclusive"),
          missing: t("Brak", "Missing"),
        },
        access,
        (v) => {
          access = v;
          draw();
        },
      ),
      input("Min. 🏆", "number", 0, (v) => {
        min = +v;
        draw();
      }),
      input("Min. ⚡", "number", 0, (v) => {
        power = +v;
        draw();
      }),
      input(t("Min. bitew", "Min. games"), "number", 0, (v) => {
        games = +v;
        draw();
      }),
      input("Min. WR %", "number", 0, (v) => {
        wr = +v;
        draw();
      }),
      control(
        t("Sortuj", "Sort"),
        {
          trophies: keys().trophies,
          name: t("Nazwa", "Name"),
          power: t("Moc", "Power"),
          progress: t("Zmiana", "Change"),
          gap: t("Przewaga", "Lead"),
          games: t("Bitwy", "Battles"),
          wr: "Win rate",
        },
        sort,
        (v) => {
          sort = v;
          draw();
        },
      ),
      control(
        t("Widok", "View"),
        { grid: t("Siatka", "Grid"), table: t("Tabela", "Table") },
        mode,
        (v) => {
          mode = v;
          draw();
        },
      ),
    ),
    area,
    notice(),
  );
  draw();
}
function detail(id, fav = false) {
  const name = bname(id),
    top = div(
      "spot",
      badge(id, name),
      div("", small(fav ? P[0].name : "#" + id), el("h2", "", name)),
    );
  if (!fav)root.append(link(t("← Zadymiarze","← Brawlers"),"#roster"));
  {
    const key = goalKey(id),
      score = P[0].roster[id]?.trophies;
    const meter = el("progress"),
      label = bold("");
    function goal(v) {
      if (Number.isSafeInteger(+v) && +v > 0) {
        pref(key, v);
        meter.max = +v;
        label.textContent = num(score) + " / " + num(+v)+(score==null?"":" · "+t("brakuje ","left ")+num(Math.max(0,+v-score)));
      } else label.textContent = "—";
    }
    if (score != null) meter.value = score;
    const value = pref(key) || (fav?1500:"");
    goal(value);
    top.append(
      div(
        "goal",
        input(t("Cel pucharowy", "Trophy goal"), "number", value, goal),
        meter,
        label,
      ),
    );
  }
  root.append(
    top,
    row(small(leader(id)),link(t("Planer","Planner"),"#planner")),
    grid(
      P.map((p, i) => {
        const b = p.roster[id];
        return panel(
          el("h2", "p" + i, p.name),
          b
            ? div(
                "",
                row(
                  icon("cup"),
                  bold(num(b.trophies)),
                  keys().highestTrophies,
                  num(b.highestTrophies),
                  "⚡ " + num(b.power),
                  "rank " + num(b.rank),
                ),
                gear.map((k) =>
                  div(
                    "top",
                    small(keys()[k]),
                    b[k]
                      ? b[k]
                          .map((x) => x.name + (x.level ? " " + x.level : ""))
                          .join(", ") || "0"
                      : "—",
                  ),
                ),
                performance(H, i, id),
              )
            : empty(),
        );
      }),
    ),
    div(
      "wide",
      panel(h(keys().trophies), chart(H, "trophies", id)),
      panel(h("Δ"), periods(id)),
    ),
    h(t("Zarejestrowane bitwy", "Recorded battles")),
  );
  battles(false, id);
}
const notice = () =>
  div(
    "notice",
    t(
      "Tylko zarejestrowane bitwy. Okresowy odczyt może pomijać mecze. WR = zwycięstwa / znane wyniki z remisami. Małe próby nie świadczą o przewadze.",
      "Recorded matches only. Periodic collection can miss games. WR = wins / known outcomes including draws. Small samples do not establish an advantage.",
    ),
  );
function breakdown(list, key, rank = false) {
  const groups = group(list, key).sort((a, b) =>
    rank
      ? (b[1].wr ?? -1) - (a[1].wr ?? -1) || b[1].games - a[1].games
      : b[1].games - a[1].games,
  );
  return groups.length
    ? table(
        ["", "N", "WR", "n", "Δ", "μ", "n Δ"],
        groups.map(([label, s]) => [
          label || "—",
          s.games,
          pct(s.wr),
          s.n,
          delta(s.net),
          delta(s.per),
          s.nc,
        ]),
      )
    : empty();
}
function summary(list) {
  const s = stats(list);
  const metrics = [
    [t("Bitwy", "Battles"), s.games],
    ["WR", pct(s.wr) + " / " + s.n],
    [t("W • P • R", "W • L • D"), [s.wins, s.loss, s.draw].join(" • ")],
    [t("Serie W / P", "Streaks W / L"), s.best + " / " + s.worst],
    ["Δ 🏆", delta(s.net)],
    ["μ 🏆 • n=" + s.nc, delta(s.per)],
    ["Star Player", s.ns ? s.star + " / " + s.ns : "—"],
    [t("Czas (min)", "Time (min)"), s.nt ? num(s.seconds / 60) : "—"],
    ["μ s • n=" + s.nt, num(s.duration)],
  ];
  for (const [k, l] of Object.entries({
    kills: t("Eliminacje", "Kills"),
    deaths: t("Zgony", "Deaths"),
    damage: t("Obrażenia", "Damage"),
    healing: t("Leczenie", "Healing"),
  })) {
    const v = values(list, k);
    if (v.length) metrics.push(["μ " + l + " • n=" + v.length, num(mean(v))]);
  }
  return div(
    "metrics",
    metrics.map(([l, v]) => div("metric", small(l), bold(v))),
  );
}
function battles(duo = false, id = null) {
  let i = 0,
    filter = { relation: duo ? "together" : "", pick: id ? String(id) : "" },
    limit = 30;
  const filters = div("filters"),
    area = div(""),
    all = t("Wszystkie", "All"),
    mode = t("Tryb", "Mode"),
    map = t("Mapa", "Map"),
    pick = t("Postać", "Brawler");
  function draw() {
    const games = G[i];
    const options = (k, f = (x) => x) =>
      Object.fromEntries(
        games.filter((g) => g[k] != null).map((g) => [g[k], f(g[k])]),
      );
    const controls = {
      relation: [t("Relacja", "Relation"), rel()],
      mode: [mode, options("mode")],
      map: [map, options("map")],
      result: [
        t("Wynik", "Result"),
        options("result", (x) => results()[x] || x),
      ],
      pick: [pick, options("pick", bname)],
    };
    filters.replaceChildren(
      control(t("Perspektywa", "Perspective"), names(), i, (v) => {
        i = +v;
        filter = {
          relation: duo ? "together" : "",
          pick: id ? String(id) : "",
        };
        draw();
      }),
      ...Object.entries(controls)
        .filter(([k]) => !id || k !== "pick")
        .map(([k, [label, opts]]) =>
          control(label, { "": all, ...opts }, filter[k] || "", (v) => {
            filter[k] = v;
            limit = 30;
            draw();
          }),
        ),
    );
    const test = (g, skip) =>
      Object.entries(filter).every(
        ([k, v]) => !v || k === skip || String(g[k]) === v,
      );
    const list = select(games, (g) => test(g)),
      base = select(games, (g) => test(g, "relation"));
    const groupCard = (label, key, items = list) =>
      panel(h(label), breakdown(items, key, true));
    const gaps = games.filter((g) => g.gap);
    area.replaceChildren(
      gaps.length
        ? div(
            "warning",
            t("Możliwa luka przed ", "Possible gap before ") +
              gaps.map((g) => day(g.time)).join(", "),
          )
        : null,
      groupCard(
        t(
          "Razem i osobno • wszystkie relacje",
          "Together vs apart • all relations",
        ),
        (g) => rel()[g.relation],
        base,
      ),
    );
    if (!list.length) {
      area.append(empty());
      return;
    }
    const combo = (ids) => ids?.map(bname).sort().join(" + ") || "—";
    const paired = list.filter((g) => g.relation === "together");
    const blocks = [
      groupCard(mode, (g) => g.mode),
      groupCard(map, (g) => g.map),
      groupCard(pick, (g) => bname(g.pick)),
      groupCard(t("Nasz skład", "Our team"), (g) => combo(g.team)),
      groupCard(t("Przeciwnicy", "Opposing lineup"), (g) => combo(g.enemies)),
    ];
    const opposition = list.flatMap((g) =>
      Array.from(new Set(g.enemies || []), (id) => ({ ...g, opponent: id })),
    );
    if (opposition.length)
      blocks.push(
        groupCard(
          t("Przeciw postaci", "Against brawler"),
          (g) => bname(g.opponent),
          opposition,
        ),
      );
    if (paired.length && P.length===2)
      blocks.push(
        groupCard(P[1 - i].name, (g) => bname(g.other), paired),
        groupCard(
          t("Duety", "Pairs"),
          (g) => bname(g.pick) + " + " + bname(g.other),
          paired,
        ),
      );
    const ranks = list.filter((g) => g.rank != null);
    if (ranks.length)
      blocks.push(
        groupCard(t("Miejsca", "Placements"), (g) => "#" + g.rank, ranks),
      );
    const runs = sessions(list).reverse();
    blocks.push(
      panel(
        h(
          t(
            "Sesje • szacunek do 30 min przerwy",
            "Sessions • estimated, ≤30 min gaps",
          ),
        ),
        table(
          ["", "N", "WR", "n", "Δ"],
          runs.map((a) => {
            let s = stats(a);
            return [stamp(a[0].time), s.games, pct(s.wr), s.n, delta(s.net)];
          }),
        ),
      ),
    );
    area.append(
      summary(list),
      small(
        t(
          "N = bitwy • n = znane wyniki • Δ = suma pucharów • μ = średnia • n Δ = znane zmiany. Grupy od najwyższego WR.",
          "N = games • n = outcomes • Δ = trophy sum • μ = mean • n Δ = known changes. Groups by descending WR.",
        ),
      ),
      grid(blocks),
      panel(
        h(t("Dziennik", "Match log")),
        table(
          [
            t("Czas", "Time"),
            pick,
            mode,
            map,
            t("Wynik", "Outcome"),
            "Δ",
            "s",
            "★",
            t("Relacja", "Relation"),
            "type",
          ],
          list
            .slice(-limit)
            .reverse()
            .map((g) => [
              stamp(g.time),
              bname(g.pick),
              g.mode,
              g.map,
              results()[g.result] ?? g.result ?? (g.rank ? "#" + g.rank : "—"),
              delta(g.trophyChange),
              g.duration,
              g.star == null ? "—" : g.star ? "★" : "·",
              rel()[g.relation],
              g.type,
            ]),
        ),
        list.length > limit
          ? button(t("Więcej", "More"), () => {
              limit += 30;
              draw();
            })
          : null,
      ),
    );
  }
  root.append(notice(), filters, area);
  draw();
}
async function start() {
  shell();
  const response = await fetch("./data.json", { cache: "no-cache" });
  if (!response.ok) throw Error();
  data = await response.json();
  if(data.encoding==="gzip"){
    if(!Number.isInteger(data.parts)||data.parts<1||data.parts>4)throw Error()
    const parts=[]
    for(let i=0;i<data.parts;i++){
      const part=await fetch("./part-"+i+".bin",{cache:"no-store"})
      if(!part.ok)throw Error()
      parts.push(await part.arrayBuffer())
    }
    const decoded=await new Response(new Blob(parts).stream().pipeThrough(new DecompressionStream("gzip"))).blob()
    download=URL.createObjectURL(decoded.slice(0,decoded.size,"application/json"))
    data=JSON.parse(await decoded.text())
  }
  if (
    ![1,2].includes(data.version) ||
    typeof data.demo !== "boolean" ||
    !Array.isArray(data.history)
  )
    throw Error();
  if (!data.history.length) {
    root.replaceChildren(empty());
    return;
  }
  assets = new Set(
    await fetch("./art.json")
      .then((r) => r.json())
      .catch(() => []),
  );
  prepareAccounts()
  render();
  matchMedia("(max-width:600px)").onchange = () => {
    if (document.querySelector(".plot")) render();
  };
  window.onhashchange = () => {
    render();
    window.scrollTo(0, 0);
  };
}
start().catch(() =>
  root.replaceChildren(
    panel(
      t("Nie udało się odczytać danych.", "Unable to load data."),
      button(t("Ponów", "Retry"), () => location.reload()),
    ),
  ),
);

function competition(){
  const since=shift(day(H.at(-1).time),-6)
  const {rows,wins,losses,ties,deficit,reverse}=rivalry(C,P,H,since)
  const area=div(""), filters=div("filters")
  let query="", group="all", order="need"
  const cell=p=>p?num(p.trophies):t("Poza kolekcją","Locked")
  function draw(){
    const list=rows.filter(r=>r.name.toLowerCase().includes(query)&&({
      all:true, mine:r.gap>0, behind:r.gap<0, ties:r.gap===0, race:r.need>0,
      missing:r.gap==null, taken:r.takeover
    })[group])
    const weight=r=>({need:r.need>0?r.need:Infinity,reverse:r.reverse>0?r.reverse:Infinity,
      gap:r.gap??Infinity,progress:r.progress==null?Infinity:-r.progress})[order]
    list.sort((a,b)=>weight(a)-weight(b)||a.name.localeCompare(b.name))
    area.replaceChildren(list.length?table([t("Postać","Brawler"),...names(),"Δ",
      t("Brakuje","Needed")+" · "+P[0].name,t("Brakuje","Needed")+" · "+P[1].name,
      t("Zmiana Δ · 7 dni","Δ change · 7 days"),t("Przejęcie przez rywala","Rival took lead")],
      list.map(r=>[bLink(r.id),...r.picks.map(cell),delta(r.gap),num(r.need),num(r.reverse),
        delta(r.progress),r.takeover?stamp(r.takeover):"—"])):empty())
  }
  const search=input(t("Szukaj","Search"),"search","",()=>{})
  search.lastChild.oninput=e=>{query=e.target.value.toLowerCase();draw()}
  filters.append(search,control(t("Pokaż","Show"),{all:t("Wszystkie","All"),mine:P[0].name+" +",
    behind:P[1].name+" +",ties:t("Remisy","Ties"),race:t("Do wyprzedzenia","Overtake"),
    missing:t("Bez porównania","Not comparable"),taken:t("Przejęte • 7 dni","Overtaken • 7 days")},
    group,v=>{group=v;draw()}),control(t("Sortuj","Sort"),{need:t("Najłatwiejsze","Easiest")+" · "+P[0].name,
      reverse:t("Najłatwiejsze","Easiest")+" · "+P[1].name,gap:t("Różnica","Difference"),progress:t("Progres","Progress")},
      order,v=>{order=v;draw()}))
  draw()
  const metric=(title,x)=>div("metric",small(title),bold(num(x)))
  return panel(h(t("Przewaga na postaciach","Brawler leads")),
    div("metrics",metric(P[0].name,wins),metric(t("Remisy","Ties"),ties),metric(P[1].name,losses),
      metric(t("Bez porównania","Not comparable"),rows.length-wins-ties-losses),
      metric("🏆 "+P[0].name+" · "+t("deficyt","deficit"),deficit),
      metric("🏆 "+P[1].name+" · "+t("deficyt","deficit"),reverse)),
    small(t("Deficyt sumuje brakujące puchary do przewagi +1 na wspólnych postaciach. Remis kosztuje 1. Δ = gracz − rywal. Przejęcie oznacza przejście od Δ ≥ 0 do Δ < 0 między wspólnymi zapisami. Porównanie bieżące używa ostatnich dostępnych profili.",
      "Deficit adds the trophies needed for a one-trophy lead on comparable picks. A tie costs 1. Δ = player − rival. Takeovers move from Δ ≥ 0 to Δ < 0 between shared samples. Current scores use the last available profiles.")),
    filters,area)
}

function ranked(){
  root.append(div("notice",data.demo?t("Przykładowe rangi, punkty i sezony. Dane syntetyczne.","Sample ranks, points and seasons. Synthetic data."):
    t("Tylko pola przekazane przez API. Kreska oznacza brak danych. Nie ustalamy ligi z typu bitwy ani resetu ze spadku punktów.",
    "Only available API fields. A dash means unavailable. Match type and point drops do not establish ranks or resets.")))
  root.append(grid(P.map((p,i)=>{
    const history=H.map(s=>s.players[i]).filter(Boolean)
    const groups=rankedSeasons(history.filter(p=>p.rankedRank!=null||p.rankedPoints!=null))
    return panel(el("h2","p"+i,p.name),row("Ranked",bold(num(p.rankedRank)),
      keys().highestRankedRank,bold(num(p.highestRankedRank)),keys().rankedPoints,bold(num(p.rankedPoints))),
      groups.length?table([t("Sezon","Season"),"N",t("Maks. ranga","Peak rank"),t("Maks. pkt","Peak pts"),"Δ"],
        groups.map(g=>[num(g.season),g.count,num(g.best),num(g.peak),delta(g.change)])):
        div("empty",t("Brak historii Ranked w odpowiedziach API.","No Ranked history in API responses.")))
  })),small(t("N to liczba zapisów. Maksima pochodzą z archiwum, Δ porównuje skrajne znane punkty grupy. Grupujemy po ID sezonu. Bez ID okres jest nieznany.",
    "N counts samples. Peaks are observed values, Δ compares first and last known points in each group. Missing season IDs share an unknown period.")))
  for(const k of ["rankedRank","rankedPoints"])root.append(panel(h(keys()[k]),chart(H,k)))
}

const goalKey=id=>"goal-"+data.demo+"-"+pair[0]+"-"+id
function planner(){
  const key="plan-"+data.demo+"-"+pair[0]
  let settings={focus:"collection",minPower:9}
  try{Object.assign(settings,JSON.parse(pref(key)||"{}"))}catch{}
  const controls=div("filters"),area=div("")
  const options={collection:t("Kolekcja","Collection"),goals:t("Cele pucharowe","Trophy targets"),rank:"Ranked"}
  if(pair.length>1)options.duel=t("Wyprzedź","Beat")+" · "+P[1].name
  if(!Object.hasOwn(options,settings.focus))settings.focus="collection"
  const save=()=>{pref(key,JSON.stringify(settings));draw()}
  controls.append(control(t("Priorytet","Focus"),options,settings.focus,v=>{settings.focus=v;save()}))
  for(const [k,label] of Object.entries({minPower:t("Próg mocy","Power threshold"),coins:t("Monety","Coins"),
    points:t("Punkty mocy","Power points"),coinCost:t("Koszt • monety","Cost • coins"),pointCost:t("Koszt • punkty","Cost • points")})){
    controls.append(numeric(label,settings[k],v=>{settings[k]=v;save()}))
  }
  function numeric(label,value,fn){
    const box=input(label,"number",value??"",v=>fn(v===""?null:+v))
    const field=box.lastChild
    field.min=0
    const change=field.onchange
    field.onchange=()=>{if(field.reportValidity())change()}
    return box
  }
  function draw(){
    const goals={}
    for(const b of Object.values(P[0].roster)){
      const target=pref(goalKey(b.id))
      goals[b.id]={target:target?Number(target):null,priority:Number(pref("priority-"+goalKey(b.id)))}
    }
    const list=recommendations(P[0],P[1],goals,settings)
    const budget=list[0]?.affordable
    const explain={collection:t("Najniższa moc, potem najmniej pucharów.","Lowest power, then lowest trophies."),
      rank:t("Moc poniżej wybranego progu lub znana pusta lista wyposażenia. To własny próg przygotowania.","Below your power threshold or a known empty equipment list. This is your own readiness threshold."),
      duel:t("Od najmniejszego kosztu przewagi +1. Tylko porównywalne wyniki.","Fewest trophies to lead by one. Comparable scores only."),
      goals:t("Najbliższe nieosiągnięte cele. Dodaj cel w widoku kolekcji planera.","Closest unfinished goals. Add goals in the planner’s collection view.")}
    area.replaceChildren(row(bold(options[settings.focus]),small(explain[settings.focus])),
      div("notice",t("Budżet na pojedyncze ulepszenie o podanym koszcie • ","Budget for one upgrade at the entered cost • "),
        bold(budget==null?t("Uzupełnij salda i oba koszty","Enter balances and both costs"):budget?t("Wystarcza","Affordable"):t("Za mało zasobów","Insufficient resources"))),
      list.length?div("plan-list",table([t("Postać","Brawler"),"⚡",t("Braki sprzętu","Equipment gaps"),"🏆",
        t("Cel","Target"),t("Brakuje","Needed"),t("Priorytet","Priority")],list.map(({b,missing,low,priority,gap})=>{
        const target=goals[b.id].target
        return [bLink(b.id),el("b",low?"down":"",num(b.power)),missing.map(k=>keys()[k]).join(", ")||"—",num(b.trophies),
          numeric(b.name,target,v=>{pref(goalKey(b.id),v??"");draw()}),
          num(settings.focus==="duel"?gap:target!=null&&b.trophies!=null?Math.max(0,target-b.trophies):null),
          control(b.name,{0:"—",1:"★",2:"★★",3:"★★★"},priority,v=>{pref("priority-"+goalKey(b.id),v);draw()})]
      }))):empty())
  }
  root.append(panel(h(P[0].name),small(t("Ustawienia lokalne. Gwiazdki mają pierwszeństwo. Koszty i salda wpisujesz ręcznie. Braki oznaczają tylko jawnie puste listy.",
    "Local settings. Stars take priority. Enter balances and costs manually. Gaps only list explicitly empty equipment slots.")),controls,area))
  draw()
}
