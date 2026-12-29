# EdgeSimPy.Algorithms

Algorithms that place services on the servers of a city, for [EdgeSimPy](https://github.com/EdgeSimPy/EdgeSimPy). [EdgeSimPy.Web](https://interface.edgesimpy.artadevs.tech) loads them from here.

| Algorithm | Paper |
| --- | --- |
| [Thea](algorithms/thea.py) | [Thea - a QoS, Privacy, and Power-aware Algorithm for Placing Applications on Federated Edges](https://www.computer.org/csdl/proceedings-article/pdp/2023/376300a136/1NCHIMHvRoA) |
| [Argos](algorithms/argos.py) | [Latency-aware Privacy-preserving Service Migration in Federated Edges](https://doi.org/10.5220/0011084500003200) |
| [Faticanti](algorithms/faticanti.py) | [Deployment of Application Microservices in Multi-Domain Federated Fog Environments](https://doi.org/10.1109/COINS49042.2020.9191379) |

## The same code as the original

The code of each algorithm is the original one, word for word, with its names and comments. Only this changes, so that it runs in EdgeSimPy.Web:

| What | Original | Here |
| --- | --- | --- |
| Files | The strategy imports `helper_methods.py` | The functions that it uses are in the same file |
| `provision()` | The service is in the server at once | EdgeSimPy downloads it to the server, which takes some steps. In the choices of that step, it is already there, as in the original |
| `algorithm()` | The simulation has one step | Calls the original in the first step, and lets the others pass |

These two functions are at the end of each file, after "Adapted to EdgeSimPy.Web". A copy of the original is in [tests/original](tests/original), to compare:

```bash
git diff --no-index tests/original/strategies/thea.py algorithms/thea.py
```

## License

They are from [paulosevero/thea](https://github.com/paulosevero/thea), by Paulo Severo, which is under the GPL-3.0. So everything here is under the [GPL-3.0](LICENSE) too, and so is what you make from it and give to others.

## How it works

- Each algorithm is one file with a function `algorithm(parameters)`, which runs in every step of the simulation.
- `algorithms.json` describes them. The `id` is also the name of the file.
- When the code of one changes, its `version` goes up. The app then shows the new one, and keeps the earlier one in its history.
- The app reads a fixed commit of this repository: `ALGORITHMS_COMMIT` in [EdgeSimPy.Orch](https://github.com/ArielMAJ/EdgeSimPy.Orch).

## Tests

They check that the code is still word for word the original. Then they run both, and each one has to choose the same servers for every service: in the city of the original experiments, in one of EdgeSimPy.Web, and in variations of them.

```bash
pip install -r requirements.txt
pytest
```

Changes go to `dev`, and a `release/x.y.z` branch takes them to `main`, which publishes the version.
