class Allocator:

    def __init__(self, size):
        if size <= 0:
            raise ValueError('Size')
        self.free = [(0, size)]
        self.used = {}

    def alloc(self, n):
        if n <= 0:
            raise ValueError('Size')
        for i, (start, size) in enumerate(self.free):
            if size >= n:
                self.free.pop(i)
                if size > n:
                    self.free.insert(i, (start + n, size - n))
                self.used[start] = n
                return start
        raise MemoryError('Out of memory')

    def release(self, start):
        self.free.append((start, self.used.pop(start)))
        merged = []
        for a, n in sorted(self.free):
            if merged and sum(merged[-1]) == a:
                old, length = merged.pop()
                merged.append((old, length + n))
            else:
                merged.append((a, n))
        self.free = merged
if __name__ == '__main__':
    a = Allocator(64)
    x = a.alloc(16)
    y = a.alloc(24)
    a.release(x)
    a.release(y)
    print(a.free)
