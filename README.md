# EdgeSimPy.Algorithms.GPL

Algorithms adapted from code under the GPL-3.0, which place services on the servers of a city, for [EdgeSimPy](https://github.com/EdgeSimPy/EdgeSimPy). [EdgeSimPy.Web](https://interface.edgesimpy.artadevs.tech) loads them from here.

| Algorithm | Paper |
| --- | --- |
| [Thea](algorithms/thea.py) | [Thea - a QoS, Privacy, and Power-aware Algorithm for Placing Applications on Federated Edges](https://www.computer.org/csdl/proceedings-article/pdp/2023/376300a136/1NCHIMHvRoA) |
| [Argos](algorithms/argos.py) | [Latency-aware Privacy-preserving Service Migration in Federated Edges](https://doi.org/10.5220/0011084500003200) |
| [Faticanti](algorithms/faticanti.py) | [Deployment of Application Microservices in Multi-Domain Federated Fog Environments](https://doi.org/10.1109/COINS49042.2020.9191379) |

## What goes here

The origin of the code decides, and not who wrote the paper:

- **Here**: anything that started from code under the GPL, however much it changed.
- **[EdgeSimPy.Algorithms.Own](https://github.com/ArielMAJ/EdgeSimPy.Algorithms.Own)**: code written from scratch, even when it implements the paper of someone else. Ignis is there.

Never copy code from here, or from the original project, into that repository. That includes tests.

## Two versions of each one

| | Instant: `thea_instant.py`, `argos_instant.py`, `faticanti_instant.py` | `thea.py`, `argos.py`, `faticanti.py` |
| --- | --- | --- |
| Code | The original, without any change | The original, with a few edits |
| A service starts | At once, as in the original | After it is downloaded to its server, as with any other algorithm in EdgeSimPy.Web |
| Compare with | Other instant ones, such as Ignis (instant) | Algorithms that aren't instant |
| When an application doesn't fit | Thea stops with an error, as in the original | It waits |

Both choose the same servers. The instant ones only have one more function at the end, `algorithm()`, which the app calls. It runs the original in the first step, in a city where no service has a server yet, and marks the services as available and the applications as not placed, which the file of the city says in the original.

## What is different from the original

This is about the ones that aren't instant. The list of the others has only the imports and `algorithm()`: [Thea](changes/thea_instant.diff), [Argos](changes/argos_instant.diff), [Faticanti](changes/faticanti_instant.diff).

The code is the original one, with its names and comments. It only has the edits that it needs to run in EdgeSimPy.Web, and every changed line is listed: [Thea](changes/thea.diff), [Argos](changes/argos.diff), [Faticanti](changes/faticanti.diff).

| Edit | Why | In |
| --- | --- | --- |
| The main function is called `algorithm()`, and the helper methods are in the same file | The app runs one file, and looks for that name | All |
| `service.provision()` places a service, and each choice is written in the log | The original puts it in the server at once. EdgeSimPy downloads it first, which takes some steps | All |
| Services that already have a server are skipped | The app calls the algorithm in every step. The original runs once | All |
| `get_host()` and `get_delay()` | Thea looks at where the services before are, and at their delay. EdgeSimPy only knows it after the download | Thea |
| An application that doesn't fit waits | The original stops the simulation with an error | Thea |

## License

They are from [paulosevero/thea](https://github.com/paulosevero/thea), by Paulo Severo, which is under the GPL-3.0. So everything here is under the [GPL-3.0](LICENSE) too, and so is what you make from it and give to others.

## How it works

- Each algorithm is one file with a function `algorithm(parameters)`, which runs in every step of the simulation.
- `algorithms.json` describes them. The `id` is also the name of the file.
- `is_instant` says whether services start at once, without download time. Without it, they don't.
- The `version` goes up only when the behavior of a published algorithm changes. Comments, links and descriptions don't change it. The app then shows the new version, and keeps the earlier one in its history.
- The app reads a fixed commit of this repository: `GPL_ALGORITHMS_COMMIT` in [EdgeSimPy.Orch](https://github.com/ArielMAJ/EdgeSimPy.Orch).

## Tests

They check that `changes` lists every line that is different from the original, which has a copy in [tests/original](tests/original). Then they run both, and each one has to choose the same servers for every service: in the city of the original experiments, in one of EdgeSimPy.Web, and in variations of them.

```bash
pip install -r requirements.txt
pytest
```

Changes go to `dev`, and a `release/x.y.z` branch takes them to `main`, which publishes the version.
