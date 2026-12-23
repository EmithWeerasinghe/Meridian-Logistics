#!/usr/bin/env python3
"""Stage 4 solver: recover the svc-sync credentials from the capture.

Scans the FTP control stream for cleartext USER/PASS, ignoring the surrounding
ARP/DNS/HTTP background traffic.
"""
import sys

from scapy.all import Raw, TCP, rdpcap


def solve(path: str):
    user = password = None
    for pkt in rdpcap(path):
        if not pkt.haslayer(Raw):
            continue
        # FTP control channel only.
        if not (pkt.haslayer(TCP) and (pkt[TCP].dport == 21 or pkt[TCP].sport == 21)):
            continue
        line = bytes(pkt[Raw].load).strip()
        if line.startswith(b"USER "):
            user = line[5:].decode(errors="replace")
        elif line.startswith(b"PASS "):
            password = line[5:].decode(errors="replace")
    return user, password


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "../../artifacts/out/sync.pcap"
    user, password = solve(path)
    if user and password:
        print(f"svc-sync credentials: {user}:{password}")
    else:
        sys.exit("no cleartext credentials found")
