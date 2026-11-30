#!/usr/bin/env python3
"""Stage 4 artifact: a packet capture in which the svc-sync credentials travel
in cleartext (FTP) buried inside realistic background traffic — ARP, DNS, and
HTTP noise — so the capture looks like an ordinary ops trace rather than a
planted file.

Credentials are derived from the per-build seed (derive.py). Control F8: the
only credential anywhere in the capture is svc-sync's.
"""
import argparse
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):
    if os.path.exists(os.path.join(_p, "derive.py")) and _p not in sys.path:
        sys.path.insert(0, _p)
from derive import load  # noqa: E402

from scapy.all import ARP, DNS, DNSQR, DNSRR, Ether, IP, Raw, TCP, UDP, wrpcap  # noqa: E402

GW = "10.10.10.1"
DMZ = "10.10.10.10"
INT = "10.10.10.20"
MAC_GW = "00:50:56:c0:00:01"
MAC_DMZ = "00:0c:29:3a:1b:04"
MAC_INT = "00:0c:29:7d:9e:22"


def _t(packets, start=1764500000.0, step=0.25):
    for i, pkt in enumerate(packets):
        pkt.time = start + i * step
    return packets


def build(password: str, user: str = "svc-sync"):
    p = []

    # Background: ARP resolution.
    p.append(Ether(src=MAC_DMZ, dst="ff:ff:ff:ff:ff:ff") / ARP(op=1, psrc=DMZ, pdst=GW))
    p.append(Ether(src=MAC_GW, dst=MAC_DMZ) / ARP(op=2, psrc=GW, hwsrc=MAC_GW, pdst=DMZ, hwdst=MAC_DMZ))

    # Background: DNS lookup for the internal file service.
    p.append(Ether(src=MAC_DMZ, dst=MAC_GW) / IP(src=DMZ, dst=GW) /
             UDP(sport=51112, dport=53) / DNS(id=0x1a2b, rd=1, qd=DNSQR(qname="files.meridian.local")))
    p.append(Ether(src=MAC_GW, dst=MAC_DMZ) / IP(src=GW, dst=DMZ) /
             UDP(sport=53, dport=51112) /
             DNS(id=0x1a2b, qr=1, aa=1, qd=DNSQR(qname="files.meridian.local"),
                 an=DNSRR(rrname="files.meridian.local", ttl=300, rdata=INT)))

    # Background: a routine HTTP status poll to the internal service.
    http_get = (b"GET /health HTTP/1.1\r\nHost: files.meridian.local\r\n"
                b"User-Agent: meridian-monitor/1.4\r\nAccept: */*\r\n\r\n")
    http_200 = (b"HTTP/1.1 200 OK\r\nServer: nginx\r\nContent-Type: text/plain\r\n"
                b"Content-Length: 2\r\n\r\nok")
    p.append(Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44010, dport=80, flags="S", seq=1000))
    p.append(Ether(src=MAC_INT, dst=MAC_DMZ) / IP(src=INT, dst=DMZ) / TCP(sport=80, dport=44010, flags="SA", seq=5000, ack=1001))
    p.append(Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44010, dport=80, flags="A", seq=1001, ack=5001))
    p.append(Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44010, dport=80, flags="PA", seq=1001, ack=5001) / Raw(http_get))
    p.append(Ether(src=MAC_INT, dst=MAC_DMZ) / IP(src=INT, dst=DMZ) / TCP(sport=80, dport=44010, flags="PA", seq=5001, ack=1001 + len(http_get)) / Raw(http_200))

    # The signal: nightly sync over cleartext FTP with the svc-sync credentials.
    def c2s(payload, seq, ack):
        return Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44112, dport=21, flags="PA", seq=seq, ack=ack) / Raw(payload)

    def s2c(payload, seq, ack):
        return Ether(src=MAC_INT, dst=MAC_DMZ) / IP(src=INT, dst=DMZ) / TCP(sport=21, dport=44112, flags="PA", seq=seq, ack=ack) / Raw(payload)

    p.append(Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44112, dport=21, flags="S", seq=2000))
    p.append(Ether(src=MAC_INT, dst=MAC_DMZ) / IP(src=INT, dst=DMZ) / TCP(sport=21, dport=44112, flags="SA", seq=9000, ack=2001))
    p.append(Ether(src=MAC_DMZ, dst=MAC_INT) / IP(src=DMZ, dst=INT) / TCP(sport=44112, dport=21, flags="A", seq=2001, ack=9001))
    p.append(s2c(b"220 files.meridian.local FTP (vsftpd)\r\n", 9001, 2001))
    p.append(c2s(b"USER " + user.encode() + b"\r\n", 2001, 9040))
    p.append(s2c(b"331 Please specify the password.\r\n", 9040, 2001 + 7 + len(user)))
    p.append(c2s(b"PASS " + password.encode() + b"\r\n", 2100, 9075))
    p.append(s2c(b"230 Login successful.\r\n", 9075, 2200))
    p.append(c2s(b"TYPE I\r\n", 2200, 9098))
    p.append(s2c(b"200 Switching to Binary mode.\r\n", 9098, 2208))
    p.append(c2s(b"STOR manifest-2026-11-29.csv\r\n", 2208, 9129))
    p.append(s2c(b"150 Ok to send data.\r\n", 9129, 2238))
    p.append(s2c(b"226 Transfer complete.\r\n", 9151, 2238))
    p.append(c2s(b"QUIT\r\n", 2238, 9175))
    p.append(s2c(b"221 Goodbye.\r\n", 9175, 2244))

    # Background: trailing DNS noise.
    p.append(Ether(src=MAC_DMZ, dst=MAC_GW) / IP(src=DMZ, dst=GW) /
             UDP(sport=51113, dport=53) / DNS(id=0x7f01, rd=1, qd=DNSQR(qname="pool.ntp.org")))

    return _t(p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    s = load(args.config)
    wrpcap(args.out, build(s.svc_sync))


if __name__ == "__main__":
    main()
