export const sum = (a) => (a.length ? a.reduce((x, y) => x + y, 0) : null);
export const mean = (a) => (a.length ? sum(a) / a.length : null);
export const diff = (a, b) => (a == null || b == null ? null : a - b);
export const values = (a, k) => a.map((x) => x[k]).filter(Number.isFinite);
export const gear = ["gadgets", "starPowers", "gears", "hyperCharges"];
export function enrich(p) {
  const list = Object.values(p.roster),
    scores = values(list, "trophies").sort((x, y) => x - y),
    n = scores.length;
  const full = n === list.length;
  const result = {
    ...p,
    count: list.length,
    average: full ? mean(scores) : null,
    median:
      full && n
        ? (scores[Math.floor(n / 2)] + scores[Math.floor((n - 1) / 2)]) / 2
        : null,
    power: mean(values(list, "power")),
  };
  for (const t of [500, 750, 1000])
    result[t] = full ? scores.filter((x) => x >= t).length : null;
  for (const k of gear)
    result[k] = list.every((x) => x[k])
      ? sum(list.map((x) => x[k].length))
      : null;
  if (typeof p.isQualifiedFromChampionshipChallenge === "boolean")
    result.isQualifiedFromChampionshipChallenge = Number(
      p.isQualifiedFromChampionshipChallenge,
    );
  return result;
}
export function stats(games) {
  let wins = 0,
    loss = 0,
    draw = 0,
    w = 0,
    l = 0,
    best = 0,
    worst = 0;
  for (const g of games) {
    if (g.break || g.gap) w = l = 0;
    if (g.result === "victory") {
      wins++;
      w++;
    } else w = 0;
    if (g.result === "defeat") {
      loss++;
      l++;
    } else l = 0;
    if (g.result === "draw") draw++;
    best = Math.max(best, w);
    worst = Math.max(worst, l);
  }
  const changes = values(games, "trophyChange"),
    times = values(games, "duration"),
    n = wins + loss + draw;
  return {
    games: games.length,
    wins,
    loss,
    draw,
    n,
    wr: n ? (wins * 100) / n : null,
    best,
    worst,
    net: sum(changes),
    nc: changes.length,
    per: mean(changes),
    seconds: sum(times),
    duration: mean(times),
    nt: times.length,
    star: games.filter((g) => g.star).length,
    ns: games.filter((g) => g.star != null).length,
  };
}
export const group = (list, key) =>
  Array.from(Map.groupBy(list, key), ([name, items]) => [name, stats(items)]);
export function select(list, test) {
  let interrupted = true;
  const out = [];
  for (const g of list) {
    if (test(g)) {
      out.push({ ...g, break: interrupted || g.break });
      interrupted = false;
    } else interrupted = true;
  }
  return out;
}
export function sessions(list) {
  const result = [];
  for (const g of list) {
    const last = result.at(-1);
    if (
      !last ||
      g.gap ||
      g.break ||
      Date.parse(g.time) - Date.parse(last.at(-1).time) > 1800000
    )
      result.push([g]);
    else last.push(g);
  }
  return result;
}
