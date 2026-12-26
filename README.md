# Memory Allocator Simulator

Fragmentation occurs when free space is split into blocks that cannot satisfy a larger allocation. This model makes block layout, failed allocation and coalescing visible.

[![Tests](https://github.com/Ykpern/memory-allocator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/memory-allocator/actions/workflows/tests.yml)

## Largest block versus total free capacity

The allocator records allocation IDs and free blocks. The independent first-fit heap scans for sufficient contiguous space, splits blocks when needed and sorts and joins adjacent free regions after releasing memory; fragmentation is one minus largest free block divided by total free space.

First-fit scans free intervals, splits a selected region and merges touching intervals on release. The fragmentation measure exposes a failed request that total free capacity alone cannot explain.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`heap_allocator.py`](heap_allocator.py) | Replay allocate and release | `Allocator` |
| [`allocation_replay.py`](allocation_replay.py) | Fragmentation and heap report (scenario orchestration) | `base_run`, `run` |
| [`coalescing_allocator.py`](coalescing_allocator.py) | Split and coalesce free blocks | `Heap`, `analyze` |

## Enough free bytes but no contiguous block

A ten-unit heap allocates two blocks of three then frees the first. A request for six cannot fit in the fragmented free regions even though seven units are free. Releasing the other block coalesces the whole heap.

`size` gives heap units and `operations` contains allocate/release actions, unique allocation IDs and positive allocation sizes.

Input from [`examples/scenario.json`](examples/scenario.json):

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

| Measurement | Result | Report field |
| --- | --- | --- |
| Core failed allocations | `1` | `errors` |
| Final coalesced free regions | `[[0, 10]]` | `engineering_analysis.free_blocks` |
| Per-operation allocation and fragmentation results | 5 items; first: `{"id": "a", "success": true, "free": 7, "fragmentation": 0.0}` | `engineering_analysis.operations` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/memory-allocator.git
cd memory-allocator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Allocate adjacent blocks, free one and request a larger contiguous block; then free its neighbour and inspect coalescing.

## Model assumptions and limits

The allocator is a virtual unit-based model, not a native allocator. No alignment, pointer safety, threads or realloc are implemented.

## Algorithm verification

[`test_coalescing_allocator.py`](test_coalescing_allocator.py) checks the sample invariants, including:

```python
self.assertFalse(report['operations'][3]['success'])
self.assertEqual(report['free_blocks'], [(0, 10)])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_heap_allocator.py
python test_allocation_replay.py
python test_server.py
python test_coalescing_allocator.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
