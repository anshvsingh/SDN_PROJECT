# Static Routing using SDN Controller
### SDN Mininet-based Simulation Project

---

## 📋 Problem Statement

In traditional networks, routing decisions are made by individual routers using distributed protocols (like OSPF or RIP), which makes it difficult to enforce specific paths or centrally manage traffic flow.

This project implements **Static Routing using an SDN (Software-Defined Networking) controller**, where a centralized **Ryu controller** pre-installs explicit **OpenFlow flow rules** on all switches before any traffic flows. This means:

- Routing paths are **defined by the controller**, not discovered dynamically by switches
- Every switch follows **fixed match-action rules** installed at startup
- The network behavior is **predictable, auditable, and centrally managed**

The goal is to demonstrate how SDN separates the control plane (Ryu controller) from the data plane (OVS switches), enabling precise, controller-driven packet forwarding along static paths.

**Topology:** `h1 — s1 — s2 — s3 — h2` (Linear, 3 switches, 2 hosts)

---

## 🛠️ Setup & Execution Steps

### Prerequisites

Install the required tools on Ubuntu:

```bash
# Update system
sudo apt update

# Install Mininet
sudo apt install mininet -y

# Install Python pip
sudo apt install python3-pip -y

# Install Ryu SDN controller
pip3 install ryu eventlet==0.30.2

# Install iperf for throughput testing
sudo apt install iperf -y

# Verify Mininet works
sudo mn --test pingall
```

---

### Project Files

```
sdn_project/
├── topology.py          # Mininet network topology
├── static_routing.py    # Ryu SDN controller with static flow rules
└── README.md
```

---

### Running the Project

> ⚠️ You need **two terminal windows** open side by side.

**Step 1 — Terminal 1: Start the Ryu Controller**

```bash
cd sdn_project
ryu-manager static_routing.py
```

You should see:
```
loading app static_routing.py
instantiating app static_routing.py of StaticRouter
StaticRouter controller started
```

---

**Step 2 — Terminal 2: Start the Mininet Topology**

```bash
cd sdn_project
sudo mn -c          # clean up any previous runs
sudo python3 topology.py
```

Once the Mininet CLI appears (`mininet>`), you will see in Terminal 1:
```
Switch connected: dpid=1
Flow installed on dpid=1, priority=0
Flow installed on dpid=1, priority=10
...
Switch connected: dpid=2
Switch connected: dpid=3
```

This confirms all 3 switches are connected and flow rules are installed.

---

### Test Commands (run inside Mininet CLI)

```bash
# Test 1: Basic ping
mininet> h1 ping h2 -c 5

# View flow tables on all switches
mininet> sh ovs-ofctl dump-flows s1
mininet> sh ovs-ofctl dump-flows s2
mininet> sh ovs-ofctl dump-flows s3

# Test 2: Throughput with iperf
mininet> h2 iperf -s &
mininet> h1 iperf -c 10.0.0.2 -t 10

# Regression Test: Delete rules and verify failure
mininet> sh ovs-ofctl del-flows s1
mininet> h1 ping h2 -c 3       # Should fail

# Reinstall rules (restart controller in Terminal 1)
# Then ping again
mininet> h1 ping h2 -c 5       # Should succeed again
```

---

## ✅ Expected Output

### Scenario 1 — Normal Packet Delivery (Ping Test)

```
mininet> h1 ping h2 -c 5
PING 10.0.0.2 (10.0.0.2) 56(84) bytes of data.
64 bytes from 10.0.0.2: icmp_seq=1 ttl=64 time=0.539 ms
64 bytes from 10.0.0.2: icmp_seq=2 ttl=64 time=0.082 ms
64 bytes from 10.0.0.2: icmp_seq=3 ttl=64 time=0.101 ms
64 bytes from 10.0.0.2: icmp_seq=4 ttl=64 time=0.100 ms
64 bytes from 10.0.0.2: icmp_seq=5 ttl=64 time=0.084 ms

--- 10.0.0.2 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4087ms
rtt min/avg/max/mdev = 0.082/0.181/0.539/0.179 ms
```

**Result:** 0% packet loss. All packets follow the static path h1 → s1 → s2 → s3 → h2.

---

### Flow Tables (ovs-ofctl dump-flows)

Each switch has pre-installed rules for:
- IPv4 forwarding (priority 10) in both directions
- ARP forwarding (priority 5) in both directions
- Table-miss rule (priority 0) → send to controller

