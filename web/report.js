// Keep connection success separate from the completeness of routing observations.
function presentation(report) {
  const {dns, routing, tcp, https, verdict} = report;
  const hop = https?.hops.at(-1);
  const route = routing[0];
  const warning = routing.flatMap(row => row.warnings)[0];
  const partial = routing.some(row => row.status !== "observed");
  const missingOnly = partial && !warning && routing.every(row =>
    ["observed", "partial", "unavailable"].includes(row.status));
  const successful = hop?.http === "responded" && hop.status >= 200 && hop.status < 300;
  const limited = successful && missingOnly && verdict.layer === "IP/BGP"
    && verdict.status === "degraded" && dns.status === "healthy";
  const routingSummary = warning || (!route ? "" : !route.visibility && missingOnly
    ? "Route visibility unavailable" : partial ? "Incomplete routing observations" : route.prefix);
  const redirect = https?.outcome.startsWith("redirect_");
  const rows = [
    ["DNS", dns.status, dns.mismatch ? "Resolver answers differ" :
      dns.addresses.length ? "Resolved to " + dns.addresses[0] : verdict.explanation, dns],
    ["IP / BGP", !route ? "skipped" : missingOnly ? "partial" :
      warning || partial ? "degraded" : "healthy", routingSummary, routing],
    ["TCP", !tcp ? "skipped" : tcp.outcome !== "connected" || hop?.tcp === "failed" ? "failed" : "healthy",
      hop?.tcp === "failed" ? "Connection failed during HTTPS" :
      tcp?.outcome === "connected" ? "Connected on port " + tcp.port : tcp?.outcome, tcp],
    ["TLS", !hop || hop.tls === "skipped" ? "skipped" : hop.tls === "verified" ? "healthy" : "failed",
      hop?.tls === "verified" ? "Certificate verified" : hop?.detail || verdict.explanation,
      https?.hops.map(({tls,protocol,expires,san,valid_from,url,detail,verification_code}) =>
        ({tls,protocol,expires,san,valid_from,url,detail,verification_code}))],
    ["HTTP", !hop || hop.http === "skipped" ? "skipped" : hop.http === "failed" || hop.status >= 400
      ? "failed" : redirect ? "degraded" : "healthy",
      hop?.status ? "HTTP " + hop.status + (redirect ? " · Redirect stopped" : "") : hop?.detail, https]
  ];
  return {rows, limited, successful};
}

const states = {
  healthy: ["✓","Passed"], degraded: ["!","Warning"], partial: ["i","Partial data"],
  failed: ["×","Failed"], skipped: ["–","Skipped"]
};
const layers = ["DNS","IP/BGP","TCP","TLS","HTTP"];
const titles = ["DNS answers","Routing details","TCP connection","TLS certificate","HTTP response"];

