
"""Depth-first collimation sieve with resumable writes.

Same arithmetic and same RNG draw order as stream_collimate.py; the recursion is
rewritten as an explicit binary-counter stack so the entire live state is
(next leaf index, stack of completed subtrees, RNG state) and can be journalled.
"""
import hashlib, json, math, os, random, struct, time


def schedule(n, budget, L):
    M = 1 << n; carry = 0.0; ts = []; length = 2
    for _ in range(L):
        p = length * length
        if p <= budget:
            t = 0; length = p
        else:
            total = math.log2(p / budget) + carry
            t = min(int(total), M.bit_length() - 1)
            carry = total - t; length = budget
        ts.append(t); M >>= t
    return ts, M


class Crash(Exception):
    """Stands in for the process dying mid-traversal."""


class Streamer:
    def __init__(self, n, budget, L, seed, journal=None, ckpt_every=0):
        self.n, self.budget, self.L, self.seed = n, budget, L, seed
        self.sched, self.Mend = schedule(n, budget, L)
        self.Mlev = [1 << n]
        for t in self.sched:
            self.Mlev.append(self.Mlev[-1] >> t)
        self.rng = random.Random(seed)
        self.journal = journal
        self.ckpt_every = ckpt_every
        self.nbytes = (n + 7) // 8
        self.leaf = 0
        self.stack = []          # [(level, vector)], the live state
        self.live = 0
        self.peak = 0
        self.ckpts = 0
        self.ckpt_bytes = 0
        self.max_ckpt_bytes = 0
        self.ckpt_time = 0.0

    def _acct(self, d):
        self.live += d
        if self.live > self.peak:
            self.peak = self.live

    # --- the sieve, arithmetic unchanged -------------------------------
    def _collide(self, v1, v2, t, M):
        rng = self.rng
        Mm = M - 1
        p = len(v1) * len(v2)
        if t == 0 and p <= self.budget:
            return [(a + b) & Mm for a in v1 for b in v2]
        mask = (1 << t) - 1
        i = rng.randrange(p)
        k = ((v1[i // len(v2)] + v2[i % len(v2)]) & Mm) & mask
        bk = {}
        for b in v2:
            bk.setdefault(b & mask, []).append(b)
        surv = []
        for a in v1:
            for b in bk.get((k - (a & mask)) & mask, ()):
                surv.append(((a + b) & Mm) >> t)
        if len(surv) > self.budget:
            surv = rng.sample(surv, self.budget)
        return surv

    # --- journal -------------------------------------------------------
    def save(self):
        """Stream the live state out. The added memory is one write buffer,
        not a second copy of the state."""
        t0 = time.time()
        tmp = self.journal + ".tmp"
        nb = self.nbytes
        with open(tmp, "wb", buffering=1 << 20) as f:
            head = json.dumps({
                "n": self.n, "budget": self.budget, "L": self.L,
                "seed": self.seed, "leaf": self.leaf, "live": self.live,
                "peak": self.peak, "nbytes": nb,
                "ckpt_every": self.ckpt_every,
                "ckpts": self.ckpts, "max_ckpt_bytes": self.max_ckpt_bytes,
                "levels": [lv for lv, _ in self.stack],
                "lens": [len(v) for _, v in self.stack],
                "rng": self.rng.getstate(),
            }).encode()
            f.write(struct.pack("<I", len(head)))
            f.write(head)
            for _, v in self.stack:
                for x in v:
                    f.write(x.to_bytes(nb, "big"))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.journal)       # a half-written file is never loadable
        self.ckpts += 1
        sz = os.path.getsize(self.journal)
        self.ckpt_bytes += sz
        if sz > self.max_ckpt_bytes:
            self.max_ckpt_bytes = sz
        self.ckpt_time += time.time() - t0

    @classmethod
    def load(cls, journal):
        with open(journal, "rb") as f:
            (hl,) = struct.unpack("<I", f.read(4))
            h = json.loads(f.read(hl))
            self = cls(h["n"], h["budget"], h["L"], h["seed"], journal=journal,
                       ckpt_every=h.get("ckpt_every", 0))
            nb = h["nbytes"]
            for lv, ln in zip(h["levels"], h["lens"]):
                v = [int.from_bytes(f.read(nb), "big") for _ in range(ln)]
                self.stack.append((lv, v))
        st = h["rng"]
        self.rng.setstate((st[0], tuple(st[1]), st[2]))
        self.leaf, self.live, self.peak = h["leaf"], h["live"], h["peak"]
        self.ckpts = h.get("ckpts", 0)
        self.max_ckpt_bytes = h.get("max_ckpt_bytes", 0)
        return self

    # --- run -------------------------------------------------------------
    def run(self, crash_after=None):
        """Carry on from wherever the state stands."""
        did = 0
        while self.leaf < (1 << self.L):
            v = [0, self.rng.randrange(self.Mlev[0])]
            self._acct(len(v))
            self.stack.append((0, v))
            self.leaf += 1
            while len(self.stack) >= 2 and self.stack[-1][0] == self.stack[-2][0]:
                lv, r = self.stack.pop()
                _, l = self.stack.pop()
                o = self._collide(l, r, self.sched[lv], self.Mlev[lv])
                self._acct(-len(l) - len(r))
                self._acct(len(o))
                self.stack.append((lv + 1, o))
            if self.ckpt_every and self.leaf % self.ckpt_every == 0:
                self.save()
            did += 1
            if crash_after is not None and did >= crash_after:
                raise Crash("leaf %d" % self.leaf)
        root = self.stack[-1][1]
        return {"solved": int(self.Mend == 1 and len(root) > 0),
                "sum_t": sum(self.sched), "peak": self.peak,
                "root_len": len(root), "root_hash": root_hash(root, self.nbytes),
                "ckpts": self.ckpts, "ckpt_bytes": self.ckpt_bytes,
                "max_ckpt_bytes": self.max_ckpt_bytes,
                "ckpt_time": round(self.ckpt_time, 3)}


def root_hash(root, nbytes):
    h = hashlib.sha256()
    for x in root:
        h.update(x.to_bytes(nbytes, "big"))
    return h.hexdigest()[:16]
