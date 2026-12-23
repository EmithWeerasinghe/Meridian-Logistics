#!/usr/bin/env python3
"""Write the flag files (Stages 5 and 8) and the resolved secrets file that the
Ansible roles consume.

out/user.txt, out/root.txt         -> placed on the VMs
out/secrets.generated.yml          -> build-only; the roles load it to seed
                                      accounts, the portal, and the admin bot.
                                      Never copied onto a VM.
"""
import argparse
import os
import sys

import yaml

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from derive import load  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = load(args.config)

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "user.txt"), "w", encoding="utf-8") as fh:
        fh.write(s.user_flag + "\n")
    with open(os.path.join(args.out, "root.txt"), "w", encoding="utf-8") as fh:
        fh.write(s.root_flag + "\n")

    with open(os.path.join(args.out, "secrets.generated.yml"), "w", encoding="utf-8") as fh:
        fh.write("# Generated from the build seed by make_flags.py. Build-only; do not\n"
                 "# commit and do not copy onto a VM.\n")
        yaml.safe_dump(s.as_dict(), fh, default_flow_style=False, sort_keys=True)


if __name__ == "__main__":
    main()
