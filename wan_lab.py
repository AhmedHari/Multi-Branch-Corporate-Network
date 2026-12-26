"""Generate Cisco IOS OSPF configurations and model shortest paths after link failures."""
import argparse, heapq, ipaddress, json
from pathlib import Path
def load(path="topology.json"):return json.loads(Path(path).read_text())
def net(value,prefix):
    n=ipaddress.ip_network(value)
    if n.version!=4 or n.prefixlen!=prefix:raise ValueError(f"Expected IPv4 /{prefix}: {value}")
    return n
def validate(m):
    routers={r["name"]:r for r in m["routers"]}
    if len(routers)!=len(m["routers"]) or len(routers)<2 or len({r["rid"] for r in routers.values()})!=len(routers):raise ValueError("Invalid or duplicate router")
    subnets=[net(r["lan"],24) for r in routers.values()]+[net(r["rid"]+"/32",32) for r in routers.values()]
    ids=set();ports={(r,"GigabitEthernet0/0") for r in routers}
    for l in m["links"]:
        if l["id"] in ids or l["a"]==l["b"] or any(l[x] not in routers for x in ("a","b")):raise ValueError("Invalid link")
        ids.add(l["id"])
        if type(l["cost"]) is not int or not 1<=l["cost"]<=65535:raise ValueError("Invalid cost")
        for side in ("a","b"):
            p=(l[side],l[side+"_port"])
            if p in ports or p[1] not in ("GigabitEthernet0/1","GigabitEthernet0/2"):raise ValueError("Invalid/reused interface")
            ports.add(p)
        subnets.append(net(l["subnet"],30))
    for i,n in enumerate(subnets):
        if any(n.overlaps(other) for other in subnets[i+1:]):raise ValueError("Overlapping subnet")
    return routers
def route(m,source,destination,down=()):
    g={name:[] for name in validate(m)}
    if source not in g or destination not in g or set(down)-{l["id"] for l in m["links"]}:raise ValueError("Unknown endpoint or failed link")
    for l in m["links"]:
        if l["id"] not in down:
            g[l["a"]].append((l["b"],l["cost"]));g[l["b"]].append((l["a"],l["cost"]))
    q=[(0,(source,))];seen=set()
    while q:
        cost,path=heapq.heappop(q);node=path[-1]
        if node in seen:continue
        if node==destination:return cost,path
        seen.add(node)
        for neighbor,c in g[node]:
            if neighbor not in seen:heapq.heappush(q,(cost+c,path+(neighbor,)))
    return None
def generate(m):
    out={}
    for name,r in validate(m).items():
        lan=net(r["lan"],24);rid=r["rid"];wan=[];advertise=[lan,net(rid+"/32",32)]
        lines=["enable","configure terminal",f"hostname {name}","no ip domain-lookup","interface GigabitEthernet0/0",f" ip address {lan.network_address+1} {lan.netmask}"," no shutdown"," exit","interface Loopback0",f" ip address {rid} 255.255.255.255"," exit"]
        for l in m["links"]:
            if name not in (l["a"],l["b"]):continue
            side="a" if name==l["a"] else "b";network=net(l["subnet"],30);port=l[side+"_port"];wan.append(port);advertise.append(network)
            addr=network.network_address+(1 if side=="a" else 2)
            lines += [f"interface {port}",f" description WAN {l['id']}",f" ip address {addr} {network.netmask}",f" ip ospf cost {l['cost']}"," ip ospf network point-to-point"," no shutdown"," exit"]
        lines += ["router ospf 1",f" router-id {rid}"," passive-interface default",*[f" no passive-interface {p}" for p in wan],*[f" network {n.network_address} {n.hostmask} area 0" for n in advertise]," exit","end","copy running-config startup-config"]
        out[name+".txt"]="\n".join(lines)+"\n"
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("command",choices=["check","generate","route","demo"]);p.add_argument("--topology",default="topology.json");p.add_argument("--out",default="configs");p.add_argument("--source",default="HQ");p.add_argument("--destination",default="BRANCH-A");p.add_argument("--down",action="append",default=[]);a=p.parse_args()
    m=load(a.topology);validate(m)
    if a.command=="check":print("PASS: topology, interface allocation, subnets, router IDs, cost range")
    elif a.command=="generate":
        d=Path(a.out);d.mkdir(parents=True,exist_ok=True)
        for name,content in generate(m).items():(d/name).write_text(content);print(d/name)
    elif a.command=="route":print(route(m,a.source,a.destination,a.down) or "UNREACHABLE")
    else:
        for down in [[],["HQ-A"],["HQ-A","A-B"],[]]:print("Failed:",down or "none","=>",route(m,"HQ","BRANCH-A",down) or "UNREACHABLE")
        print("Model only; no live IOS convergence measured.")
if __name__=="__main__":main()
