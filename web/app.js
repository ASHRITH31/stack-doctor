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
async function setMode(next) {
  const current = ++generation;
  mode = next;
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
      const response = await fetch("/api/hosts");
      if (!response.ok) throw Error();
      options = await response.json();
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
    const response = await fetch("/api/run/" + encodeURIComponent(target),{method:"POST"});
    const report = await response.json();
    if (!response.ok) throw Error(report.detail || "Live diagnosis failed.");
    if (current === generation) {
      render(report,"Live run · hosted probe");
      el("message").textContent = "";
    }
  } catch (error) {
    if (current === generation) el("message").textContent = error.message;
  } finally {
    if (current === generation) el("run").disabled = false;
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
