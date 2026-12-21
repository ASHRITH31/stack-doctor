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

## Stage 8E · Production release

Render deployed revision 39b2980 on the free service. The homepage showed the
updated hostname guidance and named dialogs. The Playground listed 11 scenarios.
The saved 404 scenario correctly isolated the failure to HTTP.

After the previous session required reauthentication, the signed-in hosted
report for www.youtube.com showed DNS, IP/BGP, TCP, TLS and HTTP passing.
The probe received HTTP 200 over verified HTTPS. The observed prefix
142.251.150.0/24 had a valid RPKI origin (AS15169) and visibility at 323 of
324 peers. Results describe this probe at the time of the check.

Google OAuth remained in Testing with one test user and incomplete branding.
The service enforces 30-second cooldowns per account, hostname and selected
address. These reset on process restart. There is no overall limit on concurrent
live checks. Keep the test audience while reviewing capacity and logging.