function evidence(report, index, row) {
  const panel = el("detail");
  const [,status,,data] = row;
  const heading = node("div", undefined, "between");
  heading.append(node("h2", titles[index]), node("strong",states[status][1],"badge " + status));
  panel.replaceChildren(heading);
  if (status === "skipped") {
    panel.append(node("p","An earlier check prevented this layer from running."));
    return;
  }
  const list = node("dl");
  panel.append(list);
  function fact(label,value) {
    list.append(node("dt",label),node("dd",value ?? "Unavailable"));
  }
  const last = report.https?.hops.at(-1);
  if (index === 0) {
    for (const obs of data.observations) {
      fact(obs.resolver + " · " + obs.type, (obs.addresses.join(", ") || obs.outcome.replaceAll("_"," "))
        + (obs.ttl == null ? "" : " · TTL " + obs.ttl + "s"));
    }
  } else if (index === 1) {
    for (const route of data) {
      fact("IP address",route.address);
      fact("Prefix",route.prefix);
      for (const origin of route.origins) {
        fact("Origin ASN","AS" + origin.asn);
        fact("Network",origin.holder);
        fact("RPKI",origin.rpki);
        if (["valid","invalid"].includes(origin.rpki))
          list.lastChild.className = origin.rpki === "valid" ? "healthy" : "failed";
      }
      const visibility = route.visibility;
      fact("Route visibility",visibility ? visibility.seen + " of " + visibility.total + " peers" : "Unavailable");
      if (!visibility) list.lastChild.className = "partial";
    }
  } else if (index === 2) {
    fact("Address",data.address);
    fact("Port",data.port);
    fact("Initial connection",data.outcome);
    if (data.elapsed_ms != null) fact("Elapsed",data.elapsed_ms + " ms");
    if (last?.tcp === "failed") fact("HTTPS connection",last.detail || "Failed");
  } else if (index === 3) {
    fact("Verification",last.tls);
    fact("Protocol",last.protocol);
    fact("Expires",last.expires);
    if (last.detail) fact("Details",last.detail);
  } else {
    for (const hop of data.hops) {
      fact(hop.status ? "HTTP " + hop.status : hop.http,hop.url);
      if (hop.location) fact("Redirect",hop.location);
    }
    fact("Outcome",data.outcome.replaceAll("_"," "));
  }
  const v = report.verdict;
  if (v.layer === layers[index] || (!v.layer && index === 4)) {
    const next = node("div",undefined,"action");
    next.append(node("strong","Next step"),node("p",v.suggested_action));
    if (index === 1 && data[0].source === "RIPEstat") {
      const link = node("a","Open RIPEstat ↗");
      link.href = "https://stat.ripe.net/" + encodeURIComponent(data[0].address);
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      next.append(link);
    }
    panel.append(next);
  }
  const raw = node("details");
  raw.append(node("summary","Technical evidence"),node("pre",JSON.stringify(data,null,2)));
  panel.append(raw);
}

function render(report, sample) {
  const {rows, limited, successful} = presentation(report);
  const v = report.verdict;
  const ok = limited || v.status === "healthy";
  const box = el("verdict");
  box.className = "panel " + (ok ? "healthy" : v.status);
  const copy = node("div");
  copy.append(node("h2",ok && successful ? "Website reachable" : v.explanation));
  copy.append(node("p",limited ? "The probe reached " + report.hostname + " over HTTPS. Routing data was incomplete. This alone does not indicate an outage."
    : ok ? v.explanation : v.suggested_action));
  for (const warning of v.warnings) if (warning !== v.explanation) copy.append(node("p",warning));
  copy.append(node("small","Verdict confidence · " + v.confidence));
  box.replaceChildren(node("span",states[ok ? "healthy" : v.status][0],"mark"),copy);
  el("source").textContent = sample ? "Saved replay · " + sample : "Live check · Hosted probe · HTTPS";
  el("name").textContent = report.hostname;
  el("back").href = sample ? "#playground" : "#home";
  el("back").textContent = sample ? "All scenarios" : "New check";
  el("again").textContent = sample ? "↻ Replay" : "↻ Run again";
  el("again").onclick = () => sample ? render(report,sample) : startLive(report.hostname);
  function select(index) {
    Array.from(el("layers").children).forEach((item,i) => item.setAttribute("aria-pressed",String(i === index)));
    evidence(report,index,rows[index]);
  }
  el("layers").replaceChildren(...rows.map(([label,status,description],i) => {
    const item = node("button",undefined,"layer " + status);
    const text = node("span");
    text.append(node("b",label),node("small",status === "skipped" ? "Earlier check stopped" : description));
    item.append(node("span",states[status][0],"mark"),text,node("strong",states[status][1]));
    item.setAttribute("aria-controls","detail");
    item.onclick = () => {
      select(i);
      if (matchMedia("(max-width: 850px)").matches) el("detail").focus();
    };
    return item;
  }));
  select(v.layer ? layers.indexOf(v.layer) : 4);
  page("results");
}
