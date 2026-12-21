# Ship

[Public replay site](https://ashrith31.github.io/stack-doctor/) · [Deployment run](https://github.com/ASHRITH31/stack-doctor/actions/runs/47754206370)

GitHub Pages publishes the web directory from main via GitHub Actions. The browser loads synthetic reports directly from replays.json. The static release has no dependency on an API startup. Use the README demo script for a walkthrough. The optional Python probe service requires separate hosting and operator-approved targets.

## Stage 8C · Production integration

[Stack Doctor on Render](https://stack-doctor.onrender.com/) serves the frontend and
FastAPI together. GitHub Pages remains the replay site. The Render service uses the
public repository on main. Check the deployed commit before manually deploying.

Release 5d46f39 versioned the JavaScript and CSS URLs after a returning browser
loaded old JavaScript with new HTML. Refresh the asset versions when changing
those files. Verify the homepage in a returning browser and run a saved scenario
before checking the signed-in flow. Keep authentication tokens out of reports.

A signed-in HTTPS check of www.google.com returned HTTP 200. Route visibility
was available but RPKI was unavailable. The dashboard reported reachability and
partial routing evidence separately. This verified the configured test account.
Access for other Google accounts was not tested.
