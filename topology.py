from mininet.net import Mininet
from mininet.node import RemoteController, OVSSwitch
from mininet.topo import Topo
from mininet.log import setLogLevel, info
from mininet.cli import CLI
import time


class StaticTopo(Topo):
    """
    Linear topology: h1 --- s1 --- s2 --- s3 --- h2
    - 3 OpenFlow switches (s1, s2, s3)
    - 2 hosts (h1: 10.0.0.1, h2: 10.0.0.2)
    """

    def build(self):
        # Add switches
        s1 = self.addSwitch('s1')
        s2 = self.addSwitch('s2')
        s3 = self.addSwitch('s3')

        # Add hosts with static IPs
        h1 = self.addHost('h1', ip='10.0.0.1/24')
        h2 = self.addHost('h2', ip='10.0.0.2/24')

        # Add links
        # h1 connects to s1 (s1 port 1)
        self.addLink(h1, s1)
        # s1 connects to s2 (s1 port 2, s2 port 1)
        self.addLink(s1, s2)
        # s2 connects to s3 (s2 port 2, s3 port 1)
        self.addLink(s2, s3)
        # s3 connects to h2 (s3 port 2)
        self.addLink(s3, h2)


if __name__ == '__main__':
    setLogLevel('info')

    topo = StaticTopo()

    # Connect to Ryu controller running on localhost port 6633
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip='127.0.0.1', port=6633),
        switch=OVSSwitch
    )

    net.start()

    info('*** Topology started: h1 --- s1 --- s2 --- s3 --- h2\n')
    info('*** Waiting 3 seconds for controller to install flow rules...\n')
    time.sleep(3)

    info('*** Run: h1 ping h2 -c 5   to test connectivity\n')
    info('*** Run: sh ovs-ofctl dump-flows s1   to view flow table\n')

    # Drop into Mininet CLI
    CLI(net)

    net.stop()
