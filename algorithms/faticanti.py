"""
Faticanti: places the first service of every application, then the second, by trust and
distance.

This is the code of Paulo Severo, word for word, from:
https://github.com/paulosevero/thea/blob/758ecb3/simulation/strategies/faticanti2020.py
https://github.com/paulosevero/thea/blob/758ecb3/simulation/helper_methods.py

Only the end of this file is different, after "Adapted to EdgeSimPy.Web". There, provision()
downloads each service to its server, instead of putting it there at once.

Changed in December 2026 by Ariel Menezes. Both are under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms/blob/main/LICENSE
"""

# Importing EdgeSimPy components
from edge_sim_py.components.edge_server import EdgeServer
from edge_sim_py.components.service import Service
from edge_sim_py.components.user import User

# Importing Python libraries
from loguru import logger
import networkx as nx


def faticanti2020(parameters: dict = {}):
    """Adapted version of [1], that focuses on finding host servers for microservice-based applications on
    Edge Computing scenarios with multiple infrastructure providers.

    [1] Faticanti, Francescomaria, et al. "Deployment of Application Microservices in Multi-Domain Federated
    Fog Environments." International Conference on Omni-layer Intelligent Systems (COINS). IEEE, 2020.

    Args:
        parameters (dict, optional): Algorithm parameters. Defaults to {}.
    """
    # Sorting services based on their positions in their application's service chain
    services = sorted(Service.all(), key=lambda service: service.application.services.index(service))

    for service in services:
        app = service.application
        user = app.users[0]

        # Sorting edge servers by: trustworthiness, distance from user (in terms of delay), and free resources
        edge_servers = sorted(
            EdgeServer.all(),
            key=lambda s: (
                -(user.providers_trust[str(s.infrastructure_provider)]),
                calculate_path_delay(origin_network_switch=user.base_station.network_switch, target_network_switch=s.network_switch),
                s.cpu - s.cpu_demand,
            ),
        )

        # Greedily iterating over the list of EdgeNode candidates to find the best node to host the service
        for edge_server in edge_servers:
            if edge_server.has_capacity_to_host(service):
                provision(user=user, application=app, service=service, edge_server=edge_server)
                break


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


# Adapted to EdgeSimPy.Web


def provision(user: object, application: object, service: object, edge_server: object):
    """Provisions an application's service on an edge server.

    Args:
        user (object): User that accesses the application.
        application (object): Application to whom the service belongs.
        service (object): Service to be provisioned.
        edge_server (object): Edge server that will host the edge server.
    """
    # A scenario can begin with some services already in a server
    if service.server or service.being_provisioned:
        return

    # EdgeSimPy reserves the resources of the host, and downloads the layers in the next steps
    service.provision(target_server=edge_server)
    logger.info(f"Service {service.id} goes to server {edge_server.id}")

    # Until the end of this step, the service is seen in its host, as in the original
    service.server = edge_server

    # The delay that user.set_communication_path() finds there
    chain = [user.base_station] + [s.server.base_station for s in application.services if s.server]
    user.delays[str(application.id)] = user.base_station.wireless_delay + sum(
        calculate_path_delay(origin_network_switch=a.network_switch, target_network_switch=b.network_switch)
        for a, b in zip(chain, chain[1:])
    )


def algorithm(parameters: dict = {}):
    """What EdgeSimPy.Web calls in every step. The original decides everything in the first one."""
    if parameters["current_step"] > 1:
        return

    servers = {service: service.server for service in Service.all()}
    delays = {user: dict(user.delays) for user in User.all()}

    faticanti2020(parameters)

    # From here on, a service is only in its server after it is downloaded
    for service, server in servers.items():
        service.server = server
    for user, before in delays.items():
        user.delays = before
