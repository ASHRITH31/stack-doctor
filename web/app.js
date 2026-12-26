const el = id => document.getElementById(id);
function node(tag, text, cls) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}

let generation = 0;
let token = "";
let busy = false;
let activeCheck;
let pendingHost = "";
let googleReady;
const staticSite = location.hostname.endsWith(".github.io");

function page(id) {
  for (const key of ["home","playground","results","research"]) el(key).hidden = id !== key;
  for (const [link,key] of [["diagnose","home"],["play","playground"],["labLink","research"]]) {
    if (id === key || (id === "results" && el("back").hash === "#" + key)) el(link).setAttribute("aria-current","page");
    else el(link).removeAttribute("aria-current");
  }
  if (id !== "research") window.stopLabReplay?.();
  window.scrollTo(0,0);
  const title = el(id).querySelector("h1");
  title.tabIndex = -1;
  title.focus({preventScroll:true});
}
function cancelCheck() {
  generation++;
  activeCheck?.abort();
  activeCheck = undefined;
}
function navigate() {
  cancelCheck();
  setBusy(false);
  el("message").textContent = "";
  const id = location.hash.slice(1);
  if (id === "report" && !el("results").hidden) return;
  page(["playground","research"].includes(id) ? id : "home");
}
function showReport(report,sample) {
  history.pushState(null,"","#report");
  render(report,sample);
}
window.addEventListener("popstate",navigate);
document.querySelectorAll('a[href^="#"]').forEach(link => {
  link.onclick = event => {
    event.preventDefault();
    if (location.hash !== link.hash) history.pushState(null,"",link.hash);
    navigate();
  };
});
el("about").onclick = () => el("info").showModal();
function theme(dark) {
  document.documentElement.classList.toggle("dark",dark);
  el("theme").setAttribute("aria-pressed",String(dark));
  el("theme").textContent = dark ? "☀" : "☾";
}
try { theme(localStorage.getItem("theme") === "dark"); } catch {}
el("theme").onclick = () => {
  const dark = !document.documentElement.classList.contains("dark");
  theme(dark);
  try { localStorage.setItem("theme",dark ? "dark" : "light"); } catch {}
};

const featured = {
  "Healthy connection":["world","healthy","See a successful HTTPS request."],
  "Expired certificate":["cert","partial","See why TLS blocks the connection."],
  "Hostname missing":["server","failed","See what happens when a name can’t resolve."]
};
function card(name,report) {
  const [icon,color,description] = featured[name] || ["server",report.verdict.status,report.verdict.explanation];
  const button = node("button",undefined,"card " + color);
  const art = node("span",undefined,"art");
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  const use = document.createElementNS(svg.namespaceURI,"use");
  use.setAttribute("href","#" + icon);
  svg.setAttribute("aria-hidden","true");
  svg.append(use);
  art.append(svg,node("b",color === "partial" ? "◷" : states[color][0],"mark"));
  button.append(art,node("b",name === "Hostname missing" ? "DNS failure" : name),node("p",description));
  button.onclick = () => {
    cancelCheck();
    setBusy(false);
    showReport(report,name);
  };
  return button;
}
async function samples() {
  try {
    const response = await fetch("./replays.json",{signal:AbortSignal.timeout(15000)});
    if (!response.ok) throw Error();
    const reports = await response.json();
    for (const name of Object.keys(featured)) el("featured").append(card(name,reports[name]));
    for (const [name,report] of Object.entries(reports)) el("scenarios").append(card(name,report));
  } catch {
    el("loadError").textContent = "Could not load saved scenarios. Refresh to retry.";
  } finally {
    el("loading").hidden = true;
  }
}

