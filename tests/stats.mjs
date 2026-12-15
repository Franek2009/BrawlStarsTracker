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
