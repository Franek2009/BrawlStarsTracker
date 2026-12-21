import { stats, select, sessions, enrich } from "../docs/stats.js";
import assert from "node:assert/strict";
const w = { result: "victory", duration: 30, trophyChange: 8 };
const a = [
  w,
  w,
  { ...w, gap: true },
  { rank: 1 },
  { result: "draw" },
  { result: "defeat", trophyChange: -5 },
];
const s = stats(a);
assert.equal(s.best, 2);
assert.equal(s.wr, 60);
assert.equal(s.net, 19);
assert.equal(s.duration, 30);
assert.equal(stats([{ rank: 1 }]).wr, null);
assert.equal(stats(select([w, {}, w], (x) => x.result)).best, 1);
assert.equal(
  sessions([0, 5, 39].map((t) => ({ time: new Date(t * 60000).toISOString() })))
    .length,
  2,
);
assert.equal(
  enrich({ roster: { a: { trophies: 12 }, b: { trophies: 5 } } }).median,
  8.5,
);
assert.equal(enrich({ roster: { a: {} } }).gears, null);

import {rivalry,recommendations,rankedSeasons} from "../docs/stats.js"
const player=(...scores)=>({roster:Object.fromEntries(scores.map((trophies,id)=>[id,{id,trophies,power:id+5,gadgets:[]}]))})
const pair=[player(1,2,5,0,null,7),player(3,2,4,0,9)]
const comparisons=rivalry(pair[0].roster,pair,[
  {time:"2026-01-01",players:[player(5),player(3)]},
  {time:"2026-01-02",players:[null,player(3)]},
  {time:"2026-01-03",players:pair}
],"2026-01-01")
assert.equal(comparisons.wins,1)
assert.equal(comparisons.ties,2)
assert.equal(comparisons.losses,1)
assert.equal(comparisons.deficit,5)
assert.equal(comparisons.reverse,4)
assert.equal(comparisons.rows[0].takeover,"2026-01-03")
assert.equal(comparisons.rows[4].need,null)
assert.equal(comparisons.rows[5].need,null)
const plan=recommendations(...pair,{}, {focus:"duel"})
assert.deepEqual(plan.map(p=>p.gap),[1,1,3])
assert.equal(plan[0].affordable,null)
assert.equal(recommendations(...pair,{1:{target:10,priority:3}}, {focus:"goals",coins:5,points:5,coinCost:7,pointCost:0})[0].affordable,false)
assert.equal(recommendations(...pair,{}, {focus:"rank",minPower:1}).length,6)
const seasons=rankedSeasons([{rankedPoints:150,rankedSeasonId:1},{rankedPoints:140,rankedSeasonId:1},{rankedPoints:0,rankedSeasonId:2}])
assert.equal(seasons.length,2)
assert.equal(seasons[0].change,-10)
assert.equal(seasons[1].change,null)
