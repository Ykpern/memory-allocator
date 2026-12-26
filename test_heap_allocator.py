from heap_allocator import Allocator
a = Allocator(10)
x = a.alloc(4)
y = a.alloc(6)
assert (x, y) == (0, 4)
a.release(x)
a.release(y)
assert a.free == [(0, 10)]
print('Allocator tests passed')
