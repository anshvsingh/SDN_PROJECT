from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet


class StaticRouter(app_manager.RyuApp):
    """
    Ryu SDN Controller - Static Routing

    Installs fixed OpenFlow rules on each switch at startup.
    No dynamic learning - all paths are pre-defined by the controller.

    Topology assumed:
        h1 (10.0.0.1) --- s1 --- s2 --- s3 --- h2 (10.0.0.2)

    Port mapping:
        s1: port1=h1,  port2=s2
        s2: port1=s1,  port2=s3
        s3: port1=s2,  port2=h2
    """

    # Use OpenFlow version 1.3
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(StaticRouter, self).__init__(*args, **kwargs)
        print("=" * 50)
        print("  StaticRouter SDN Controller Started")
        print("  Waiting for switches to connect...")
        print("=" * 50)

    # -------------------------------------------------------
    # EVENT: Switch connects to controller
    # Triggered once per switch during handshake (CONFIG_DISPATCHER)
    # -------------------------------------------------------
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        dpid = datapath.id
        print(f"\n[+] Switch connected: dpid={dpid}")

        # Step 1: Install table-miss rule (required for OpenFlow 1.3)
        self.install_table_miss(datapath)

        # Step 2: Install static IP + ARP forwarding rules
        self.install_static_rules(datapath, dpid)

    # -------------------------------------------------------
    # Table-miss rule: if no rule matches, send packet to controller
    # Priority 0 = lowest, acts as default/fallback rule
    # -------------------------------------------------------
    def install_table_miss(self, datapath):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Empty match = matches all packets
        match = parser.OFPMatch()

        # Action: send to controller (for ARP handling)
        actions = [parser.OFPActionOutput(
            ofproto.OFPP_CONTROLLER,
            ofproto.OFPCML_NO_BUFFER
        )]

        self.add_flow(datapath, priority=0, match=match, actions=actions)

    # -------------------------------------------------------
    # Core function: send a FlowMod message to install a rule
    # on the switch's flow table
    # -------------------------------------------------------
    def add_flow(self, datapath, priority, match, actions):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Instruction: apply actions immediately
        instructions = [parser.OFPInstructionActions(
            ofproto.OFPIT_APPLY_ACTIONS,
            actions
        )]

        # Build the FlowMod message
        flow_mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            match=match,
            instructions=instructions
        )

        # Send rule to switch
        datapath.send_msg(flow_mod)
        print(f"    [Flow] dpid={datapath.id} | priority={priority} | match={match}")

    # -------------------------------------------------------
    # Install static forwarding rules per switch
    # Rules are based on: incoming port + destination IP
    # -------------------------------------------------------
    def install_static_rules(self, datapath, dpid):
        parser = datapath.ofproto_parser

        print(f"  Installing static rules on switch dpid={dpid}...")

        if dpid == 1:
            # s1: h1 on port1, s2 on port2

            # IPv4: h1 -> h2 | in port1, dst 10.0.0.2 -> out port2
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=1, eth_type=0x0800, ipv4_dst='10.0.0.2'),
                actions=[parser.OFPActionOutput(2)])

            # IPv4: h2 -> h1 | in port2, dst 10.0.0.1 -> out port1
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=2, eth_type=0x0800, ipv4_dst='10.0.0.1'),
                actions=[parser.OFPActionOutput(1)])

            # ARP: port1 -> port2
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=1, eth_type=0x0806),
                actions=[parser.OFPActionOutput(2)])

            # ARP: port2 -> port1
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=2, eth_type=0x0806),
                actions=[parser.OFPActionOutput(1)])

        elif dpid == 2:
            # s2: s1 on port1, s3 on port2

            # IPv4: h1 -> h2 | in port1, dst 10.0.0.2 -> out port2
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=1, eth_type=0x0800, ipv4_dst='10.0.0.2'),
                actions=[parser.OFPActionOutput(2)])

            # IPv4: h2 -> h1 | in port2, dst 10.0.0.1 -> out port1
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=2, eth_type=0x0800, ipv4_dst='10.0.0.1'),
                actions=[parser.OFPActionOutput(1)])

            # ARP: port1 -> port2
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=1, eth_type=0x0806),
                actions=[parser.OFPActionOutput(2)])

            # ARP: port2 -> port1
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=2, eth_type=0x0806),
                actions=[parser.OFPActionOutput(1)])

        elif dpid == 3:
            # s3: s2 on port1, h2 on port2

            # IPv4: h1 -> h2 | in port1, dst 10.0.0.2 -> out port2
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=1, eth_type=0x0800, ipv4_dst='10.0.0.2'),
                actions=[parser.OFPActionOutput(2)])

            # IPv4: h2 -> h1 | in port2, dst 10.0.0.1 -> out port1
            self.add_flow(datapath, priority=10,
                match=parser.OFPMatch(in_port=2, eth_type=0x0800, ipv4_dst='10.0.0.1'),
                actions=[parser.OFPActionOutput(1)])

            # ARP: port1 -> port2
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=1, eth_type=0x0806),
                actions=[parser.OFPActionOutput(2)])

            # ARP: port2 -> port1
            self.add_flow(datapath, priority=5,
                match=parser.OFPMatch(in_port=2, eth_type=0x0806),
                actions=[parser.OFPActionOutput(1)])

        else:
            print(f"  [!] Unknown switch dpid={dpid}, no rules installed.")

    # -------------------------------------------------------
    # EVENT: Packet sent to controller (table-miss hit)
    # Handles ARP packets by flooding so hosts resolve MACs
    # -------------------------------------------------------
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        # Parse the incoming packet
        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)

        if eth is None:
            return

        # Handle ARP: flood so hosts can resolve each other's MAC address
        if eth.ethertype == 0x0806:
            print(f"  [ARP] Flooding ARP on dpid={datapath.id}, in_port={in_port}")
            actions = [parser.OFPActionOutput(ofproto.OFPP_FLOOD)]
            out = parser.OFPPacketOut(
                datapath=datapath,
                buffer_id=msg.buffer_id,
                in_port=in_port,
                actions=actions,
                data=msg.data
            )
            datapath.send_msg(out)
