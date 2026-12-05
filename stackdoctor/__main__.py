"""Command-line entry point for Stack Doctor."""

import argparse
import json

from .diagnosis import diagnose


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Diagnose one hostname from this machine.")
    parser.add_argument("hostname")
    parser.add_argument("--port", type=int, default=443, help="HTTPS port (80 runs a TCP-only transport check)")
    parser.add_argument("--json", action="store_true", help="Print the full report as JSON")
    args = parser.parse_args(argv)
    try:
        report = diagnose(args.hostname, args.port)
    except ValueError as error:
        parser.error(str(error))
    finding = report["verdict"]
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"{report['hostname']} | {finding['status'].upper()} | {finding['layer'] or 'All checked layers'}")
        print(finding["explanation"])
        print("Confidence:", finding["confidence"])
        for item in finding["evidence"]:
            print("  -", item)
        for warning in finding["warnings"]:
            print("Warning:", warning)
        print("Next action:", finding["suggested_action"])
    return int(finding["status"] == "failed")


if __name__ == "__main__":
    raise SystemExit(main())

