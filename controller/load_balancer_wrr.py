
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import (
    CONFIG_DISPATCHER,
    MAIN_DISPATCHER,
    set_ev_cls
)
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import (
    packet,
    ethernet,
    arp,
    ipv4,
    tcp,
    ether_types
)


class LoadBalancer(app_manager.RyuApp):

    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    # ==================================================
    # 1. VIRTUAL IP CONFIGURATION
    # ==================================================

    VIP = '10.0.0.100'
    VIP_MAC = '02:00:00:00:00:64'
    SERVICE_PORT = 80

    # ==================================================
    # 2. WEB SERVER CONFIGURATION
    # ==================================================

    SERVERS = [
        {
            'name': 'Server 1',
            'ip': '10.0.0.3',
            'mac': '00:00:00:00:00:03',
            'port': 3,
            'weight': 3
        },
        {
            'name': 'Server 2',
            'ip': '10.0.0.4',
            'mac': '00:00:00:00:00:04',
            'port': 4,
            'weight': 2
        },
        {
            'name': 'Server 3',
            'ip': '10.0.0.5',
            'mac': '00:00:00:00:00:05',
            'port': 5,
            'weight': 1
        }
    ]

    # ==================================================
    # 3. CLIENT CONFIGURATION
    # ==================================================

    CLIENTS = {
        '10.0.0.1': {
            'name': 'Client 1',
            'mac': '00:00:00:00:00:01',
            'port': 1
        },
        '10.0.0.2': {
            'name': 'Client 2',
            'mac': '00:00:00:00:00:02',
            'port': 2
        }
    }

    FLOW_IDLE_TIMEOUT = 300

    # ==================================================
    # 4. INITIALIZATION
    # ==================================================

    def __init__(self, *args, **kwargs):
        super(LoadBalancer, self).__init__(*args, **kwargs)

        # Weighted Round Robin schedule: 3:2:1
        self.wrr_schedule = []

        for server in self.SERVERS:
            self.wrr_schedule.extend(
                [server] * server['weight']
            )

        self.wrr_index = 0

        # Basic MAC learning for non-VIP traffic
        self.mac_to_port = {}

        self.logger.info('SDN Load Balancer initialized')
        self.logger.info('VIP: %s', self.VIP)
        self.logger.info(
            'WRR schedule: %s',
            [s['name'] for s in self.wrr_schedule]
        )

    # ==================================================
    # 5. WEIGHTED ROUND ROBIN ALGORITHM
    # ==================================================

    def select_server(self):

        server = self.wrr_schedule[self.wrr_index]

        self.wrr_index = (
            self.wrr_index + 1
        ) % len(self.wrr_schedule)

        self.logger.info(
            '[WEIGHTED ROUND ROBIN] Selected %s (%s), weight=%s',
            server['name'],
            server['ip'],
            server['weight']
        )

        return server

    # ==================================================
    # 6. ADD OPENFLOW RULE
    # ==================================================

    def add_flow(
        self,
        datapath,
        priority,
        match,
        actions,
        idle_timeout=FLOW_IDLE_TIMEOUT
    ):

        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        instructions = [
            parser.OFPInstructionActions(
                ofproto.OFPIT_APPLY_ACTIONS,
                actions
            )
        ]

        flow_mod = parser.OFPFlowMod(
            datapath=datapath,
            priority=priority,
            match=match,
            instructions=instructions,
            idle_timeout=idle_timeout
        )

        datapath.send_msg(flow_mod)

    # ==================================================
    # 7. SEND ARP REPLY
    # ==================================================

    def send_arp_reply(
        self,
        datapath,
        in_port,
        src_ip,
        src_mac,
        dst_ip,
        dst_mac
    ):

        pkt = packet.Packet()

        pkt.add_protocol(
            ethernet.ethernet(
                dst=dst_mac,
                src=src_mac,
                ethertype=ether_types.ETH_TYPE_ARP
            )
        )

        pkt.add_protocol(
            arp.arp(
                hwtype=1,
                proto=ether_types.ETH_TYPE_IP,
                hlen=6,
                plen=4,
                opcode=arp.ARP_REPLY,
                src_mac=src_mac,
                src_ip=src_ip,
                dst_mac=dst_mac,
                dst_ip=dst_ip
            )
        )

        pkt.serialize()

        parser = datapath.ofproto_parser

        actions = [
            parser.OFPActionOutput(in_port)
        ]

        out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=datapath.ofproto.OFP_NO_BUFFER,
            in_port=datapath.ofproto.OFPP_CONTROLLER,
            actions=actions,
            data=pkt.data
        )

        datapath.send_msg(out)

        self.logger.info(
            '[PROXY ARP] %s is at %s',
            src_ip,
            src_mac
        )

    # ==================================================
    # 8. HANDLE ARP REQUESTS
    # ==================================================

    def handle_arp(self, datapath, in_port, arp_pkt):

        if arp_pkt.opcode != arp.ARP_REQUEST:
            return False

        # --------------------------------------------------
        # Case 1: Client asks for VIP MAC
        # --------------------------------------------------

        if arp_pkt.dst_ip == self.VIP:

            client = self.CLIENTS.get(arp_pkt.src_ip)

            if client and in_port == client['port']:

                self.send_arp_reply(
                    datapath,
                    in_port,
                    self.VIP,
                    self.VIP_MAC,
                    arp_pkt.src_ip,
                    arp_pkt.src_mac
                )

                return True

        # --------------------------------------------------
        # Case 2: Web server asks for client MAC
        # --------------------------------------------------

        server = next(
            (
                s for s in self.SERVERS
                if s['ip'] == arp_pkt.src_ip
                and s['port'] == in_port
            ),
            None
        )

        if server:

            client = self.CLIENTS.get(arp_pkt.dst_ip)

            if client:

                self.send_arp_reply(
                    datapath,
                    in_port,
                    arp_pkt.dst_ip,
                    client['mac'],
                    server['ip'],
                    server['mac']
                )

                return True

        return False

    # ==================================================
    # 9. INSTALL FORWARD AND REVERSE FLOWS
    # ==================================================

    def install_connection_flows(
        self,
        datapath,
        client,
        server,
        client_ip,
        client_port
    ):

        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto

        # --------------------------------------------------
        # Forward direction:
        # Client -> VIP becomes Client -> Real Server
        # --------------------------------------------------

        forward_match = parser.OFPMatch(
            in_port=client['port'],
            eth_type=ether_types.ETH_TYPE_IP,
            ip_proto=6,
            ipv4_src=client_ip,
            ipv4_dst=self.VIP,
            tcp_src=client_port,
            tcp_dst=self.SERVICE_PORT
        )

        forward_actions = [
            parser.OFPActionSetField(
                eth_dst=server['mac']
            ),
            parser.OFPActionSetField(
                ipv4_dst=server['ip']
            ),
            parser.OFPActionOutput(
                server['port']
            )
        ]

        self.add_flow(
            datapath,
            100,
            forward_match,
            forward_actions
        )

        # --------------------------------------------------
        # Reverse direction:
        # Real Server -> Client becomes VIP -> Client
        # --------------------------------------------------

        reverse_match = parser.OFPMatch(
            in_port=server['port'],
            eth_type=ether_types.ETH_TYPE_IP,
            ip_proto=6,
            ipv4_src=server['ip'],
            ipv4_dst=client_ip,
            tcp_src=self.SERVICE_PORT,
            tcp_dst=client_port
        )

        reverse_actions = [
            parser.OFPActionSetField(
                eth_src=self.VIP_MAC
            ),
            parser.OFPActionSetField(
                ipv4_src=self.VIP
            ),
            parser.OFPActionOutput(
                client['port']
            )
        ]

        self.add_flow(
            datapath,
            100,
            reverse_match,
            reverse_actions
        )

        # Return actions for the first packet
        return forward_actions

    # ==================================================
    # 10. HANDLE NEW TCP CONNECTION
    # ==================================================

    def handle_vip_tcp(
        self,
        msg,
        in_port,
        ip_pkt,
        tcp_pkt
    ):

        datapath = msg.datapath
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto

        client = self.CLIENTS.get(ip_pkt.src)

        if client is None:
            return

        if in_port != client['port']:
            return

        # Only process a new TCP SYN (SYN=1, ACK=0)
        is_new_syn = (
            (tcp_pkt.bits & tcp.TCP_SYN)
            and not (tcp_pkt.bits & tcp.TCP_ACK)
        )

        if not is_new_syn:
            return

        # Select backend using Weighted Round Robin
        server = self.select_server()

        # Install forward and reverse flows
        forward_actions = self.install_connection_flows(
            datapath,
            client,
            server,
            ip_pkt.src,
            tcp_pkt.src_port
        )

        # Send the first SYN packet immediately
        packet_out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=ofproto.OFP_NO_BUFFER,
            in_port=in_port,
            actions=forward_actions,
            data=msg.data
        )

        datapath.send_msg(packet_out)

        self.logger.info(
            '[NEW CONNECTION] %s:%s -> %s:%s via %s',
            ip_pkt.src,
            tcp_pkt.src_port,
            self.VIP,
            self.SERVICE_PORT,
            server['ip']
        )

    # ==================================================
    # 11. BASIC L2 FORWARDING
    # ==================================================

    def handle_l2(self, msg, eth):

        datapath = msg.datapath
        parser = datapath.ofproto_parser
        ofproto = datapath.ofproto

        dpid = datapath.id
        in_port = msg.match['in_port']

        self.mac_to_port.setdefault(dpid, {})

        # Learn source MAC
        self.mac_to_port[dpid][eth.src] = in_port

        # Find destination port
        out_port = self.mac_to_port[dpid].get(eth.dst)

        if out_port is None or out_port == in_port:
            out_port = ofproto.OFPP_FLOOD

        actions = [
            parser.OFPActionOutput(out_port)
        ]

        packet_out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=ofproto.OFP_NO_BUFFER,
            in_port=in_port,
            actions=actions,
            data=msg.data
        )

        datapath.send_msg(packet_out)

    # ==================================================
    # 12. SWITCH FEATURES
    # ==================================================

    @set_ev_cls(
        ofp_event.EventOFPSwitchFeatures,
        CONFIG_DISPATCHER
    )
    def switch_features_handler(self, ev):

        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Delete old flows when switch connects
        datapath.send_msg(
            parser.OFPFlowMod(
                datapath=datapath,
                command=ofproto.OFPFC_DELETE,
                out_port=ofproto.OFPP_ANY,
                out_group=ofproto.OFPG_ANY,
                match=parser.OFPMatch()
            )
        )

        # Table-miss: send unmatched packets to controller
        match = parser.OFPMatch()

        actions = [
            parser.OFPActionOutput(
                ofproto.OFPP_CONTROLLER,
                ofproto.OFPCML_NO_BUFFER
            )
        ]

        self.add_flow(
            datapath,
            0,
            match,
            actions,
            idle_timeout=0
        )

        self.logger.info(
            '[SWITCH CONNECTED] DPID=%s',
            datapath.id
        )

        self.logger.info(
            '[LOAD BALANCER READY] VIP=%s',
            self.VIP
        )

    # ==================================================
    # 13. PACKET IN HANDLER
    # ==================================================

    @set_ev_cls(
        ofp_event.EventOFPPacketIn,
        MAIN_DISPATCHER
    )
    def packet_in_handler(self, ev):

        msg = ev.msg
        datapath = msg.datapath
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)

        eth = pkt.get_protocol(ethernet.ethernet)

        if eth is None:
            return

        # Ignore LLDP
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        # --------------------------------------------------
        # Handle ARP
        # --------------------------------------------------

        arp_pkt = pkt.get_protocol(arp.arp)

        if arp_pkt:

            handled = self.handle_arp(
                datapath,
                in_port,
                arp_pkt
            )

            if handled:
                return

            # Other ARP traffic uses basic L2 forwarding
            self.handle_l2(msg, eth)
            return

        # --------------------------------------------------
        # Handle IPv4 TCP traffic to VIP
        # --------------------------------------------------

        ip_pkt = pkt.get_protocol(ipv4.ipv4)

        if ip_pkt and ip_pkt.dst == self.VIP:

            tcp_pkt = pkt.get_protocol(tcp.tcp)

            if tcp_pkt and tcp_pkt.dst_port == self.SERVICE_PORT:

                self.handle_vip_tcp(
                    msg,
                    in_port,
                    ip_pkt,
                    tcp_pkt
                )

                return

        # --------------------------------------------------
        # Other traffic uses basic L2 forwarding
        # --------------------------------------------------

        self.handle_l2(msg, eth)
