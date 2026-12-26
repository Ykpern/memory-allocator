"""Simulate a sequence of named allocations and releases, track free-list fragmentation, largest contiguous block, and out-of-memory errors."""
from app import Allocator

def run(data):
    pool = Allocator(data['size'])
    handles = {}
    trace = []
    for e in data['operations']:
        error = None
        try:
            if e['type'] == 'allocate':
                if e['id'] in handles:
                    raise ValueError('Duplicate allocation')
                handles[e['id']] = pool.alloc(e['size'])
            elif e['type'] == 'release':
                pool.release(handles.pop(e['id']))
            else:
                raise ValueError('Unknown operation')
        except (MemoryError, KeyError, ValueError) as exc:
            error = type(exc).__name__
        free = sum((n for _, n in pool.free))
        largest = max((n for _, n in pool.free), default=0)
        trace.append({'operation': e['type'], 'id': e['id'], 'error': error, 'free': free, 'largest_block': largest, 'fragmentation': round(1 - largest / free, 4) if free else 0})
    return {'timeline': trace, 'free_blocks': pool.free, 'allocations': handles, 'errors': sum((r['error'] is not None for r in trace))}
