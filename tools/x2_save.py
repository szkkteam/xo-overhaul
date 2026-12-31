"""Read a Xenonauts 2 save (read only). load(path) -> (header, world); world = plain dicts and lists.
World data is base64 + gzip + Odin's binary format (FullSerializer.fsData inside)."""
import base64, gzip, json, struct, sys

SIZES = {15: "b", 17: "B", 19: "h", 21: "H", 23: "i", 25: "I", 27: "q", 29: "Q", 31: "f", 33: "d"}


class Odin:
    def __init__(self, data): self.d, self.p, self.types = data, 0, {}
    def u(self, f):
        v = struct.unpack_from("<" + f, self.d, self.p)[0]; self.p += struct.calcsize("<" + f); return v
    def text(self):
        wide, n = self.u("B"), self.u("i") ; n *= 1 + wide
        s = self.d[self.p:self.p + n].decode("utf-16-le" if wide else "latin-1"); self.p += n; return s
    def type(self):
        k = self.u("B")
        if k == 47: i = self.u("i"); self.types[i] = self.text(); return self.types[i]
        if k == 48: return self.types[self.u("i")]
        if k == 46: return None
        raise ValueError(f"type entry {k} at {self.p}")
    # -> (name, value) or None at the end of a node or array
    def entry(self):
        k = self.u("B")
        if k in (5, 7, 49): return None
        if k == 6: self.u("q"); return None, self.items()
        if k == 8:
            n, size = self.u("i"), self.u("i"); v = self.d[self.p:self.p + n * size]; self.p += n * size; return None, v
        name = self.text() if k % 2 == 1 and k != 51 or k == 50 else None
        o = k if k % 2 else k - 1
        if k in (1, 2): t = self.type(); self.u("i"); return name, self.node(t)
        if k in (3, 4): return name, self.node(self.type())
        if o in SIZES: return name, self.u(SIZES[o])
        if o == 9 or o == 11: return name, ("ref", self.u("i"))
        if o == 35: self.p += 16; return name, "decimal"
        if o == 37: return name, chr(self.u("H"))
        if o == 39: return name, self.text()
        if o in (13, 41): self.p += 16; return name, "guid"
        if o == 43: return name, bool(self.u("B"))
        if o == 45: return name, None
        raise ValueError(f"entry {k} at {self.p}")
    def items(self):
        out = []
        while (e := self.entry()) is not None: out.append(e[1] if e[0] is None else e)
        return out
    def node(self, t):
        got = []
        while (e := self.entry()) is not None: got.append(e)
        t = t or ""
        if t.startswith("System.Collections.Generic.Dictionary"):
            if got and all(n is not None for n, _ in got): return dict(got)
            return {"dict": [v for _, v in got]}
        if len(got) == 1: return got[0][1]
        return dict(got) if all(n is not None for n, _ in got) else [v for _, v in got]


def load(path):
    head = json.load(open(path, encoding="utf-8-sig"))["asset"]
    return head, Odin(gzip.decompress(base64.b64decode(head["worldData"]))).entry()[1]


if __name__ == "__main__":
    head, world = load(sys.argv[1]); print(head["name"])
    def show(x, n=0):
        if n > 4: return
        if isinstance(x, dict):
            for a, b in list(x.items())[:12]: print("  " * n + str(a)[:70], type(b).__name__, len(b) if hasattr(b, "__len__") else b); show(b, n + 1)
        elif isinstance(x, list): [(print("  " * n + "-", str(b)[:200]), show(b, n + 1)) for b in x[:3]]
    show(world)
