"""
Argos: gives each user the closest servers of the providers they trust the most.

This is the code of Paulo Severo, with only the edits that it needs to run here:
https://github.com/paulosevero/thea/blob/758ecb3/simulation/strategies/argos.py
https://github.com/paulosevero/thea/blob/758ecb3/simulation/helper_methods.py

- The main function is called algorithm(), and the helper methods are in this file
- A service is placed with service.provision(), which downloads it to the server first
- It runs in every step, so it skips the services that already have a server

Every changed line is in:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms.GPL/blob/main/changes/argos.diff

Changed in December 2026 by Ariel Menezes. Both are under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms.GPL/blob/main/LICENSE
"""

# Importing EdgeSimPy components
from edge_sim_py.components.edge_server import EdgeServer
from edge_sim_py.components.application import Application

# Importing Python libraries
from loguru import logger
import networkx as nx


def algorithm(parameters: dict = {}):
    """Privacy-aware service provisioning strategy for edge computing environments proposed in [1].

    [1] Souza, P.; Crestani, Â.; Rubin, F.; Ferreto, T. and Rossi, F. (2022). Latency-aware Privacy-preserving
    Service Migration in Federated Edges. In International Conference on Cloud Computing and Services Science (CLOSER),
    pages 288-295. DOI: 10.5220/0011084500003200.

    Args:
        parameters (dict, optional): Algorithm parameters. Defaults to {}.
    """
    apps = sorted(Application.all(), key=lambda app: app.users[0].delay_slas[str(app.id)])

    for app in apps:
        user = app.users[0]
        services = sorted(app.services, key=lambda s: (-s.privacy_requirement, -s.cpu_demand))

        edge_servers = sorted(get_host_candidates(user=user), key=lambda s: (-s["trust_degree"], s["delay"]))

        for service in services:
            if service.server or service.being_provisioned:
                continue

            # Greedily iterating over the list of edge servers to find a host for the service
            for edge_server_metadata in edge_servers:
                edge_server = edge_server_metadata["object"]

                if edge_server.has_capacity_to_host(service):
                    service.provision(target_server=edge_server)
                    logger.info(f"Service {service.id} goes to server {edge_server.id}")
                    break


def get_host_candidates(user: object) -> list:
    """Get list of host candidates for hosting services of a given user.

    Args:
        user (object): User object.

    Returns:
        list: List of host candidates.
    """
    user_switch = user.base_station.network_switch
    host_candidates = []
    for edge_server in EdgeServer.all():
        host_candidates.append(
            {
                "object": edge_server,
                "delay": calculate_path_delay(origin_network_switch=user_switch, target_network_switch=edge_server.network_switch),
                "trust_degree": user.providers_trust[str(edge_server.infrastructure_provider)],
            }
        )

    return host_candidates


# Helper methods


def find_shortest_path(origin_network_switch: object, target_network_switch: object) -> int:
    """Finds the shortest path (delay used as weight) between two network switches (origin and target).

    Args:
        origin_network_switch (object): Origin network switch.
        target_network_switch (object): Target network switch.

    Returns:
        path (list): Shortest path between the origin and target network switches.
    """
    topology = origin_network_switch.model.topology
    path = []

    if not hasattr(topology, "delay_shortest_paths"):
        topology.delay_shortest_paths = {}

    key = (origin_network_switch, target_network_switch)

    if key in topology.delay_shortest_paths.keys():
        path = topology.delay_shortest_paths[key]
    else:
        path = nx.shortest_path(G=topology, source=origin_network_switch, target=target_network_switch, weight="delay")
        topology.delay_shortest_paths[key] = path

    return path


def calculate_path_delay(origin_network_switch: object, target_network_switch: object) -> int:
    """Gets the distance (in terms of delay) between two network switches (origin and target).

    Args:
        origin_network_switch (object): Origin network switch.
        target_network_switch (object): Target network switch.

    Returns:
        delay (int): Delay between the origin and target network switches.
    """
    topology = origin_network_switch.model.topology

    path = find_shortest_path(origin_network_switch=origin_network_switch, target_network_switch=target_network_switch)
    delay = topology.calculate_path_delay(path=path)

    return delay
