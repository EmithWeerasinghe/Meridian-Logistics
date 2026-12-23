#!/usr/bin/env bash
# Defender-only mode: replay the recorded attack so every detection fires
# without running the live intrusion. Run on meridian-defender as root.
#
#   - Host logs are streamed into a directory the Wazuh manager tails, so they
#     flow through the decoders and rules into the alerts index.
#   - The packet capture is replayed through Suricata's monitor interface.
set -euo pipefail

DATASET="${DATASET:-/opt/meridian/dataset}"
REPLAY_DIR="${REPLAY_DIR:-/var/log/meridian-replay}"
PCAP="${PCAP:-/opt/meridian/dataset/sync.pcap}"
IFACE="${IFACE:-ens37}"   # Suricata monitor interface (D1)

mkdir -p "${REPLAY_DIR}"

echo "[*] Streaming host logs into ${REPLAY_DIR} (Wazuh manager tails this)..."
for f in portal.log nginx_access.log audit-dmz.log auth-internal.log audit-internal.log; do
  [ -f "${DATASET}/${f}" ] || { echo "    missing ${f}, skipping"; continue; }
  # Re-stamp to 'now' so alerts land in the live window, then append line by line.
  while IFS= read -r line; do
    printf '%s %s\n' "$(date --iso-8601=seconds)" "${line#* }" >> "${REPLAY_DIR}/${f}"
    sleep 0.2
  done < "${DATASET}/${f}"
done

if [ -f "${PCAP}" ] && command -v tcpreplay >/dev/null; then
  echo "[*] Replaying ${PCAP} through ${IFACE} for Suricata..."
  tcpreplay --intf1="${IFACE}" "${PCAP}" || echo "    tcpreplay failed (check IFACE)"
else
  echo "[*] Skipping pcap replay (no tcpreplay or no capture); feeding eve.json instead."
  cat "${DATASET}/suricata-eve.json" >> /var/log/suricata/eve.json 2>/dev/null || true
fi

echo "[*] Replay complete. Review the alerts (Wazuh CLI/API and alerts.json, or the SOC dashboard if imported)."
