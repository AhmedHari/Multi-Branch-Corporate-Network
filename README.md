# Multi-Branch Corporate Network — OSPF Redundancy Lab

A fictional organization needs three routed LANs and resilient WAN connectivity. This repo generates Cisco IOS templates and models expected routes during link failures.

```text
                       HQ (10.60.10.0/24)
                       /    \
              cost 10 /      \ cost 10
               HQ-A  /        \ HQ-B
            BRANCH-A -------- BRANCH-B
         10.60.20.0/24   A-B  10.60.30.0/24
                       cost 30
```

| Link | A interface / IP | B interface / IP | Cost |
|---|---|---|---:|
| HQ-A | HQ G0/1 10.60.100.1/30 | A G0/1 10.60.100.2/30 | 10 |
| HQ-B | HQ G0/2 10.60.100.5/30 | B G0/1 10.60.100.6/30 | 10 |
| A-B | A G0/2 10.60.100.9/30 | B G0/2 10.60.100.10/30 | 30 |

Three Cisco 2911 routers, three 2960 switches, one PC per site. G0/0 connects to local LAN switch; gateway .1 and PC .10 within each /24. OSPF area 0, /32 loopback IDs, passive LAN interfaces, point-to-point WAN interfaces. No internet, NAT, VPN or encryption is implemented.

## Generate and test

Python 3.10+, no dependencies.

```bash
python3 -m unittest -v test_wan.py
python3 wan_lab.py check
python3 wan_lab.py generate
python3 wan_lab.py demo
python3 wan_lab.py route --source BRANCH-A --destination BRANCH-B
python3 wan_lab.py route --source HQ --destination BRANCH-A --down HQ-A
```

Output: configs/HQ.txt, configs/BRANCH-A.txt, configs/BRANCH-B.txt. The model uses Dijkstra shortest path with symmetric link costs. It does not emulate adjacency timing, LSAs, ECMP, router forwarding or convergence.

## Packet Tracer workplace assignment

1. Build and cable the topology. Apply generated CLI sections one at a time on each matching router; confirm interface/model support. Save settings. Configure PC IPs and gateway.
2. Inspect show ip interface brief, show ip ospf neighbor, show ip route ospf, show ip ospf interface brief. Capture observed adjacencies/routes.
3. Ping and perform traceroute/tracert between authorized lab PCs.
4. On the isolated lab HQ, shut down G0/1; wait for observed convergence, capture route via branch B. Shut down A-B on one end; verify branch A unreachable. Restore both links and verify recovery.

| Scenario | Expected path HQ to A | Link cost |
|---|---|---:|
| Normal | HQ → A | 10 |
| HQ-A down | HQ → B → A | 40 |
| HQ-A and A-B down | unreachable | — |
| Restored | HQ → A | 10 |

Branch A to B should select A → HQ → B (20) rather than direct (30). Model costs exclude destination LAN-interface cost. Actual IOS route metrics and convergence must be measured, not inferred.

Troubleshoot incorrect masks, area, network type, passive interface and cost. Document impact, hypothesis, CLI evidence, restoration and rollback. Save actual .pkt, traces and snapshots. Evidence.txt records actual offline model and generation tests; Packet Tracer/IOS unavailable here. No physical network security or availability claims. AI-assisted project; independently verify on your own lab before claiming hands-on OSPF experience.
