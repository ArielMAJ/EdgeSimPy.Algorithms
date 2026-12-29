"""
Faticanti: places the first service of every application, then the second, by trust and
distance.

This is the code of Paulo Severo, without any change:
https://github.com/paulosevero/thea/blob/758ecb3/simulation/strategies/faticanti2020.py
https://github.com/paulosevero/thea/blob/758ecb3/simulation/helper_methods.py

As there, a service is in its server at once, without the time to download it. Compare it with
others that are instant too. The one that downloads is faticanti.py.

Only algorithm() is new, at the end. The app calls it, and it calls the original.

Added in December 2026 by Ariel Menezes. Both are under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms/blob/main/LICENSE
"""

# Importing EdgeSimPy components
from edge_sim_py.components.edge_server import EdgeServer
from edge_sim_py.components.service import Service
from edge_sim_py.components.container_layer import ContainerLayer

# Importing Python libraries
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


def provision(user: object, application: object, service: object, edge_server: object):
    """Provisions an application's service on an edge server.

    Args:
        user (object): User that accesses the application.
        application (object): Application to whom the service belongs.
        service (object): Service to be provisioned.
        edge_server (object): Edge server that will host the edge server.
    """
    # Updating the host's resource usage
    edge_server.cpu_demand += service.cpu_demand
    edge_server.memory_demand += service.memory_demand

    # Creating relationship between the host and the registry
    service.server = edge_server
    edge_server.services.append(service)

    for layer_metadata in edge_server._get_uncached_layers(service=service):
        layer = ContainerLayer(
            digest=layer_metadata.digest,
            size=layer_metadata.size,
            instruction=layer_metadata.instruction,
        )

        # Updating host's resource usage based on the layer size
        edge_server.disk_demand += layer.size

        # Creating relationship between the host and the layer
        layer.server = edge_server
        edge_server.container_layers.append(layer)

    user.set_communication_path(app=application)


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


# Not from the original


def algorithm(parameters: dict = {}):
    """The app calls it in every step. The original has only one step, and an empty city."""
    if parameters["current_step"] > 1:
        return
    if any(service.server for service in Service.all()):
        raise Exception("It needs a city where no service has a server yet.")

    # What the file of the city says in the original
    for service in Service.all():
        service._available = True

    faticanti2020(parameters)

    # One that didn't fit in any server isn't running
    for service in Service.all():
        service._available = service.server is not None
