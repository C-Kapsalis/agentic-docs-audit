#!/usr/bin/env python3
"""Create a folder for one unattended docs audit.

    python3 new-audit.py <name> --product "<Product name>" [--example <example>] \
        [--allow-domain <host>]...

Makes audits/<name>/ with:

- RUN-PROMPT.md, from kit/RUN-PROMPT.template.md, or from examples/<example>/ if given
- opencode.jsonc, with writes limited to that folder and fetches limited to the hosts
  you allow (plus github.com and raw.githubusercontent.com)
- empty notes/ and logs/ folders

audits/ is ignored by git, so what an audit finds stays on your machine.
Standard library only.
"""
import argparse
import os
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent
KIT = REPO / "kit"
SKILL = REPO / "skills" / "docs-audit-to-roadmap"
DEFAULT_HOSTS = ["github.com", "raw.githubusercontent.com"]
HOST = re.compile(r"^(\*\.)?[a-z0-9-]+(\.[a-z0-9-]+)+$")


def read_hosts(path):
    if not path.exists():
        return []
    return [l.strip() for l in path.read_text().splitlines()
            if l.strip() and not l.strip().startswith("#")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help="folder name under audits/, lowercase with hyphens, e.g. my-product")
    ap.add_argument("--product", required=True, help="the product's name, as the docs write it")
    ap.add_argument("--example", help="start from examples/<example>/ instead of the blank template")
    ap.add_argument("--allow-domain", action="append", default=[], metavar="HOST",
                    help="a host the agent may fetch pages from; repeat for each. *.example.com allowed")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.name):
        sys.exit("Use lowercase letters, digits and hyphens for the name.")

    audit = REPO / "audits" / args.name
    if audit.exists():
        sys.exit(f"{audit} already exists. Pick another name, or remove it yourself.")

    if args.example:
        src = REPO / "examples" / args.example
        if not (src / "RUN-PROMPT.md").exists():
            sys.exit(f"No example called {args.example!r} in examples/.")
        prompt = (src / "RUN-PROMPT.md").read_text(encoding="utf-8")
        hosts = read_hosts(src / "domains.txt")
    else:
        prompt = (KIT / "RUN-PROMPT.template.md").read_text(encoding="utf-8")
        hosts = []

    hosts = list(dict.fromkeys(DEFAULT_HOSTS + hosts + args.allow_domain))
    bad = [h for h in hosts if not HOST.match(h)]
    if bad:
        sys.exit(f"These don't look like host names: {bad}. Give hosts only, without https:// or paths.")

    model = os.environ.get("PRIMARY_MODEL", "meta/muse-ember-1.1:free")
    fill = {
        "{{PRODUCT}}": args.product,
        "{{SLUG}}": args.name,
        "{{SKILL_DIR}}": str(SKILL),
    }
    for key, value in fill.items():
        prompt = prompt.replace(key, value)

    allow = "\n".join(
        f'    {{ "action": "webfetch", "resource": "https://{h}/*", "effect": "allow" }},' for h in hosts)
    config = (KIT / "opencode.jsonc.template").read_text(encoding="utf-8")
    config = (config.replace("{{WEBFETCH_ALLOW}}", allow)
                    .replace("{{AUDIT_DIR}}", str(audit))
                    .replace("{{PRIMARY_MODEL}}", model))

    (audit / "notes").mkdir(parents=True)
    (audit / "logs").mkdir()
    (audit / "RUN-PROMPT.md").write_text(prompt, encoding="utf-8")
    (audit / "opencode.jsonc").write_text(config, encoding="utf-8")

    blanks = len(re.findall(r"<!-- FILL IN", prompt))
    print(f"Created {audit}")
    print(f"  fetches allowed from: {', '.join(hosts)}")
    if blanks:
        print(f"  RUN-PROMPT.md has {blanks} FILL IN blocks to complete before the first run.")
    print()
    print("Next:")
    print(f"  cd {audit.relative_to(REPO)}")
    print("  python3 -m venv .venv")
    print("  MAX_SESSIONS=1 python3 ../../kit/supervise.py     # smoke test")


if __name__ == "__main__":
    main()
