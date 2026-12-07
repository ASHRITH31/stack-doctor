const el = id => document.getElementById(id);
let scenarios = {}, mode = "replay", generation = 0;
function node(tag, text, cls) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}
function render(report, source) {
  const v = report.verdict, box = el("verdict");
  box.className = v.status;
  box.replaceChildren(node("div", source + " · " + report.hostname, "meta"),
    node("span", v.status, "status"), node("h2", v.explanation),
    node("p", v.suggested_action), node("div", "Confidence · " + v.confidence, "meta"));
  for (const warning of v.warnings) if (warning !== v.explanation) box.append(node("p", warning));
  const hops = report.https?.hops ?? [], last = hops.at(-1);
  const routing = report.routing;
  const rows = [
    ["DNS", report.dns.status, report.dns],
    ["IP / BGP", !routing.length ? "skipped" : routing.some(r => r.warnings.length || r.status !== "observed") ? "degraded" : "healthy", routing],
    ["TCP", !report.tcp ? "skipped" : report.tcp.outcome !== "connected" || last?.tcp === "failed" ? "failed" : "healthy", report.tcp],
    ["TLS", !last || last.tls === "skipped" ? "skipped" : last.tls === "verified" ? "healthy" : "failed", hops.map(({http,status,location,...tls}) => tls)],
    ["HTTP", !last || last.http === "skipped" ? "skipped" : last.http === "failed" || last.status >= 400 ? "failed" : report.https.outcome.startsWith("redirect_") ? "degraded" : "healthy", hops]
  ];
  el("layers").replaceChildren(...rows.map(([label,status,data]) => {
    const details = node("details"), title = node("summary",label);
    title.append(node("span",status,"status " + status));
    details.append(title,node("pre",status === "skipped" ? "This check was skipped." : JSON.stringify(data,null,2)));
    return details;
  }));
  el("results").hidden = false;
}
let token = "";
let googleReady;

async function prepareLive(current) {
  const response = await fetch("/api/config");
  if (!response.ok) throw Error();
  const config = await response.json();
  if (current !== generation) return;
  if (!config.enabled) {
    el("message").textContent = "Live checks are awaiting server configuration.";
    return;
  }
  el("targetLabel").textContent = config.public ? "Public hostname" : "Enrolled hostname";
  el("hostname").placeholder = config.public ? "example.com" : "Enter your enrolled hostname";
  if (!googleReady) {
    googleReady = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://accounts.google.com/gsi/client";
      script.onload = resolve;
      script.onerror = reject;
      document.head.append(script);
    });
  }
  await googleReady;
  if (current !== generation) return;
  google.accounts.id.initialize({
    client_id: config.client_id,
    callback: ({credential}) => {
      if (mode !== "live") return;
      token = credential;
      el("run").disabled = false;
      el("message").textContent = "Signed in. Enter a hostname to check.";
    }
  });
  el("signin").replaceChildren();
  google.accounts.id.renderButton(el("signin"), {theme:"outline", size:"large"});
  el("message").textContent = config.public ? "Sign in with Google to check one public hostname on port 443." : "Sign in and verify control of your enrolled hostname with a DNS TXT record.";
}

async function runLive(host, current) {
  const response = await fetch("/api/live/" + encodeURIComponent(host), {
    method: "POST", headers: {Authorization: "Bearer " + token}
  });
  if (!response.ok) {
    if (response.status === 401) token = "";
    throw Error((await response.json()).detail || "Live check failed.");
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending = "";
  while (current === generation) {
    const {done,value} = await reader.read();
    if (done) throw Error("The probe disconnected before completing.");
    pending += value;
    const lines = pending.split("\n");
    pending = lines.pop();
    for (const line of lines) {
      const event = JSON.parse(line);
      if (current !== generation) return;
      if (event.error) throw Error(event.error);
      if (event.report) return event.report;
      el("message").textContent = "Checking " + event.stage + " from the hosted probe…";
    }
  }
}

async function setMode(next) {
  const current = ++generation;
  mode = next;
  token = "";
  el("hostname").hidden = next !== "live";
  el("hostname").required = next === "live";
  el("hostname").disabled = false;
  el("signin").hidden = next !== "live";
  el("target").hidden = next === "live";
  el("targetLabel").htmlFor = next === "live" ? "hostname" : "target";
  for (const id of ["replay","live"]) el(id).setAttribute("aria-pressed",String(id === next));
  el("results").hidden = true;
  el("run").disabled = true;
  el("target").replaceChildren();
  el("targetLabel").textContent = next === "live" ? "Approved hostname" : "Replay scenario";
  el("run").textContent = next === "live" ? "Run diagnosis" : "Run replay";
  el("message").textContent = "Loading…";
  try {
    let options;
    if (next === "live") {
      return await prepareLive(current);


    } else {
      if (!Object.keys(scenarios).length) {
        const response = await fetch("./replays.json");
  
        if (!response.ok) throw Error();
        scenarios = await response.json();
      }
      options = Object.keys(scenarios);
    }
    if (current !== generation) return;
    el("target").replaceChildren(...options.map(name => new Option(name,name)));
    el("run").disabled = !options.length;
    el("message").textContent = options.length ? "" : "No live demo hosts are configured. Choose a saved replay.";
    if (next === "replay" && options.length) render(scenarios[options[0]], "Saved replay");
  } catch {
    if (current === generation) el("message").textContent = next === "live" ? "Live service unavailable. Saved replays are available." : "Could not load replay scenarios.";
  }
}
document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  const target = el("target").value, current = ++generation;
  if (mode === "replay") return render(scenarios[target],"Saved replay");
  el("run").disabled = true;
  el("results").hidden = true;
  el("message").textContent = "Running checks from the hosted probe…";
  try {
    el("hostname").disabled = true;
    const report = await runLive(el("hostname").value.trim().toLowerCase(), current);

    if (current === generation) {
      render(report,"Live run · hosted probe");
      el("message").textContent = "";
    }
  } catch (error) {
    if (current === generation) el("message").textContent = error.message;
  } finally {
    if (current === generation) {
      el("run").disabled = !token;
      el("hostname").disabled = false;
    }
  }
};
el("target").onchange = () => { el("results").hidden = true; };
el("replay").onclick = () => setMode("replay");
el("live").onclick = () => setMode("live");
setMode("replay");


if (location.hostname.endsWith(".github.io")) {
  document.querySelector(".modes").hidden = true;
  el("message").textContent = "";
}


