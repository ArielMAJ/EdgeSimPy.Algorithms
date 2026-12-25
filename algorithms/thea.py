"""
Weighs delay, privacy and power, and places the most demanding applications first.

Adapted from https://github.com/paulosevero/thea, by Paulo Severo, under the GPL-3.0.
There, a service is in its server at once. Here it is downloaded first, so the choices
of this step are remembered, for the services that come after them.

Changed in December 2026 by Ariel Menezes, and still under the GPL-3.0:
https://github.com/ArielMAJ/EdgeSimPy.Algorithms/blob/main/LICENSE
"""

from itertools import pairwise

import edge_sim_py as esp
import networkx as nx
from loguru import logger


def algorithm(parameters: dict):
    """
    Args:
        parameters (dict): Has the current step, as "current_step".
    """
    applications = [app for app in esp.Application.all() if services_to_place(app)]
    if not applications:
        return
    logger.info(f"[STEP {parameters['current_step']}] {len(applications)} to place")

    scores = [
        {"object": app, "delay": delay_score(app), "privacy": privacy_score(app)}
        for app in applications
    ]
    for score in sort_by_norm(scores, "delay", "privacy", reverse=True):
        for service in services_to_place(score["object"]):
            place(service)


def services_to_place(app: esp.Application) -> list[esp.Service]:
    """In the order of its chain. Once in a server, they stay there."""
    return [s for s in app.services if host_of(s) is None and not s.being_provisioned]


def remembered(name: str) -> dict:
    """Something to remember until this simulation ends."""
    topology = esp.Topology.first()
    if not hasattr(topology, name):
        setattr(topology, name, {})
    return getattr(topology, name)


def host_of(service: esp.Service) -> esp.EdgeServer | None:
    return service.server or remembered("chosen_servers").get(service.id)


def place(service: esp.Service):
    for candidate in sort_by_norm(
        candidates_for(service), "affected", "power", "delay", first="violations"
    ):
        server = candidate["object"]
        if server.has_capacity_to_host(service):
            remembered("chosen_servers")[service.id] = server
            service.provision(server)
            logger.info(f"Service {service.id} goes to server {server.id}")
            return
    logger.info(f"No server has room for service {service.id}")


# How urgent each application is


def delay_score(app: esp.Application) -> float:
    """Higher when it accepts little delay, and few servers are close enough."""
    user = app.users[0]
    accepted = user.delay_slas[str(app.id)]
    close = sum(delay_between(user, s) <= accepted for s in esp.EdgeServer.all())
    return len(app.services) / (close * accepted) ** 0.5 if close else 0


def privacy_score(app: esp.Application) -> float:
    """Higher when its services are large and need a provider that is trusted."""
    return sum(
        (service.cpu_demand * service.memory_demand) ** 0.5
        * (1 + service.privacy_requirement)
        for service in app.services
    )


# How good each server is


def candidates_for(service: esp.Service) -> list[dict]:
    app = service.application
    user = app.users[0]
    is_last = service == app.services[-1]
    before = app.services[: app.services.index(service)]
    previous = host_of(before[-1]) if before else None
    delay_so_far = delay_until_now(app)
    waiting = [
        other
        for other in esp.Service.all()
        if other != service and host_of(other) is None
    ]

    candidates = []
    for server in esp.EdgeServer.all():
        added = delay_between(previous or user, server)
        too_far = delay_so_far + added > user.delay_slas[str(app.id)]
        too_private = trust(user, server) < service.privacy_requirement
        model = server.power_model_parameters
        turning_on = 0 if server.cpu_demand else model["static_power_percentage"]
        candidates.append(
            {
                "object": server,
                "violations": too_far + too_private,
                # Room that others could need, more so when they are close
                "affected": (
                    sum(
                        1 / max(1, delay_between(other.application.users[0], server))
                        for other in waiting
                        if trust(other.application.users[0], server)
                        >= other.privacy_requirement
                    )
                    if is_last
                    else 0
                ),
                "power": model["max_power_consumption"] / server.cpu + turning_on,
                "delay": added if is_last else 0,
            }
        )
    return candidates


def delay_until_now(app: esp.Application) -> float:
    """From the user to the last service that already has a server."""
    hosts = [host_of(service) for service in app.services]
    chain = [app.users[0], *(host for host in hosts if host)]
    if len(chain) == 1:
        return 0
    delay = app.users[0].base_station.wireless_delay
    return delay + sum(delay_between(a, b) for a, b in pairwise(chain))


def trust(user: esp.User, server: esp.EdgeServer) -> int:
    return user.providers_trust[str(server.infrastructure_provider)]


def delay_between(origin, target) -> float:
    """Of the network, by its fastest path. Each one can be a user or a server."""
    known = remembered("known_delays")
    pair = (origin.base_station.network_switch, target.base_station.network_switch)
    if pair not in known:
        known[pair] = nx.shortest_path_length(
            esp.Topology.first(), *pair, weight="delay"
        )
    return known[pair]


def sort_by_norm(items: list[dict], *names: str, first="", reverse=False) -> list[dict]:
    """By the sum of these values, each one brought to between 0 and 1."""

    def norm(item: dict, name: str) -> float:
        values = [other[name] for other in items]
        low, high = min(values), max(values)
        return 1 if low == high else (item[name] - low) / (high - low)

    return sorted(
        items,
        key=lambda item: (
            item.get(first, 0),
            sum(norm(item, name) for name in names),
        ),
        reverse=reverse,
    )
