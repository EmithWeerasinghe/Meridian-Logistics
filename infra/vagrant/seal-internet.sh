#!/usr/bin/env bash
# Seal step: remove the build-time internet access so the finished VM reaches
# only the isolated 10.10.10.0/24 segment. A dedicated nftables table drops any
# new outbound connection except to the segment; loopback and established
# replies stay, so in-range traffic and inbound SSH responses still work.
# Coexists with the common role's filter table (a drop in any base chain wins).
# Verified by tests/test_boot.py.
set -eu

install -d /etc/meridian
cat > /etc/meridian/seal.nft <<'NFT'
table inet meridian_seal {
  chain egress {
    type filter hook output priority 10; policy accept;
    oif "lo" accept
    ip daddr 10.10.10.0/24 accept
    ct state established,related accept
    ct state new drop
  }
}
NFT

cat > /etc/systemd/system/meridian-seal.service <<'UNIT'
[Unit]
Description=Meridian isolation seal (no outbound internet)
After=nftables.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/sbin/nft -f /etc/meridian/seal.nft
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
UNIT

systemctl enable meridian-seal.service
/usr/sbin/nft -f /etc/meridian/seal.nft
echo "[seal] outbound internet blocked; isolated to 10.10.10.0/24"
