"""
Argos: gives each user the closest servers of the providers they trust the most.

This is the code of Paulo Severo, without any change:
https://github.com/paulosevero/thea/blob/758ecb3/simulation/strategies/argos.py
https://github.com/paulosevero/thea/blob/758ecb3/simulation/helper_methods.py

As there, a service is in its server at once, without the time to download it. Compare it with
others that are instant too. The one that downloads is argos.py.

Only algorithm() is new, at the end. The app calls it, and it calls the original.

Added in December 2026 by Ariel Menezes. Both are under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms/blob/main/LICENSE
"""

# Importing EdgeSimPy components
from edge_sim_py.components.edge_server import EdgeServer
from edge_sim_py.components.application import Application
from edge_sim_py.components.container_layer import ContainerLayer
from edge_sim_py.components.service import Service

# Importing Python libraries
import networkx as nx


def argos(parameters: dict = {}):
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
            # Greedily iterating over the list of edge servers to find a host for the service
            for edge_server_metadata in edge_servers:
                edge_server = edge_server_metadata["object"]

                if edge_server.has_capacity_to_host(service):
                    provision(user=user, application=app, service=service, edge_server=edge_server)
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

    argos(parameters)

    # One that didn't fit in any server isn't running
    for service in Service.all():
        service._available = service.server is not None
