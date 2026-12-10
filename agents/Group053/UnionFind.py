class UnionFind:
    def __init__(self, n: int, parent: list[int] | None = None, rank: list[int] | None = None):
        if parent is not None and rank is not None:
            self.parent = parent[:]
            self.rank = rank[:]
        else:
            self.parent = list(range(n))
            self.rank = [0] * n

    def clone(self) -> "UnionFind":
        return UnionFind(len(self.parent), self.parent, self.rank)

    def find(self, x: int) -> int:
        parent = self.parent
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(self, x: int, y: int) -> bool:
        rx, ry = self.find(x), self.find(y)
        if rx == ry:
            return False
        rank = self.rank
        parent = self.parent
        if rank[rx] < rank[ry]:
            rx, ry = ry, rx
        parent[ry] = rx
        if rank[rx] == rank[ry]:
            rank[rx] += 1
        return True