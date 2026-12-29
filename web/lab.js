// Recorded stdout from the local Step 2 exchange. Playback intervals are illustrative.
(() => {
  const events = [
    ["Client","06:15:57.819857","Request started","The client starts its timer before opening a TCP connection and requesting /hello."],
    ["Worker","06:15:57.827856","Request received","The worker read the HTTP request and checked the request ID. We now have evidence that the application received it."],
    ["Worker","06:15:57.827856","Reply prepared","Preparing the fixed greeting took 0.001 ms. Two events can share a clock reading even when the code ran in sequence."],
    ["Worker","06:15:57.828894","Response written","The worker wrote the reply to its socket. We still need the client’s observation to confirm delivery."],
    ["Client","06:15:57.828894","Response verified","The client verified HTTP 200, the matching request ID and the greeting “Hello, Client”. The exchange succeeded."]
  ];
  const get = id => document.getElementById(id);
  const lab = get("research");
  const play = get("replayLab");
  const buttons = events.map(([role,time,label],index) => {
    const row = document.createElement("li");
    const button = document.createElement("button");
    const stamp = document.createElement("span");
    stamp.textContent = role + " · " + time;
    button.append(label,stamp);
    button.onclick = () => select(index);
    row.append(button);
    get("labSteps").append(row);
    return button;
  });
  let timer;
  function stop() {
    clearTimeout(timer);
    timer = undefined;
    lab.removeAttribute("data-flight");
    play.lastChild.textContent = "Replay exchange";
  }
  function select(index, playing = false) {
    stop();
    buttons.forEach((button,i) => button.setAttribute("aria-pressed",String(i === index)));
    const [role,,label,note] = events[index];
    lab.dataset.role = role;
    get("labStage").textContent = role + " · " + label;
    get("labNote").textContent = label + ". " + note;
    if (!playing || index === events.length - 1) return;
    if (index === 0) lab.dataset.flight = "out";
    if (index === 3) lab.dataset.flight = "back";
    play.lastChild.textContent = "Stop replay";
    timer = setTimeout(() => select(index + 1,true),1100);
  }
  get("clientNode").onclick = () => select(0);
  get("workerNode").onclick = () => select(1);
  play.onclick = () => timer === undefined ? select(0,true) : stop();
  get("copyCommand").onclick = async () => {
    try {
      await navigator.clipboard.writeText(get("runCommand").textContent);
      get("copyStatus").textContent = "Copied. Run it from the repository root.";
    } catch {
      get("copyStatus").textContent = "Copy is unavailable. Select the command and copy it manually.";
    }
  };
  window.stopLabReplay = stop;
  select(4);
})();
