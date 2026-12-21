# Review

On 2026-12-07 the local preview at 375 CSS pixels showed the Page missing replay with HTTP 404, the requested URL and an action. The published page at 390 CSS pixels displayed the Invalid route origin replay with degraded IP / BGP and healthy HTTP. Neither check showed horizontal overflow. These were browser viewport checks. The public interface offers 11 synthetic scenarios and hides the live control.

The offline suite covers rejection of unknown hosts, pin mismatches and repeated runs. Real hosted probes remain unverified because the approved target list is empty.

## Stage 8D · UI and public access review

The Edge run covered 11 scenarios and 55 layer selections. The automated axe
checks found no violations in the nine selected views after the contrast fix.
This does not establish full accessibility conformance. Screen reader testing,
physical devices and other browser engines remain unverified.

The existing hosted API verifies Google credentials, checks DNS answers before
connecting, pins one destination, uses HTTPS on port 443 and stops at off-origin
redirects. Mocked tests cover unauthorized requests, mixed address sets and
cooldowns. These checks do not constitute an independent security audit.

Keep the current test audience for now. Only a test account has been confirmed.
Before broader access, review OAuth branding and privacy disclosures, confirm
who can sign in, and verify how hostnames in request paths are logged and retained.
Cooldowns live in one process and reset at restart. The public route lacks a
service-wide concurrency cap. Review aggregate capacity and abuse controls
before expanding access. Cancelling a browser request can leave work running
on the hosted probe. No server permissions or audience settings changed in 8D.