function signOut() {
  for (const id of ["name","source","verdict","detail","layers"]) el(id).replaceChildren();
  el("again").onclick = null;
  token = "";
  pendingHost = "";
  el("account").textContent = "Sign in";
  el("account").classList.remove("signed");
  delete el("account").dataset.initial;
  el("hint").textContent = "Sign in for live checks, or try a sample below.";
  window.google?.accounts.id.disableAutoSelect();
}
function signedIn({credential}) {
  if (!credential || !el("auth").open) return;
  token = credential;
  const host = pendingHost;
  pendingHost = "";
  el("auth").close();
  // Cosmetic initial only. The server verifies the credential on every request.
  let initial = "✓";
  try {
    const payload = credential.split(".")[1].replaceAll("-","+").replaceAll("_","/");
    const bytes = Uint8Array.from(atob(payload), c => c.charCodeAt(0));
    const profile = JSON.parse(new TextDecoder().decode(bytes));
    initial = Array.from(profile.given_name || profile.name || "✓")[0].toUpperCase();
  } catch { /* A display name is optional. */ }
  el("account").dataset.initial = initial;
  el("account").textContent = "Sign out";
  el("account").classList.add("signed");
  el("hint").textContent = "Signed in · One hostname per check on port 443";
  el("message").textContent = "";
  if (host) startLive(host);
}
async function signIn(host = "") {
  pendingHost = host;
  const modal = el("auth");
  modal.showModal();
  el("authText").textContent = "Loading Google Sign-In…";
  try {
    if (!googleReady) {
      googleReady = (async () => {
        const response = await fetch("/api/config",{signal:AbortSignal.timeout(15000)});
        if (!response.ok) throw Error();
        const config = await response.json();
        if (!config.enabled) throw Error();
        await new Promise((resolve,reject) => {
          const script = document.createElement("script");
          script.src = "https://accounts.google.com/gsi/client";
          const timer = setTimeout(() => {
            script.remove();
            reject(Error("Google Sign-In timed out."));
          },15000);
          script.onload = () => { clearTimeout(timer); resolve(); };
          script.onerror = () => { clearTimeout(timer); reject(Error("Sign-in failed.")); };
          document.head.append(script);
        });
        google.accounts.id.initialize({client_id:config.client_id,callback:signedIn});
        google.accounts.id.renderButton(el("signin"),{theme:"outline",size:"large"});
        return config;
      })();
    }
    const config = await googleReady;
    el("authText").textContent = config.public ? "Check one public hostname over HTTPS. Requests are rate limited."
      : "Only enrolled hosts with DNS ownership verification can be checked.";
  } catch {
    googleReady = null;
    el("authText").textContent = "Live sign-in is unavailable. Close this window to explore saved scenarios.";
  }
}
el("account").onclick = () => {
  if (!token) return signIn();
  signOut();
  el("hostname").value = "";
  history.replaceState(null,"","#home");
  navigate();
  el("message").textContent = "Signed out of Stack Doctor.";
};
function setBusy(value) {
  busy = value;
  el("run").disabled = el("hostname").disabled = value;
  el("progress").hidden = !value;
}
function progress(stage) {
  el("message").textContent = "Checking " + stage + " from the hosted probe…";
  el("progress").replaceChildren(...["DNS","IP / BGP","TCP","TLS and HTTP"].map(label =>
    node("span",label,label === stage ? "checking" : "")));
}
async function runLive(host, current, signal) {
  const response = await fetch("/api/live/" + encodeURIComponent(host), {
    signal, method: "POST", headers: {Authorization: "Bearer " + token}
  });
  if (current !== generation) return;
  if (!response.ok) {
    if (response.status === 401) signOut();
    const error = await response.json().catch(() => null);
    if (typeof error?.detail === "string" && error.detail) throw Error(error.detail);
    if (response.status === 401) throw Error("Session expired. Sign in again.");
    throw Error("Live check unavailable (HTTP " + response.status + "). Try again later.");
  }
  if (!response.body) throw Error("No diagnosis returned. Please retry.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  while (current === generation) {
    const {done,value} = await reader.read();
    if (current !== generation) return reader.cancel();
    if (done) throw Error("The probe disconnected before completing.");
    pending += value;
    const lines = pending.split("\n");
    pending = lines.pop();
    for (const line of lines) {
      const event = JSON.parse(line);
      if (current !== generation) return;
      if (event.error) throw Error(event.error);
      if (event.report) return event.report;
      progress(event.stage);
    }
  }
}


async function startLive(host) {
  if (busy) return;
  if (!token) return signIn(host);
  if (location.hash !== "#home") history.replaceState(null,"","#home");
  page("home");
  const current = ++generation;
  el("hostname").value = host;
  setBusy(true);
  el("progress").replaceChildren();
  el("message").textContent = "Starting hosted check…";
  const controller = new AbortController();
  activeCheck = controller;
  const timeout = setTimeout(() => controller.abort(),60000);
  try {
    const report = await runLive(host,current,controller.signal);
    if (current === generation) {
      el("message").textContent = "";
      showReport(report);
    }
  } catch (error) {
    if (current !== generation) return;
    let message = error.message;
    if (controller.signal.aborted) message = "The check timed out. Try again in a minute.";
    else if (error instanceof SyntaxError) message = "The service returned an incomplete report. Try again later.";
    else if (error instanceof TypeError) message = "Could not reach the diagnostic service. Check your connection and retry.";
    el("message").textContent = message;
  } finally {
    clearTimeout(timeout);
    if (current === generation) {
      activeCheck = undefined;
      setBusy(false);
    }
  }
}
el("search").onsubmit = event => {
  event.preventDefault();
  const host = el("hostname").value.trim().toLowerCase();
  if (!host.includes(".") || /[\s/:?#@\\]/.test(host)) {
    el("message").textContent = "Enter a hostname such as example.com without a protocol, path or port.";
    return;
  }
  startLive(host);
};
if (!staticSite) {
  el("hosted").hidden = true;
  el("account").hidden = el("search").hidden = false;
  signOut();
}
navigate();
samples();
