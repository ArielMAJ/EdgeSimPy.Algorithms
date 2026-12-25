"""
Gives each user the closest servers of the providers they trust the most.

Adapted from https://github.com/paulosevero/thea, by Paulo Severo, under the GPL-3.0,
where it is one of the strategies that Thea is compared with. It places services, and
doesn't move them later as the one in the paper also does.

Changed in December 2026 by Ariel Menezes, and still under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms/blob/main/LICENSE
"""

import edge_sim_py as esp
import networkx as nx
from loguru import logger


def algorithm(parameters: dict):
    """
    Args:
        parameters (dict): Has the current step, as "current_step".
    """
    for app in sorted(esp.Application.all(), key=accepted_delay):
        waiting = [s for s in app.services if not s.server and not s.being_provisioned]
        if not waiting:
            continue
        user = app.users[0]
        servers = sorted(
            esp.EdgeServer.all(),
            key=lambda s: (-trust(user, s), delay_between(user, s)),
        )
        # The ones that need more privacy, and then the largest, choose first
        for service in sorted(
            waiting, key=lambda s: (-s.privacy_requirement, -s.cpu_demand)
        ):
            place(service, servers)


def accepted_delay(app: esp.Application) -> float:
    return app.users[0].delay_slas[str(app.id)]


def place(service: esp.Service, servers: list[esp.EdgeServer]):
    """In the first of them with room for it."""
    for server in servers:
        if server.has_capacity_to_host(service):
            service.provision(server)
            logger.info(f"Service {service.id} goes to server {server.id}")
            return
    logger.info(f"No server has room for service {service.id}")


def trust(user: esp.User, server: esp.EdgeServer) -> int:
    return user.providers_trust[str(server.infrastructure_provider)]


def delay_between(user: esp.User, server: esp.EdgeServer) -> float:
    """Of the network, by its fastest path."""
    topology = esp.Topology.first()
    if not hasattr(topology, "known_delays"):
        # Remembered until this simulation ends
        topology.known_delays = {}
    pair = (user.base_station.network_switch, server.network_switch)
    if pair not in topology.known_delays:
        topology.known_delays[pair] = nx.shortest_path_length(
            topology, *pair, weight="delay"
        )
    return topology.known_delays[pair]
