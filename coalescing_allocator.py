"""First-fit heap allocation with free-block coalescing and fragmentation."""

class Heap:
    def __init__(self,size):
        self.free=[(0,size)]; self.used={}
    def allocate(self,name,size):
        if name in self.used or size<=0: raise ValueError("Invalid allocation")
        for i,(offset,length) in enumerate(self.free):
            if length<size: continue
            self.used[name]=(offset,size)
            self.free[i:i+1]=[(offset+size,length-size)] if length>size else []
            return True
        return False
    def release(self,name):
        if name not in self.used: return False
        self.free.append(self.used.pop(name)); self.free.sort()
        merged=[]
        for offset,length in self.free:
            if merged and merged[-1][0]+merged[-1][1]==offset:
                start,previous=merged.pop(); merged.append((start,previous+length))
            else: merged.append((offset,length))
        self.free=merged; return True

def analyze(data):
    heap=Heap(data["size"]); statuses=[]
    for op in data["operations"]:
        ok=heap.allocate(op["id"],op["size"]) if op["type"]=="allocate" else heap.release(op["id"])
        total=sum(n for _,n in heap.free); largest=max((n for _,n in heap.free),default=0)
        statuses.append({"id":op["id"],"success":ok,"free":total,"fragmentation":round(1-largest/total,4) if total else 0})
    return {"operations":statuses,"free_blocks":heap.free,"outstanding":heap.used}
