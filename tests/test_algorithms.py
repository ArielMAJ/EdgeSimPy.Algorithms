"""
They choose the same servers as the original code does. The answers come from running it
in the same city.
"""

import importlib.util
import json
import random
from pathlib import Path

import edge_sim_py as esp
import pytest

ROOT = Path(__file__).parent.parent
CATALOG = json.loads((ROOT / "algorithms.json").read_text())
CITY = ROOT / "tests" / "federated_city.json"
"""Applications of up to 4 services, and people who trust some providers more"""

# fmt: off
CHOSEN = {
    "thea": [
        3, 8, 3, 7, 6, 4, 1, 2, 6, 1, 4, 5, 8, 4, 3, 3, 3, 8, 3, 2,
        9, 3, 6, 9, 7, 1, 1, 1, 2, 1, 4, 5, 2, 9, 9, 6, 8, 9, 9, 7,
    ],
    "argos": [
        3, 8, 6, 2, 5, 2, 1, 4, 3, 1, 9, 8, 8, 5, 3, 3, 3, 8, 6, 6,
        6, 7, 5, 2, 2, 1, 1, 1, 4, 4, 4, 3, 3, 1, 9, 9, 7, 7, 7, 5,
    ],
    "faticanti": [
        8, 8, 6, 2, 5, 2, 1, 4, 5, 4, 1, 8, 7, 5, 3, 3, 3, 8, 6, 6,
        3, 5, 7, 2, 2, 1, 1, 1, 4, 7, 3, 5, 4, 3, 9, 1, 7, 9, 9, 6,
    ],
}
# fmt: on


def simulate(name: str, city: dict, steps: int = 120) -> dict[int, list[int | None]]:
    """Where each service was after each step."""
    spec = importlib.util.spec_from_file_location(
        name, ROOT / "algorithms" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    random.seed(1)
    simulator = esp.Simulator(
        tick_duration=1,
        tick_unit="seconds",
        stopping_criterion=lambda model: model.schedule.steps >= steps,
        resource_management_algorithm=module.algorithm,
        dump_interval=float("inf"),
    )
    simulator.initialize(input_file=city)
    places = {service.id: [] for service in esp.Service.all()}
    for _ in range(steps):
        simulator.step()
        for service in esp.Service.all():
            places[service.id].append(service.server and service.server.id)
    return places


@pytest.fixture
def city():
    return json.loads(CITY.read_text().replace('"Infinity"', "Infinity"))


@pytest.mark.parametrize("name", CHOSEN)
def test_chooses_the_same_servers_and_stays_there(name, city):
    places = simulate(name, city)
    assert [places[number][-1] for number in range(1, 41)] == CHOSEN[name]
    for servers in places.values():
        assert len(set(servers) - {None}) == 1


@pytest.mark.parametrize("name", CHOSEN)
def test_a_city_without_enough_room_is_not_an_error(name, city):
    for server in city["EdgeServer"]:
        server["attributes"]["cpu"] = 4
    places = simulate(name, city)
    assert any(servers[-1] is None for servers in places.values())


def test_the_catalog_describes_every_file():
    files = {path.stem for path in (ROOT / "algorithms").glob("*.py")}
    assert {item["id"] for item in CATALOG} == files == set(CHOSEN)
    for item in CATALOG:
        assert item["name"] and item["description"] and item["version"] >= 1
        assert item["license"] == "GPL-3.0"
        assert item["paper"]["title"] and item["paper"]["url"].startswith("https://")
        code = (ROOT / "algorithms" / f"{item['id']}.py").read_text()
        assert "GPL-3.0" in code and "Paulo Severo" in code
