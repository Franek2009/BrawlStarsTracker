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

// A missing trophy count never competes against a measured zero.
export function rivalry(catalog, pair, history, since) {
  const rows = Object.values(catalog).map(({id, name}) => {
    const picks = pair.map(p => p.roster[id])
    const gap = diff(picks[0]?.trophies, picks[1]?.trophies)
    let last = null, takeover = null, first = null
    for (const {time, players} of history) {
      const current = diff(players[0]?.roster[id]?.trophies, players[1]?.roster[id]?.trophies)
      if (current == null) continue
      if (time >= since) {
        first ??= current
        if (last != null && last >= 0 && current < 0) takeover = time
      }
      last = current
    }
    return {id, name, picks, gap, takeover, progress: diff(last, first),
      need: gap == null ? null : Math.max(0, 1-gap),
      reverse: gap == null ? null : Math.max(0, 1+gap)}
  })
  return {rows, wins:rows.filter(r=>r.gap>0).length, losses:rows.filter(r=>r.gap<0).length,
    ties:rows.filter(r=>r.gap===0).length, deficit:sum(values(rows,"need")),
    reverse:sum(values(rows,"reverse"))}
}

export function recommendations(player, rival, goals, settings) {
  const {minPower, focus, coins, points, coinCost, pointCost} = settings
  const costKnown = [coins,points,coinCost,pointCost].every(Number.isFinite)
  const list = Object.values(player.roster).map(b => {
    const goal = goals[b.id] || {}
    const target = focus === "duel" ? rival?.roster[b.id]?.trophies : goal.target
    const left = diff(target, b.trophies)
    const gap = left == null ? null : Math.max(0,left+(focus==="duel"?1:0))
    const missing = ["gadgets","starPowers","gears"].filter(k=>b[k]?.length===0)
    const low = b.power != null && b.power < minPower
    return {b, gap, low, missing, priority:goal.priority || 0,
      affordable:costKnown ? coins>=coinCost && points>=pointCost : null}
  })
  return list.filter(r=>focus==="duel"?r.gap>0:focus==="goals"?r.gap>0:
    focus==="rank"?r.low || r.missing.length: true)
    .sort((a,b)=>b.priority-a.priority || (focus==="goals"||focus==="duel"
      ? a.gap-b.gap : (a.b.power??Infinity)-(b.b.power??Infinity)) ||
      (a.b.trophies??Infinity)-(b.b.trophies??Infinity))
}

export function rankedSeasons(samples) {
  return Array.from(Map.groupBy(samples, p=>p.rankedSeasonId??null),([season,list])=>{
    const ranks=values(list,"rankedRank"), scores=values(list,"rankedPoints")
    return {season, count:list.length, best:ranks.length?Math.max(...ranks):null,
      peak:scores.length?Math.max(...scores):null,
      change:scores.length>1?diff(scores.at(-1),scores[0]):null}
  })
}
