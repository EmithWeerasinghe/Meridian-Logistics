# Meridian Logistics

> **Stub.** This README is a placeholder to be expanded during the build phase.

A single-player, medium-difficulty purple-team CTF range: three VMs on an
isolated VMware network. The authoritative design is **[docs/DESIGN.md](docs/DESIGN.md)**
(frozen at v1.0); this repository builds what that document specifies.

## Quick start

Requirements: VMware Workstation/Fusion, Packer, Vagrant (with the VMware
plugin), and Ansible, at the versions pinned in [`versions.env`](versions.env).

```
make build        # Packer builds the pinned Debian base box
make start-lite   # bring the range up in Lite mode (16 GB laptop)
make test         # run chain and anti-shortcut control tests
make reset        # tear everything down
```

`make start-full` brings the range up with larger resource allocations.

## Layout

| Path | Contents |
|------|----------|
| `infra/` | Packer base-box build, Vagrant lifecycle, Ansible provisioning |
| `services/` | Application source: DMZ portal, admin bot, wiki, git |
| `artifacts/` | Generators for the CTF artifacts (polyglot, PCAP, XOR blob, vault, sudo helper, flags) |
| `solutions/` | Author write-ups, one per stage |
| `dashboard/` | Purple-team detection-coverage dashboard |
| `docs/` | Design document and build notes |
| `tests/` | End-to-end chain tests and anti-shortcut control checks |

## Versions

All toolchain versions are pinned in [`versions.env`](versions.env); in-VM
software versions in `infra/ansible/group_vars/all/versions.yml`. The Debian ISO
checksum and any upstream download hashes must be verified before the first
build.

## Open build-time decisions

Design decisions **D1–D4** (SIEM platform, wiki/git software, guest distribution,
Suricata visibility) are not yet settled — see `docs/DESIGN.md` §12. This
scaffold follows the document's provisional leans (Debian 12, Wazuh,
DokuWiki + Gitea). Changing them means editing the pinned versions and the
matching Ansible roles only; the attack chain and the §7.5 controls are fixed.

## Safety

The range is built for an **isolated** host-only VMware network with no NAT and
no outbound access. It contains intentionally vulnerable software and must never
be exposed to a production or public network.