```
# Example from s1:
priority=10, ip, in_port=s1-eth1, nw_dst=10.0.0.2  actions=output:s1-eth2
priority=10, ip, in_port=s1-eth2, nw_dst=10.0.0.1  actions=output:s1-eth1
priority=5,  arp, in_port=s1-eth1                   actions=output:s1-eth2
priority=5,  arp, in_port=s1-eth2                   actions=output:s1-eth1
priority=0                                           actions=CONTROLLER:65535
```

---

### Throughput Test (iperf)

```
mininet> h2 iperf -s &
mininet> h1 iperf -c 10.0.0.2 -t 10

Client connecting to 10.0.0.2, TCP port 5001
TCP window size: 5.19 MByte (default)
[ ID] Interval     Transfer     Bandwidth
[  3] 0.0-10.0 sec  81.7 GBytes  69.9 Gbits/sec
```

**Result:** ~69.9 Gbits/sec — high throughput as expected in a virtual/emulated network.

---

### Scenario 2 — Regression Test (Rule Reinstall)

**Step 1: Delete flow rules → Ping fails**
```
mininet> sh ovs-ofctl del-flows s1
mininet> h1 ping h2 -c 3

--- 10.0.0.2 ping statistics ---
3 packets transmitted, 0 received, 100% packet loss
```

**Step 2: Restart controller → Rules reinstalled → Ping works again**
```
mininet> h1 ping h2 -c 5

5 packets transmitted, 5 received, 0% packet loss
rtt min/avg/max/mdev = 0.061/0.150/0.399/0.125 ms
```

**Result:** Static path remains **identical** after rule reinstall — same route, same latency range. Regression test passed ✅

---

## 📁 Source Code

### topology.py

```python
from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.topo import Topo
from mininet.log import setLogLevel, info
from mininet.cli import CLI
import time

class StaticTopo(Topo):
    def build(self):
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')
        s3 = self.addSwitch('s3')

        h1 = self.addHost('h1', ip='10.0.0.1/24')
        h2 = self.addHost('h2', ip='10.0.0.2/24')

        self.addLink(h1, s1)
        self.addLink(s1, s2)
        self.addLink(s2, s3)
        self.addLink(s3, h2)

if __name__ == '__main__':
    setLogLevel('info')
    topo = StaticTopo()
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip='127.0.0.1', port=6633),
        switch=OVSSwitch
    )
    net.start()
    info('*** Waiting for controller to install flows...\n')
    time.sleep(3)
    CLI(net)
    net.stop()
```

### static_routing.py

```python
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet

class StaticRouter(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(StaticRouter, self).__init__(*args, **kwargs)
        print("StaticRouter controller started")

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        dpid = datapath.id
        print(f"Switch connected: dpid={dpid}")
        self.install_table_miss(datapath)
        self.install_static_rules(datapath, dpid)

    def install_table_miss(self, datapath):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, 0, match, actions)

    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                match=match, instructions=inst)
        datapath.send_msg(mod)
        print(f"Flow installed on dpid={datapath.id}, priority={priority}")

    def install_static_rules(self, datapath, dpid):
        parser = datapath.ofproto_parser

        # Rules for each switch: forward IPv4 + ARP in both directions
        for switch_dpid in [1, 2, 3]:
            if dpid == switch_dpid:
                # h1 -> h2 (IPv4)
                self.add_flow(datapath, 10,
                    parser.OFPMatch(in_port=1, eth_type=0x0800, ipv4_dst='10.0.0.2'),
                    [parser.OFPActionOutput(2)])
                # h2 -> h1 (IPv4)
                self.add_flow(datapath, 10,
                    parser.OFPMatch(in_port=2, eth_type=0x0800, ipv4_dst='10.0.0.1'),
                    [parser.OFPActionOutput(1)])
                # ARP forwarding
                self.add_flow(datapath, 5,
                    parser.OFPMatch(in_port=1, eth_type=0x0806),
                    [parser.OFPActionOutput(2)])
                self.add_flow(datapath, 5,
                    parser.OFPMatch(in_port=2, eth_type=0x0806),
                    [parser.OFPActionOutput(1)])

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        if eth.ethertype == 0x0806:  # Flood ARP packets
            actions = [parser.OFPActionOutput(ofproto.OFPP_FLOOD)]
            out = parser.OFPPacketOut(
                datapath=datapath, buffer_id=msg.buffer_id,
                in_port=in_port, actions=actions, data=msg.data)
            datapath.send_msg(out)
```

---

## 🔧 Tools Used

- **Mininet** — Network emulation
- **Ryu** — SDN Controller (OpenFlow 1.3)
- **Open vSwitch (OVS)** — Software switches
- **iperf** — Throughput measurement
- **ovs-ofctl** — Flow table inspection

---
