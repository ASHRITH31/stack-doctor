const {chromium} = require("playwright-core");
const assert = require("node:assert/strict");
const path = require("node:path");
const reports = require("../web/replays.json");
const site = "https://demo.example/";
const google = "https://accounts.google.com/gsi/client";
const signInMock = `window.google = {accounts:{id:{
  initialize(options) { this.login = options.callback },
  renderButton(container) {
    const button = document.createElement("button");
    button.id = "testLogin";
    button.textContent = "Test sign-in";
    button.onclick = () => this.login({credential:"fixture"});
    container.replaceChildren(button);
  },
  disableAutoSelect() {}
}}}`;

async function check(browser) {
  const page = await browser.newPage({reducedMotion:"reduce", serviceWorkers:"block"});
  page.setDefaultTimeout(4500);
  await page.addInitScript(() => {
    Object.defineProperty(navigator,"clipboard",{configurable:true,value:{
      writeText:async value => { window.__copiedCommand = value; }
    }});
  });
  const errors = [], issues = [];
  page.on("pageerror", err => errors.push(err.message));
  let reply, checks = 0, unavailable = false;
  // Fulfill every request locally. No Google account, server or live target required.
  await page.route("**/*", route => {
    const req = route.request(), url = new URL(req.url());
    if (req.url() === google) return route.fulfill({contentType:"text/javascript",body:signInMock});
    if (!req.url().startsWith(site) && url.hostname !== "demo.github.io") return route.abort();
    if (url.pathname === "/api/config") return route.fulfill({json:{enabled:!unavailable,public:true,client_id:"fixture"}});
    if (url.pathname === "/api/live/portal.example") {
      checks++;
      if (req.headers().authorization !== "Bearer fixture" || req.method() !== "POST") errors.push("Invalid request");
      return reply(route);
    }
    const file = path.basename(url.pathname) || "index.html";
    if (!["index.html","report.js","app.js","lab.js","lab.css","style.css","map.svg","replays.json"].includes(file)) return route.abort();
    return route.fulfill({path:path.join(__dirname,"../web",file)});
  });
  const click = selector => page.locator(selector).click();
  const visible = selector => page.locator(selector).waitFor({state:"visible"});
  const audit = async label => {
    await page.addScriptTag({path:require.resolve("axe-core/axe.min.js")});
    const failures = await page.evaluate(async () => {
      const result = await axe.run({runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}});
      return result.violations.map(v => [v.id,v.nodes.length,v.nodes[0].target,v.nodes[0].failureSummary]);
    });
    if (failures.length) issues.push([label,failures]);
  };
  const sizes = async () => {
    for (const width of [320,390,768,850,1024,1440]) {
      await page.setViewportSize({width,height:850});
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),"Overflow at " + width);
    }
  };
  await page.goto(site);
  await visible("#featured button:first-child");
  await sizes();
  await audit("home");
  await click("#labLink");
  await click("#copyCommand");
  await visible("#copyStatus");
  assert.equal(await page.evaluate(() => window.__copiedCommand),"python -m research.client");
  assert.match(await page.innerText("#copyStatus"),/Copied/);
  await sizes();
  await audit("research");
  await click("#replayLab");
  await visible('[data-flight="out"]');
  await click("#workerNode");
  assert.match(await page.innerText("#labNote"),/Request received/);
  assert.equal(await page.innerText("#replayLab"),"Replay exchange");
  await click("#clientNode");
  await click("#labSteps li:nth-child(4) button");
  assert.match(await page.innerText("#labNote"),/confirm delivery/);
  await click("#theme");
  await page.setViewportSize({width:320,height:740});
  await click(".labFlow details:last-child summary");
  await audit("mobile dark research");
  await click("#theme");
  await click("#diagnose");
  await page.setViewportSize({width:320,height:640});
  await audit("mobile home");
  await click("#about");
  await audit("help");
  await page.keyboard.press("Escape");
  await click("#play");
  await sizes();
  await audit("playground");
  const cards = page.locator("#scenarios button");
  assert.equal(await cards.count(),11);
  for (const [i,name] of Object.keys(reports).entries()) {
    await cards.nth(i).click();
    assert.equal(await page.innerText("#source"),"Saved replay · " + name);
    assert.equal(await page.locator(".layer").count(),5);
    if (i === 0) {
      await sizes();
      await audit("failure");
    }
    for (const layer of await page.locator(".layer").all()) {
      await layer.click();
      assert.equal(await layer.getAttribute("aria-pressed"),"true");
      assert(await page.innerText("#detail"));
    }
    await click("#back");
  }
  console.log("11 scenarios, 55 layer selections, six viewport widths");
  await click("#diagnose");
  await click("#featured button:first-child");
  await audit("healthy");
  await click("#diagnose");
  await page.setViewportSize({width:390,height:760});
  await click("#theme");
  await audit("dark home");
  await click("#featured button:first-child");
  await page.locator(".layer").first().click();
  assert(await page.locator("#detail").evaluate(el => document.activeElement === el));
  await audit("dark report");
  await click("#diagnose");
  await page.fill("#hostname","https://example.com/path");
  await page.keyboard.press("Enter");
  await visible("#message:text('Enter a hostname')");
  assert.equal(checks,0);
  await page.fill("#hostname","portal.example");
  unavailable = true;
  await click("#run");
  await visible("#authText:text('unavailable')");
  await page.keyboard.press("Escape");
  unavailable = false;
  await page.keyboard.press("Enter");
  await visible("#testLogin");
  await audit("sign in");
  console.log("Accessibility findings",JSON.stringify(issues));
  reply = r => r.fulfill({body:JSON.stringify({stage:"DNS"})+"\n"+JSON.stringify({report:reports["Healthy connection"]})+"\n"});
  await click("#testLogin");
  await visible("#results");
  assert.match(await page.innerText("#source"),/Live check/);
  reply = r => r.fulfill({status:401,json:{detail:"Sign in again."}});
  await click("#again");
  await visible("#message:text('Sign in again')");
  assert.equal(await page.innerText("#account"),"Sign in");
  await click("#account");
  await click("#testLogin");
  assert.equal(checks,2);
  reply = r => r.fulfill({status:429,json:{detail:"Wait 30 seconds."}});
  await click("#run");
  await visible("#message:text('Wait 30 seconds')");
  reply = r => r.fulfill({status:503,contentType:"text/html",body:"<html>Unavailable</html>"});
  await click("#run");
  await visible("#message:text('503')");
  reply = r => r.fulfill({body:JSON.stringify({stage:"DNS"})+"\n"});
  await click("#run");
  await visible("#message:text('disconnected')");
  reply = r => r.fulfill({body:"not a report\n"});
  await click("#run");
  await visible("#message:text('incomplete report')");
  reply = r => r.abort();
  await click("#run");
  await visible("#message:text('Could not reach')");
  await page.clock.install();
  let release;
  reply = r => new Promise(resolve => {
    release = () => resolve(r.fulfill({status:401,json:{detail:"Old request"}}));
  });
  await click("#run");
  await visible("#message:text('Starting hosted')");
  assert(await page.isDisabled("#run"));
  await page.clock.fastForward(61000);
  await visible("#message:text('timed out')");
  release();
  assert(await page.isEnabled("#run"));
  const nextCall = page.waitForRequest("**/api/live/portal.example");
  await click("#run");
  await nextCall;
  await click("#play");
  release();
  await click("#diagnose");
  assert.match(await page.innerText("#account"),/Sign out/);
  await click("#account");
  assert.equal(await page.innerText("#account"),"Sign in");
  assert.equal(await page.inputValue("#hostname"),"");
  assert.equal(await page.textContent("#detail"),"");
  await page.goto("https://demo.github.io/");
  await visible("#featured button:first-child");
  assert(await page.isHidden("#search"));
  assert(await page.isVisible("#hosted"));
  await page.emulateMedia({reducedMotion:"no-preference"});
  await page.goto("https://demo.github.io/#research");
  assert.equal(await page.evaluate(() => scrollY),0);
  await click("#replayLab");
  await visible('[data-flight="back"]');
  await visible('#labSteps li:last-child [aria-pressed="true"]');
  assert.match(await page.innerText("#labNote"),/exchange succeeded/);
  assert.deepEqual(errors,[]);
  assert.deepEqual(issues,[]);
  console.log("Session, keyboard, HTTP errors, interrupted stream, static mode and accessibility checks passed");
}

(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || "msedge",headless:true});
  try { await check(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
