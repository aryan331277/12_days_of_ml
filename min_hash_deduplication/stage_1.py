import re
import random
import zlib
from collections import defaultdict

NUM_PERM = 128
BANDS = 16
ROWS = NUM_PERM // BANDS
SHINGLE_K = 3
PRIME = (1 << 61) - 1
MAX_HASH = (1 << 32) - 1

random.seed(42)
HASH_PARAMS = [(random.randint(1, PRIME - 1), random.randint(0, PRIME - 1)) for _ in range(NUM_PERM)]


def normalize(text):
    text = re.sub(r"[^\w\s]", "", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def shingles(text, k=SHINGLE_K):
    words = text.split()
    if len(words) < k:
        return {text}
    return {" ".join(words[i:i + k]) for i in range(len(words) - k + 1)}


def minhash(shingle_set):
    base = [zlib.crc32(s.encode()) for s in shingle_set]
    return [min(((a * x + b) % PRIME) & MAX_HASH for x in base) for a, b in HASH_PARAMS]


def lsh_candidates(signatures):
    candidates = set()
    for band in range(BANDS):
        buckets = defaultdict(list)
        for doc_id, sig in signatures.items():
            key = hash(tuple(sig[band * ROWS:(band + 1) * ROWS]))
            buckets[key].append(doc_id)
        for ids in buckets.values():
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    candidates.add((ids[i], ids[j]))
    return candidates


class UnionFind:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def jaccard(a, b):
    return len(a & b) / len(a | b)


def dedup(docs, min_words=5):
    clean = {i: normalize(d) for i, d in enumerate(docs)}
    clean = {i: t for i, t in clean.items() if len(t.split()) >= min_words}

    sets = {i: shingles(t) for i, t in clean.items()}
    sigs = {i: minhash(s) for i, s in sets.items()}

    pairs = lsh_candidates(sigs)

    uf = UnionFind(len(docs))
    for a, b in pairs:
        uf.union(a, b)

    clusters = defaultdict(list)
    for i in clean:
        clusters[uf.find(i)].append(i)

    kept, log = [], []
    for members in clusters.values():
        keep = max(members, key=lambda i: len(docs[i]))
        kept.append(keep)
        for m in members:
            if m != keep:
                log.append((m, keep, jaccard(sets[m], sets[keep])))
    return sorted(kept), log


if __name__ == "__main__":
    docs = []

    kept, log = dedup(docs)

    print(f"input docs : {len(docs)}")
    print(f"kept docs  : {len(kept)}  -> indices {kept}")
    print("removed (doc -> kept_by, jaccard):")
    for removed, keeper, sim in sorted(log):
        print(f"  {removed} -> {keeper}  jaccard={sim:.2f}")
