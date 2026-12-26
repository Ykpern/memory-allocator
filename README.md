# Memory Allocator Simulator

[![Tests](https://github.com/Ykpern/memory-allocator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/memory-allocator/actions/workflows/tests.yml)

Fragmentation occurs when free space is split into blocks that cannot satisfy a larger allocation. This model makes block layout, failed allocation and coalescing visible.

## How it works

The allocator records allocation IDs and free blocks. The independent first-fit heap scans for sufficient contiguous space, splits blocks when needed and sorts and joins adjacent free regions after releasing memory; fragmentation is one minus largest free block divided by total free space.

### First-fit splitting and coalescing

The independent heap keeps free and allocated blocks. Allocation splits an adequate contiguous block; release merges adjacent free spans.

```mermaid
flowchart TD
    A["Initialize free heap span"] --> B{"Next operation type"}
    B -->|Allocate| C["Find first free block large enough"]
    C --> D{"Sufficient contiguous block?"}
    D -->|No| E["Record allocation failure"]
    D -->|Yes| F["Assign ID and split remaining free space"]
    B -->|Release| G{"Allocation ID currently exists?"}
    G -->|No| H["Record release failure"]
    G -->|Yes| I["Return span and sort free blocks"]
    I --> J{"Adjacent free spans?"}
    J -->|Yes| K["Coalesce spans"]
    K --> J
    J -->|No| L["Retain resulting free blocks"]
    F --> M["Calculate largest block and fragmentation"]
    E --> M
    H --> M
    L --> M
    M --> N{"Operations remain?"}
    N -->|Yes| B
    N -->|No| O["Free blocks and outstanding allocations"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/memory-allocator.git
cd memory-allocator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`size` gives heap units and `operations` contains allocate/release actions, unique allocation IDs and positive allocation sizes.

| Field | Shape in the fixture |
| --- | --- |
| `size` | integer |
| `operations` | array (5 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "size": 10,
  "operations": [
    {
      "type": "allocate",
      "id": "a",
      "size": 3
    },
    {
      "type": "allocate",
      "id": "b",
      "size": 3
    },
    {
      "type": "release",
      "id": "a"
    },
    {
      "type": "allocate",
      "id": "c",
      "size": 6
    },
    {
      "type": "release",
      "id": "b"
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `errors` | Core failed allocations | `1` |
| `engineering_analysis.free_blocks` | Final coalesced free regions | `[[0, 10]]` |
| `engineering_analysis.operations` | Per-operation allocation and fragmentation results | 5 items; first: `{"id": "a", "success": true, "free": 7, "fragmentation": 0.0}` |

The `engineering_analysis` section comes from `coalescing_allocator.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Allocate adjacent blocks, free one and request a larger contiguous block; then free its neighbour and inspect coalescing.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`heap_allocator.py`](heap_allocator.py) | Replay allocate and release. |
| [`allocation_replay.py`](allocation_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`coalescing_allocator.py`](coalescing_allocator.py) | Split and coalesce free blocks. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `coalescing_allocator.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_coalescing_allocator.py`](test_coalescing_allocator.py) pins the following sample expectations (excerpt):

```python
self.assertFalse(report['operations'][3]['success'])
self.assertEqual(report['free_blocks'], [(0, 10)])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_heap_allocator.py
python test_allocation_replay.py
python test_server.py
python test_coalescing_allocator.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The allocator is a virtual unit-based model, not a native allocator. No alignment, pointer safety, threads or realloc are implemented.
