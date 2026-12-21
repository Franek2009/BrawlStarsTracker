import { spawn, execFileSync } from "node:child_process";
import {
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
  mkdirSync,
} from "node:fs";
import { gzipSync } from "node:zlib";
import { createServer } from "node:http";
import { once } from "node:events";
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";
const dir = mkdtempSync("/tmp/bst-");
mkdirSync("artifacts", { recursive: true });
let variant = "";
const synthetic = execFileSync("python", [
  "-c",
  "from bst.demo import generate; import sys;sys.stdout.buffer.write(generate())",
]);
const data = JSON.parse(synthetic);
const server = createServer((req, res) => {
  let file = req.url.slice(5);
  if(variant==="packed" && req.url==="/bst/data.json"){
    res.end(JSON.stringify({encoding:"gzip",parts:1}));return
  }
  if(variant==="packed" && req.url==="/bst/part-0.bin"){
    res.end(gzipSync(synthetic));return
  }
  if (
    !req.url.startsWith("/bst/") ||
    !["", "data.json", "style.css", "app.js", "stats.js", "art.json"].includes(
      file,
    )
  ) {
    res.writeHead(404);
    res.end();
    return;
  }
  res.setHeader(
    "content-type",
    file.endsWith("js")
      ? "text/javascript"
      : file.endsWith("css")
        ? "text/css"
        : file.endsWith("json")
          ? "application/json"
          : "text/html",
  );
  if(file==="data.json" && variant==="single"){
    const copy=structuredClone(data)
    copy.active=copy.active.slice(0,1)
    copy.history.forEach(s=>s.players=s.players.slice(0,1))
    res.end(JSON.stringify(copy))
    return
  }
  if (file === "data.json" && variant === "live-layout") {
    res.end(JSON.stringify({ ...data, demo: false }));
    return;
  }
  if (file === "data.json" && variant === "xss") {
    const copy = structuredClone(data);
    copy.history.at(-1).players[0].name =
      '<img id="unsafe" onerror="alert(1)">';
    res.end(JSON.stringify(copy));
    return;
  }
  if (file === "data.json" && variant === "error") {
    res.end("{}");
    return;
  }
  if (file === "data.json" && variant === "empty") {
    res.end(JSON.stringify({ ...data, history: [] }));
    return;
  }
  if (file === "data.json" && variant === "big") {
    res.end(
      JSON.stringify({
        ...data,
        games: Object.fromEntries(Object.entries(data.games).map(([k,a])=>[k,Array(25).fill(a).flat()])),
      }),
    );
    return;
  }
  if (file === "art.json") {
    res.end('["p28"]');
    return;
  }
  if (file === "data.json") {
    res.end(synthetic);
    return;
  }
  res.end(readFileSync("docs/" + (file || "index.html")));
}).listen(0, "127.0.0.1");
await once(server, "listening");
const url = "http://127.0.0.1:" + server.address().port + "/bst/";
writeFileSync(
  dir + "/user.js",
  [
    "app.update.enabled",
    "datareporting.healthreport.uploadEnabled",
    "toolkit.telemetry.enabled",
    "browser.safebrowsing.downloads.remote.enabled",
    "network.captive-portal-service.enabled",
  ]
    .map((k) => 'user_pref("' + k + '",false);')
    .join("\n") +
    '\nuser_pref("network.proxy.type",1);user_pref("network.proxy.http","127.0.0.1");user_pref("network.proxy.http_port",1);user_pref("network.proxy.ssl","127.0.0.1");user_pref("network.proxy.ssl_port",1);',
);
const ff = spawn(
  "firefox",
  [
    "--headless",
    "--no-remote",
    "--profile",
    dir,
    "--remote-debugging-port",
    "0",
    "about:blank",
  ],
  { stdio: ["ignore", "ignore", "pipe"] },
);
let ws, call;
try {
  const endpoint = await new Promise((resolve) =>
    ff.stderr.on("data", (d) => {
      const m = String(d).match(/ws:\/\/[^\s]+/);
      if (m) resolve(m[0]);
    }),
  );
  ws = new WebSocket(endpoint + "/session");
  await once(ws, "open");
  let id = 0,
    pending = new Map(),
    errors = [];
  ws.onmessage = (e) => {
    let m = JSON.parse(e.data);
    if (m.id) pending.get(m.id)(m);
    else if (m.params?.type === "javascript") errors.push(m.params.text);
  };
  call = async (method, params = {}) => {
    ws.send(JSON.stringify({ id: ++id, method, params }));
    let r = await new Promise((resolve) => pending.set(id, resolve));
    if (r.error) throw Error(method + " " + r.message);
    return r.result;
  };
  await call("session.new", { capabilities: { alwaysMatch: {} } });
  await call("session.subscribe", { events: ["log.entryAdded"] });
  const context = (await call("browsingContext.getTree")).contexts[0].context;
  async function js(expression) {
    let r = await call("script.evaluate", {
      target: { context },
      expression,
      awaitPromise: true,
    });
    if (r.exceptionDetails) throw Error(r.exceptionDetails.text);
    return r.result.value;
  }
  const go = async () => {
    await call("browsingContext.navigate", { context, url, wait: "complete" });
    await sleep(350);
  };
  const shot = async (n) =>
    writeFileSync(
      "artifacts/" + n + ".png",
      Buffer.from(
        (await call("browsingContext.captureScreenshot", { context })).data,
        "base64",
      ),
    );
  await go();
  await js("localStorage.setItem('bst-lang','pl')");
  await go();
  console.log(await js("document.body.innerText.slice(0,170)"));
  for (const [width, height, theme] of [
    [1366, 920, "dark"],
    [768, 1024, "light"],
    [375, 812, "dark"],
  ]) {
    await call("browsingContext.setViewport", {
      context,
      viewport: { width, height },
    });
    await js(
      "letTheme=document.querySelector('header select');letTheme.value='" +
        theme +
        "';letTheme.dispatchEvent(new Event('change'))",
    );
    for (const page of [
      "home",
      "vs",
      "history",
      "ranked",
      "planner",
      "battles",
      "duo",
      "pearl",
      "roster",
      "roster/16000072",
    ]) {
      await js("location.hash='" + page + "'");
      await sleep(130);
      assert.ok(
        await js(
          "document.querySelectorAll('main section').length>0 || document.querySelectorAll('.card').length>0",
        ),
        page,
      );
      assert.ok(
        await js("document.documentElement.scrollWidth<=innerWidth"),
        page + width,
      );
      if (["home","pearl","vs","planner","ranked"].includes(page)) await shot(page + width)
      if (page === "home") {
        await js("document.querySelector('.setup-guide summary').click()");
        assert.ok(await js("document.querySelector('.setup-guide[open]').innerText.includes('klucza API')"));
        assert.equal(await js("document.querySelector('.setup-guide a').href"), "https://developer.brawlstars.com/");
        assert.ok(await js("!document.querySelector('.setup-guide input, .setup-guide form')"));
        assert.ok(await js("document.documentElement.scrollWidth<=innerWidth"));
        if (width === 375) await shot("guide375");
        await js("document.querySelector('.setup-guide summary').click()");
      }
      if(page==="vs"){
        assert.equal(await js("document.querySelectorAll('.metric').length"),6)
        assert.ok(await js("s=document.querySelector('.filters select');s.value='race';s.dispatchEvent(new Event('change'));document.querySelectorAll('tbody tr').length>0"))
      }
      if(page==="planner"){
        assert.ok(await js("s=document.querySelector('.filters select');s.value='duel';s.dispatchEvent(new Event('change'));!!document.querySelector('tbody tr')"))
      }
      if(page==="ranked")assert.equal(await js("document.querySelectorAll('.plot').length"),2)
      if (page === "home")
        assert.ok(await js("!!document.querySelector('.fighter .badge svg')"));
      if (page === "history") {
        await js("document.querySelector('.filters button').click()");
        assert.ok(
          await js("document.querySelectorAll('.plot circle').length<=14"),
        );
        assert.ok(
          await js(
            "slider=document.querySelector('input[type=range]');slider.value=0;slider.dispatchEvent(new Event('input'));document.querySelector('.readout').innerText.includes('2026-10-13')",
          ),
        );
      }
      if (page === "pearl") {
        await js(
          "goal=document.querySelector('.goal input');goal.value=1750;goal.dispatchEvent(new Event('change'))",
        );
        assert.equal(
          await js("document.querySelector('.goal progress').max"),
          1750,
        );
      }
      if (page === "duo")
        assert.equal(
          await js("document.querySelectorAll('.filters select')[1].value"),
          "together",
        );
      if (page === "battles") {
        await js(
          "mode=document.querySelectorAll('.filters select')[2];mode.value='soloShowdown';mode.dispatchEvent(new Event('change'))",
        );
        assert.ok(
          await js(
            "document.querySelector('.metrics').innerText.includes('—')",
          ),
        );
      }
      if (page === "home" || page === "history")
        assert.ok(
          await js("document.querySelectorAll('.plot circle').length>1"),
        );
    }
    console.log(width, theme, "ok");
  }
  await js("location.hash='roster'");
  await sleep(150);
  assert.equal(
    await js(
      "q=document.querySelector('input[type=search]');q.value='pearl';q.dispatchEvent(new Event('input'));document.querySelectorAll('.card').length",
    ),
    1,
  );
  await js(
    "q.value='';q.dispatchEvent(new Event('input'));s=document.querySelectorAll('.filters select')[2];s.value='name';s.dispatchEvent(new Event('change'))",
  );
  assert.equal(
    await js("document.querySelector('.card h2').textContent"),
    "Barley",
  );
  await js("document.querySelector('header button').click()");
  assert.equal(await js("document.documentElement.lang"), "en");
  await call("input.performActions", {
    context,
    actions: [
      {
        type: "key",
        id: "kbd",
        actions: [
          { type: "keyDown", value: "\uE004" },
          { type: "keyUp", value: "\uE004" },
        ],
      },
    ],
  });
  assert.ok(await js("document.activeElement!==document.body"));
  await js("p=document.querySelector('.picker select');p.value='#DEMO03';p.dispatchEvent(new Event('change'))")
  assert.equal(await js("document.querySelector('.picker select').value"),"#DEMO03")
  for(const name of ["history","vs","duo","planner","ranked"]){
    await js("location.hash='"+name+"'")
    await sleep(100)
    assert.ok(await js("!!document.querySelector('main section')"))
    assert.ok(await js("document.documentElement.scrollWidth<=innerWidth"))
  }
  await js("location.hash='battles'")
  await sleep(120)
  assert.ok(await js("!!document.querySelector('.empty') && !document.querySelector('.metrics')"))
  await js("p=document.querySelector('.picker select');p.value='#DEMO01';p.dispatchEvent(new Event('change'))")
  variant="single"
  await go()
  for(const name of ["home","history","vs","roster","roster/16000072","battles","duo","pearl","ranked","planner"]){
    await js("location.hash='"+name+"'")
    await sleep(100)
    assert.equal(await js("document.querySelectorAll('.picker select').length"),1)
    assert.ok(await js("document.documentElement.scrollWidth<=innerWidth"))
    if(name==="vs")assert.ok(await js("document.body.innerText.includes('second player')"))
  }
  variant="packed"
  await go()
  assert.ok(await js("!!document.querySelector('.duel')"))
  assert.ok(await js("document.querySelector('.setup-guide').textContent.includes('Never enter an API key here')"))
  variant = "live-layout";
  await go();
  assert.ok(await js("!!document.querySelector('.duel') && !document.querySelector('.setup-guide, .demo')"));
  variant = "xss";
  await go();
  assert.ok(
    await js(
      "document.body.innerText.includes('<img id=')&&!document.querySelector('#unsafe')",
    ),
  );
  for (variant of ["empty", "error", "big"]) {
    await go();
    if (variant === "big") {
      const start = Date.now();
      await js("location.hash='battles'");
      await sleep(100);
      assert.ok(await js("!!document.querySelector('.metrics')"));
      console.log("large ms incl. 100ms delay", Date.now() - start);
    } else
      assert.ok(
        await js(
          "document.body.innerText.includes('" +
            (variant === "empty" ? "No data" : "Unable") +
            "')",
        ),
      );
  }
  assert.deepEqual(errors, []);
} finally {
  if (ws?.readyState === 1) {
    await call("browser.close").catch(() => {});
    ws.close();
  }
  if (ff.exitCode === null) {
    ff.kill("SIGTERM");
    await once(ff, "exit");
  }
  server.close();
  rmSync(dir, { recursive: true, force: true });
}
