# -*- coding: utf-8 -*-
r"""Audit a Fallout TC install for the two gap classes.

  1. text that resolves only under text\russian\  -> in-game "Error"
  2. loose English .msg shorter than the Russian it shadows -> "Error" on the gap
  3. English .msg still holding cp1251 Cyrillic -> untranslated (not broken)
  plus sfall\translations.ini, which is not a .msg and no pipeline looks at it.

Load order, lowest first:  master < critter < sfall.dat < mods\ < loose data\
Mods may be FOLDERS as well as .dat archives; MODS_ORDER.INI lists them
top-to-bottom with later lines winning.
Run:  python tools\audit_gaps.py "C:\Fallout Sonora (Extended Release)" ...
"""
import os, sys, zlib, glob, re

_PAT = re.compile(rb"\{(\d+)\}\{")

def _spans(data):
    sp, i, n = {}, 0, len(data)
    while i < n:
        m = _PAT.search(data, i)
        if not m:
            break
        j, depth = m.end(), 1
        while j < n and depth:
            c = data[j:j+1]
            depth += (c == b"{") - (c == b"}")
            j += 1
        if data[j:j+1] != b"{":
            i = j
            continue
        k, depth = j + 1, 1
        while k < n and depth:
            c = data[k:k+1]
            depth += (c == b"{") - (c == b"}")
            k += 1
        sp[m.group(1).decode()] = (j + 1, k - 1)
        i = k
    return sp

class S:
    @staticmethod
    def read_msg(data):
        return {i: data[a:b] for i, (a, b) in _spans(data).items()}

    @staticmethod
    def cyr(b):
        return any(x >= 0xC0 for x in b)

    @staticmethod
    def read_tree(path):
        import struct
        f = open(path, "rb"); f.seek(0, 2); size = f.tell()
        f.seek(size - 8)
        tree_size, _ = struct.unpack("<II", f.read(8))
        f.seek(size - 8 - tree_size)
        tree = f.read(tree_size)
        n = struct.unpack("<I", tree[:4])[0]
        p, out = 4, []
        for _ in range(n):
            ln = struct.unpack("<I", tree[p:p+4])[0]; p += 4
            name = tree[p:p+ln].decode("cp1252", errors="replace"); p += ln
            typ = tree[p]; p += 1
            real, packed, off = struct.unpack("<III", tree[p:p+12]); p += 12
            out.append((name, typ, real, packed, off))
        return f, out
# msg parsing: reuse the repo's own reader if importable, else a local copy
try:
    from falloutloc import msg as _m
except Exception:
    _m = None

def _entries(path):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return []
    try:
        f, ents = S.read_tree(path)
    except Exception:
        return []
    out = [(n.replace("\\", "/"), t, r, p, o) for n, t, r, p, o in ents]
    f.close()
    return out

def _mod_sources(game):
    r"""Return mods\ entries in ascending priority. Folders count as mods."""
    d = os.path.join(game, "mods")
    if not os.path.isdir(d):
        return []
    listed, order = set(), []
    ini = os.path.join(d, "MODS_ORDER.INI")
    if os.path.isfile(ini):
        for line in open(ini, encoding="utf-8", errors="replace"):
            line = line.strip()
            if "=" not in line or line.startswith(";"):
                continue
            name, _, on = line.partition("=")
            listed.add(name.strip().lower())
            if on.strip() == "1":
                order.append(name.strip())
    extra = sorted((e for e in os.listdir(d) if e.lower() not in listed
                    and (e.lower().endswith(".dat") or os.path.isdir(os.path.join(d, e)))),
                   reverse=True)
    return [os.path.join(d, m) for m in extra + order]

def _add_folder(out, root, label):
    for dp, _, fns in os.walk(root):
        for fn in fns:
            if not fn.lower().endswith(".msg"):
                continue
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, root).replace("\\", "/").lower()
            out[rel] = (open(full, "rb").read(), label)

def resolve(game):
    out = {}
    chain = [os.path.join(game, n) for n in ("master.dat", "critter.dat", "sfall.dat")]
    chain += [p for p in glob.glob(os.path.join(game, "*.dat"))
              if os.path.basename(p).lower() not in
              ("master.dat", "critter.dat", "sfall.dat", "unins000.dat")]
    chain += _mod_sources(game)
    for src in chain:
        if os.path.isdir(src):
            _add_folder(out, src, os.path.basename(src) + "\\")
            continue
        ents = _entries(src)
        if not ents:
            continue
        f = open(src, "rb")
        for name, typ, real, packed, off in ents:
            if not name.lower().endswith(".msg"):
                continue
            f.seek(off)
            raw = f.read(packed if typ == 1 else real)
            try:
                out[name.lower()] = (zlib.decompress(raw) if typ == 1 else raw,
                                     os.path.basename(src))
            except Exception:
                pass
        f.close()
    data = os.path.join(game, "data")
    if os.path.isdir(data):
        _add_folder(out, data, "loose")
    return out

def audit(game):
    m = resolve(game)
    no_en, short, cyr = [], [], []
    for n, (b, src) in sorted(m.items()):
        if n.startswith("text/english/"):
            k = [i for i, v in S.read_msg(b).items() if v.strip() and S.cyr(v)]
            if k:
                cyr.append((n, len(k), src))
        if not n.startswith("text/russian/"):
            continue
        en = "text/english/" + n[len("text/russian/"):]
        if en not in m:
            no_en.append((n, src, len(S.read_msg(b))))
            continue
        gap = set(S.read_msg(b)) - set(S.read_msg(m[en][0]))
        if gap:
            short.append((en, len(gap), sorted(gap, key=int)[:8], m[en][1], src))
    ini = os.path.join(game, "sfall", "translations.ini")
    if not os.path.isfile(ini):
        ini = os.path.join(game, "sFall", "configs", "translations.ini")
    tr = None
    if os.path.isfile(ini):
        # only VALUES matter; russian comments are cosmetic and are not shown
        bad = 0
        for line in open(ini, "rb").read().splitlines():
            t = line.strip()
            if not t or t.startswith(b";") or b"=" not in t:
                continue
            if S.cyr(t.split(b"=", 1)[1]):
                bad += 1
        tr = (ini, bad)
    return m, no_en, short, cyr, tr


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    for game in argv:
        m, no_en, short, cyr, tr = audit(game)
        print("=" * 72)
        print(game)
        print("  resolved .msg files              :", len(m))
        print("  russian-only text (-> \"Error\")   :", len(no_en))
        for n, src, c in no_en:
            print("      %-46s from %-24s %d strings" % (n, src, c))
        print("  english file short of ids        :", len(short))
        for n, c, ids, es, rs in short:
            print("      %-46s %d ids %s (en=%s ru=%s)" % (n, c, ids, es, rs))
        print("  english files still russian      :", len(cyr))
        for n, c, src in cyr[:20]:
            print("      %-46s %4d strings   src=%s" % (n, c, src))
        if len(cyr) > 20:
            print("      ... and %d more" % (len(cyr) - 20))
        if tr:
            print("  sfall translations.ini           : %s  (%s)"
                  % ("%d RUSSIAN values" % tr[1] if tr[1] else "english", tr[0]))
        else:
            print("  sfall translations.ini           : not found")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
