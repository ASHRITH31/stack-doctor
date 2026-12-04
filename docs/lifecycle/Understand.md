# Understand

When a hostname is unreachable, users often run several commands and manually piece together the results. Stack Doctor checks DNS, routing context, TCP, TLS, and HTTP and explains the first confirmed failure with supporting evidence and a next action.

The intended users are students, developers, and support engineers doing initial triage. The CLI tests from the user's machine. The public website offers saved replays and live checks against project-controlled hosts from the hosting environment.

Tools such as dig, curl, and mtr provide deeper views of specific layers or paths. Stack Doctor combines a bounded set of checks into a guided diagnosis. Routing observations provide context, and unavailable routing data does not stop connection checks.
