#!/usr/bin/env python3

import os
import time
from functools import partial

from mininet.topo import Topo
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController, CPULimitedHost
from mininet.link import TCLink
from mininet.cli import CLI


# ==================================================
# EXPERIMENT CONFIGURATION
# EQUAL: Homogeneous resources
# K1: Legacy alias of EQUAL
# K2: Heterogeneous resources
# ==================================================

MODE = os.getenv("MODE", "K2").upper()

if MODE in ("EQUAL", "K1"):
    CPU_H3 = CPU_H4 = CPU_H5 = 0.4
    BW_H3 = BW_H4 = BW_H5 = 20

elif MODE == "K2":
    CPU_H3 = 0.3
    CPU_H4 = 0.2
    CPU_H5 = 0.1

    BW_H3 = 30
    BW_H4 = 20
    BW_H5 = 10

else:
    raise ValueError(
        f"Invalid MODE={MODE}. Choose EQUAL, K1 or K2."
    )


# ==================================================
# WEB SERVER CONFIGURATION
# ==================================================

SERVER_CONFIGS = {
    "h3": "config/nginx-h3.conf",
    "h4": "config/nginx-h4.conf",
    "h5": "config/nginx-h5.conf",
}


def start_web_servers(net):
    """
    Start Nginx inside the corresponding Mininet host
    network namespace and verify that port 80 is listening.
    """

    print("\nStarting Web Servers...")

    for host_name, config_file in SERVER_CONFIGS.items():

        host = net.get(host_name)
        config_path = os.path.abspath(config_file)

        pid_file = f"/tmp/nginx-{host_name}.pid"

        # Verify that configuration file exists
        if not os.path.isfile(config_path):
            raise FileNotFoundError(
                f"Nginx config not found: {config_path}"
            )

        # Stop only an old project Nginx process
        # whose command line matches this exact config.
        cleanup_cmd = (
            f"if [ -f {pid_file} ]; then "
            f"pid=$(cat {pid_file}); "
            f"if [ -r /proc/$pid/cmdline ] && "
            f"tr '\\0' ' ' < /proc/$pid/cmdline | "
            f"grep -Fq '{config_path}'; then "
            f"kill -QUIT $pid 2>/dev/null || true; "
            f"sleep 1; "
            f"fi; "
            f"fi"
        )

        host.cmd(cleanup_cmd)

        # Validate Nginx configuration
        test_result = host.cmd(
            f"nginx -t -c {config_path} 2>&1; "
            f"echo __RC:$?"
        )

        if "__RC:0" not in test_result:
            raise RuntimeError(
                f"Nginx configuration error on {host_name}:\n"
                f"{test_result}"
            )

        # Start Nginx inside this host namespace
        start_result = host.cmd(
            f"nginx -c {config_path} 2>&1; "
            f"echo __RC:$?"
        )

        if "__RC:0" not in start_result:
            raise RuntimeError(
                f"Cannot start Nginx on {host_name}:\n"
                f"{start_result}"
            )

        # Verify that the expected IP:80 is listening
        expected_ip = host.IP()

        listening = False

        for attempt in range(20):
            socket_info = host.cmd("ss -lnt")

            if f"{expected_ip}:80" in socket_info:
                listening = True
                break

            time.sleep(0.25)

        if not listening:
            raise RuntimeError(
                f"Nginx on {host_name} is not listening at "
                f"{expected_ip}:80.\n"
                f"Socket information:\n{socket_info}\n"
                f"Start output:\n{start_result}"
            )

        print(
            f"[OK] {host_name}: Nginx running at "
            f"{expected_ip}:80"
        )

    print("\nAll Web Servers are ready!")


# ==================================================
# MININET TOPOLOGY
# ==================================================

class LoadBalancerTopo(Topo):

    def build(self):

        # Client hosts
        self.addHost("h1", ip="10.0.0.1/24")
        self.addHost("h2", ip="10.0.0.2/24")

        # Web server hosts
        self.addHost(
            "h3",
            ip="10.0.0.3/24",
            cpu=CPU_H3
        )

        self.addHost(
            "h4",
            ip="10.0.0.4/24",
            cpu=CPU_H4
        )

        self.addHost(
            "h5",
            ip="10.0.0.5/24",
            cpu=CPU_H5
        )

        # OpenFlow switch
        s1 = self.addSwitch("s1")

        # Client links
        self.addLink("h1", s1, cls=TCLink, bw=100)
        self.addLink("h2", s1, cls=TCLink, bw=100)

        # Server links
        self.addLink("h3", s1, cls=TCLink, bw=BW_H3)
        self.addLink("h4", s1, cls=TCLink, bw=BW_H4)
        self.addLink("h5", s1, cls=TCLink, bw=BW_H5)

# ==================================================
# RUN EXPERIMENT
# ==================================================

def run():

    topo = LoadBalancerTopo()

    switch = partial(
        OVSSwitch,
        protocols="OpenFlow13",
        failMode="secure"
    )

    net = Mininet(
        topo=topo,
        host=CPULimitedHost,
        link=TCLink,
        switch=switch,
        controller=None,
        autoSetMacs=True,
        build=False
    )

    try:

        print("\n======================================")
        print(" SDN LOAD BALANCER")
        print("======================================")
        print(f"EXPERIMENT MODE: {MODE}")

        # Connect to external Ryu controller
        net.addController(
            "c0",
            controller=RemoteController,
            ip="127.0.0.1",
            port=6633
        )

        # Build and start topology
        net.build()
        net.start()

        print("\nTopology started successfully.")

        # Start Nginx in h3, h4 and h5
        start_web_servers(net)

        # Display topology information
        print("\n======================================")
        print(" TOPOLOGY INFORMATION")
        print("======================================")

        print("Controller: 127.0.0.1:6633")

        print("h1: Client 1 - 10.0.0.1")
        print("h2: Client 2 - 10.0.0.2")

        print(
            f"h3: Server 1 - 10.0.0.3 "
            f"- CPU {CPU_H3} - BW {BW_H3} Mbps"
        )

        print(
            f"h4: Server 2 - 10.0.0.4 "
            f"- CPU {CPU_H4} - BW {BW_H4} Mbps"
        )

        print(
            f"h5: Server 3 - 10.0.0.5 "
            f"- CPU {CPU_H5} - BW {BW_H5} Mbps"
        )

        print("\nTopology is ready!")
        print("Use 'pingall' to test connectivity.")
        print("Use 'exit' to stop the topology.")

        # Enter Mininet CLI
        CLI(net)

    finally:

        print("\nStopping Mininet...")

        net.stop()

        print("Mininet stopped.")


if __name__ == "__main__":
    run()
