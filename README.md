# EdgeSimPy.Algorithms

Algorithms that place services on the servers of a city, for [EdgeSimPy](https://github.com/EdgeSimPy/EdgeSimPy). [EdgeSimPy.Web](https://interface.edgesimpy.artadevs.tech) loads them from here.

| Algorithm | Paper |
| --- | --- |
| [Thea](algorithms/thea.py) | [Thea - a QoS, Privacy, and Power-aware Algorithm for Placing Applications on Federated Edges](https://www.computer.org/csdl/proceedings-article/pdp/2023/376300a136/1NCHIMHvRoA) |
| [Argos](algorithms/argos.py) | [Latency-aware Privacy-preserving Service Migration in Federated Edges](https://doi.org/10.5220/0011084500003200) |
| [Faticanti](algorithms/faticanti.py) | [Deployment of Application Microservices in Multi-Domain Federated Fog Environments](https://doi.org/10.1109/COINS49042.2020.9191379) |

## License

They are adapted from [paulosevero/thea](https://github.com/paulosevero/thea), by Paulo Severo, which is under the GPL-3.0. So everything here is under the [GPL-3.0](LICENSE) too, and so is what you make from it and give to others. Each file says what is different from the original.

## How it works

- Each algorithm is one file with a function `algorithm(parameters)`, which runs in every step of the simulation.
- `algorithms.json` describes them. The `id` is also the name of the file.
- When the code of one changes, its `version` goes up. The app then shows the new one, and keeps the earlier one in its history.
- The app reads a fixed commit of this repository: `ALGORITHMS_COMMIT` in [EdgeSimPy.Orch](https://github.com/ArielMAJ/EdgeSimPy.Orch).

## Tests

They check that each one chooses the same servers as the original code, in the same city.

```bash
pip install -r requirements.txt
pytest
```

Changes go to `dev`, and a `release/x.y.z` branch takes them to `main`, which publishes the version.
