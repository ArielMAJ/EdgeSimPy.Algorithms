"""
The code is the one of Paulo Severo, word for word, and chooses the same servers.
tests/original is a copy of https://github.com/paulosevero/thea, at the commit 758ecb3.
"""

import ast
import importlib.util
import json
import random
import sys
from pathlib import Path

import edge_sim_py as esp
import pytest

ROOT = Path(__file__).parent.parent
ORIGINAL = ROOT / "tests" / "original"
CATALOG = json.loads((ROOT / "algorithms.json").read_text())
STRATEGIES = {"thea": "thea", "argos": "argos", "faticanti": "faticanti2020"}
"""The name of each one here, and there"""
CITIES = {
    # Of the experiments of Paulo Severo
    "original": ORIGINAL / "dataset1.json",
    # Of EdgeSimPy.Web, with applications of up to 4 services
    "web": ROOT / "tests" / "federated_city.json",
}
ADAPTED = {"provision", "algorithm"}


def functions_of(path: Path) -> dict[str, str]:
    code = path.read_text()
    return {
        node.name: ast.get_source_segment(code, node)
        for node in ast.parse(code).body
        if isinstance(node, ast.FunctionDef)
    }


@pytest.mark.parametrize("name", STRATEGIES)
def test_the_code_is_word_for_word_the_original(name):
    ours = functions_of(ROOT / "algorithms" / f"{name}.py")
    strategy = functions_of(ORIGINAL / "strategies" / f"{STRATEGIES[name]}.py")
    helpers = functions_of(ORIGINAL / "helper_methods.py")
    copied = {key: code for key, code in ours.items() if key not in ADAPTED}
    assert copied == {
        key: code for key, code in {**helpers, **strategy}.items() if key in copied
    }
    # Everything of the strategy is here
    assert set(strategy) <= set(copied)
    assert ADAPTED <= set(ours)


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def city_of(name: str, variation: int = 0) -> dict:
    city = json.loads(CITIES[name].read_text().replace('"Infinity"', "Infinity"))
    if not variation:
        return city
    chance = random.Random(variation)
    for user in city["User"]:
        user = user["attributes"]
        for app, delay in user["delay_slas"].items():
            user["delay_slas"][app] = chance.choice([delay, delay * 2, delay // 2 or 1])
        for provider in user["providers_trust"]:
            user["providers_trust"][provider] = chance.randint(0, 2)
    for service in city["Service"]:
        service = service["attributes"]
        service["privacy_requirement"] = chance.randint(0, 2)
        service["cpu_demand"] = chance.choice([1, 2, service["cpu_demand"]])
    return city


def simulate(algorithm, city: dict, steps: int) -> dict[int, list[int | None]]:
    """Where each service was after each step."""
    simulator = esp.Simulator(
        tick_duration=1,
        tick_unit="seconds",
        stopping_criterion=lambda model: model.schedule.steps >= steps,
        resource_management_algorithm=algorithm,
        resource_management_algorithm_parameters={},
        dump_interval=float("inf"),
    )
    simulator.initialize(input_file=city)
    places = {service.id: [] for service in esp.Service.all()}
    for _ in range(steps):
        simulator.step()
        for service in esp.Service.all():
            places[service.id].append(service.server and service.server.id)
    return places


def ours(name: str, city: dict, steps: int = 120) -> dict[int, list[int | None]]:
    module = load(name, ROOT / "algorithms" / f"{name}.py")
    return simulate(module.algorithm, city, steps)


@pytest.fixture
def original(monkeypatch):
    """Runs the original as its `__main__.py` does: one step, and its own User."""
    monkeypatch.setitem(sys.modules, "simulation", type(sys)("simulation"))
    sys.modules["simulation"].__path__ = [str(ORIGINAL)]

    def run(name: str, city: dict) -> dict[int, int | None]:
        for app in city["Application"]:
            app["attributes"]["provisioned"] = False
        for service in city["Service"]:
            service["attributes"]["_available"] = True
        custom = importlib.import_module("simulation.custom_component_methods")
        monkeypatch.setattr(
            esp.User, "set_communication_path", custom.user_set_communication_path
        )
        strategy = STRATEGIES[name]
        module = importlib.import_module(f"simulation.strategies.{strategy}")
        places = simulate(getattr(module, strategy), city, steps=1)
        monkeypatch.undo()
        return {service: servers[-1] for service, servers in places.items()}

    yield run
    for module in [key for key in sys.modules if key.startswith("simulation")]:
        del sys.modules[module]


@pytest.mark.parametrize("variation", range(4))
@pytest.mark.parametrize("where", CITIES)
@pytest.mark.parametrize("name", STRATEGIES)
def test_chooses_the_same_servers_and_stays_there(name, where, variation, original):
    expected = original(name, city_of(where, variation))
    places = ours(name, city_of(where, variation))
    assert {service: servers[-1] for service, servers in places.items()} == expected
    assert None not in expected.values()
    for servers in places.values():
        assert len(set(servers) - {None}) == 1
    # They are downloaded, and the larger ones take longer
    assert len({servers.count(None) for servers in places.values()}) > 1


def crowded() -> dict:
    city = city_of("web")
    for server in city["EdgeServer"]:
        server["attributes"]["cpu"] = 4
    return city


@pytest.mark.parametrize("name", ["argos", "faticanti"])
def test_without_enough_room_some_wait_as_in_the_original(name, original):
    expected = original(name, crowded())
    places = ours(name, crowded())
    assert {service: servers[-1] for service, servers in places.items()} == expected
    assert None in expected.values()


def test_without_enough_room_thea_stops_as_the_original(original):
    for run in (original, ours):
        with pytest.raises(Exception, match="Application_10 could not be provisioned"):
            run("thea", crowded())


@pytest.mark.parametrize("name", STRATEGIES)
def test_what_is_already_in_a_server_stays_there(name):
    city = city_of("web")
    service = city["Service"][0]
    server = city["EdgeServer"][0]
    here = {"class": "EdgeServer", "id": server["attributes"]["id"]}
    service["relationships"]["server"] = here
    service["attributes"]["_available"] = True
    server["relationships"]["services"].append(
        {"class": "Service", "id": service["attributes"]["id"]}
    )
    places = ours(name, city)
    assert set(places[service["attributes"]["id"]]) == {here["id"]}
    assert all(servers[-1] for servers in places.values())


def test_the_catalog_describes_every_file():
    files = {path.stem for path in (ROOT / "algorithms").glob("*.py")}
    assert {item["id"] for item in CATALOG} == files == set(STRATEGIES)
    for item in CATALOG:
        assert item["name"] and item["description"] and item["version"] >= 1
        assert item["license"] == "GPL-3.0"
        assert item["paper"]["title"] and item["paper"]["url"].startswith("https://")
        code = (ROOT / "algorithms" / f"{item['id']}.py").read_text()
        assert "GPL-3.0" in code and "Paulo Severo" in code
