#!/usr/bin/env bash
# Packer's vagrant post-processor tags a VMware box as provider "vmware", but the
# vagrant-vmware-desktop provider expects "vmware_desktop". Retag the box's
# metadata, then register it. Idempotent; safe to re-run.
#
# Usage: retag-box.sh <path-to.box> [box-name]
set -euo pipefail

box="$1"
name="${2:-meridian/debian12}"
[ -f "$box" ] || { echo "retag-box: box not found: $box" >&2; exit 1; }

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# --force-local: a Windows path like D:\... has a colon that GNU tar would
# otherwise read as a remote host[:path].
tar --force-local -xf "$box" -C "$work"
sed -i -E 's/"provider":[[:space:]]*"vmware"/"provider": "vmware_desktop"/' "$work/metadata.json"
# Uncompressed tar: the vmdk is already compressed, so this is far faster than
# re-gzipping ~1 GB and vagrant accepts an uncompressed .box.
( cd "$work" && tar --force-local -cf "$box.new" . )
mv -f "$box.new" "$box"

echo "retag-box: provider set to vmware_desktop; registering $name"
vagrant box add --force --name "$name" --provider vmware_desktop "$box"
