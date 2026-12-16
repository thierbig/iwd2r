"""CodeView type records from the PDB TPI stream (stream 2).

Parses the subset of leaf records needed to rebuild data layouts:
classes/structs/unions, enums, members, base classes, pointers, arrays,
modifiers, bitfields, procedures and vtable information. Written from the
public CodeView documentation (LLVM "CodeView Type Records", cvinfo.h).
"""
import struct

# Leaf kinds
LF_VTSHAPE = 0x000A
LF_MODIFIER = 0x1001
LF_POINTER = 0x1002
LF_PROCEDURE = 0x1008
LF_MFUNCTION = 0x1009
LF_ARGLIST = 0x1201
LF_FIELDLIST = 0x1203
LF_BITFIELD = 0x1205
LF_METHODLIST = 0x1206
LF_BCLASS = 0x1400
LF_VBCLASS = 0x1401
LF_IVBCLASS = 0x1402
LF_INDEX = 0x1404
LF_VFUNCTAB = 0x1409
LF_ENUMERATE = 0x1502
LF_ARRAY = 0x1503
LF_CLASS = 0x1504
LF_STRUCTURE = 0x1505
LF_UNION = 0x1506
LF_ENUM = 0x1507
LF_MEMBER = 0x150D
LF_STMEMBER = 0x150E
LF_METHOD = 0x150F
LF_NESTTYPE = 0x1510
LF_ONEMETHOD = 0x1511
LF_INTERFACE = 0x1519
LF_CLASS2 = 0x1608
LF_STRUCTURE2 = 0x1609
LF_UNION2 = 0x160A
LF_INTERFACE2 = 0x160B

CLASS_KINDS = {LF_CLASS: "class", LF_STRUCTURE: "struct", LF_INTERFACE: "struct",
               LF_CLASS2: "class", LF_STRUCTURE2: "struct", LF_INTERFACE2: "struct"}

# Class property bits
PROP_PACKED = 0x0001
PROP_CTOR = 0x0002
PROP_OVLOPS = 0x0004
PROP_NESTED = 0x0008
PROP_CNESTED = 0x0010
PROP_OPASSIGN = 0x0020
PROP_OPCAST = 0x0040
PROP_FWDREF = 0x0080
PROP_SCOPED = 0x0100
PROP_UNIQUENAME = 0x0200
PROP_SEALED = 0x0400

# Method properties (bits 2..4 of the member attribute)
MPROP_VANILLA, MPROP_VIRTUAL, MPROP_STATIC, MPROP_FRIEND, MPROP_INTRO, \
    MPROP_PUREVIRT, MPROP_PUREINTRO = range(7)

ACCESS = {0: "none", 1: "private", 2: "protected", 3: "public"}


class Reader:
    __slots__ = ("b", "p")

    def __init__(self, b: bytes, p: int = 0):
        self.b = b
        self.p = p

    def u8(self):
        v = self.b[self.p]
        self.p += 1
        return v

    def u16(self):
        (v,) = struct.unpack_from("<H", self.b, self.p)
        self.p += 2
        return v

    def u32(self):
        (v,) = struct.unpack_from("<I", self.b, self.p)
        self.p += 4
        return v

    def i32(self):
        (v,) = struct.unpack_from("<i", self.b, self.p)
        self.p += 4
        return v

    def numeric(self):
        (v,) = struct.unpack_from("<H", self.b, self.p)
        self.p += 2
        if v < 0x8000:
            return v
        fmt = {0x8000: "<b", 0x8001: "<h", 0x8002: "<H", 0x8003: "<i",
               0x8004: "<I", 0x8009: "<q", 0x800A: "<Q"}.get(v)
        if fmt is None:
            raise ValueError("unsupported numeric leaf 0x%x" % v)
        (r,) = struct.unpack_from(fmt, self.b, self.p)
        self.p += struct.calcsize(fmt)
        return r

    def cstr(self):
        end = self.b.index(b"\x00", self.p)
        s = self.b[self.p:end].decode("utf-8", "replace")
        self.p = end + 1
        return s

    def align4_pad(self):
        # Skip LF_PAD bytes (0xF0..0xFF) inside a field list
        while self.p < len(self.b) and self.b[self.p] >= 0xF0:
            self.p += 1


class Rec:
    """A generic parsed type record. Attributes depend on .leaf."""

    def __init__(self, leaf, **kw):
        self.leaf = leaf
        self.__dict__.update(kw)

    def __repr__(self):
        return "Rec(0x%x, %r)" % (self.leaf, {k: v for k, v in self.__dict__.items()
                                             if k != "leaf"})


def _attr(a):
    return {"access": ACCESS[a & 3], "mprop": (a >> 2) & 7}


def parse_fieldlist(b: bytes):
    r = Reader(b)
    out = []
    while r.p < len(b):
        kind = r.u16()
        if kind == LF_MEMBER:
            a = r.u16(); t = r.u32(); off = r.numeric(); name = r.cstr()
            out.append(Rec(kind, type=t, offset=off, name=name, **_attr(a)))
        elif kind == LF_STMEMBER:
            a = r.u16(); t = r.u32(); name = r.cstr()
            out.append(Rec(kind, type=t, name=name, **_attr(a)))
        elif kind == LF_BCLASS:
            a = r.u16(); t = r.u32(); off = r.numeric()
            out.append(Rec(kind, type=t, offset=off, **_attr(a)))
        elif kind in (LF_VBCLASS, LF_IVBCLASS):
            a = r.u16(); t = r.u32(); vbptr = r.u32()
            vbpoff = r.numeric(); vbind = r.numeric()
            out.append(Rec(kind, type=t, vbptr_type=vbptr, vbpoff=vbpoff,
                           vbind=vbind, indirect=(kind == LF_IVBCLASS), **_attr(a)))
        elif kind == LF_ENUMERATE:
            a = r.u16(); val = r.numeric(); name = r.cstr()
            out.append(Rec(kind, value=val, name=name, **_attr(a)))
        elif kind == LF_METHOD:
            count = r.u16(); mlist = r.u32(); name = r.cstr()
            out.append(Rec(kind, count=count, mlist=mlist, name=name))
        elif kind == LF_ONEMETHOD:
            a = r.u16(); t = r.u32()
            mp = (a >> 2) & 7
            vbo = r.u32() if mp in (MPROP_INTRO, MPROP_PUREINTRO) else None
            name = r.cstr()
            out.append(Rec(kind, type=t, vbaseoff=vbo, name=name, **_attr(a)))
        elif kind == LF_NESTTYPE:
            r.u16(); t = r.u32(); name = r.cstr()
            out.append(Rec(kind, type=t, name=name))
        elif kind == LF_VFUNCTAB:
            r.u16(); t = r.u32()
            out.append(Rec(kind, type=t))
        elif kind == LF_INDEX:
            r.u16(); t = r.u32()
            out.append(Rec(kind, type=t))
        else:
            raise ValueError("unknown field list leaf 0x%x" % kind)
        r.align4_pad()
    return out


def parse_record(kind: int, b: bytes):
    r = Reader(b)
    if kind in (LF_CLASS, LF_STRUCTURE, LF_INTERFACE):
        count = r.u16(); prop = r.u16(); field = r.u32(); derived = r.u32()
        vshape = r.u32(); size = r.numeric(); name = r.cstr()
        uniq = r.cstr() if (prop & PROP_UNIQUENAME) and r.p < len(b) else None
        return Rec(kind, count=count, prop=prop, field=field, vshape=vshape,
                   size=size, name=name, unique=uniq)
    if kind in (LF_CLASS2, LF_STRUCTURE2, LF_INTERFACE2):
        # Newer MSVC: 32-bit properties, member count after vshape.
        prop = r.u32(); field = r.u32(); derived = r.u32(); vshape = r.u32()
        count = r.u16(); size = r.numeric(); name = r.cstr()
        uniq = r.cstr() if (prop & PROP_UNIQUENAME) and r.p < len(b) else None
        return Rec(kind, count=count, prop=prop, field=field, vshape=vshape,
                   size=size, name=name, unique=uniq)
    if kind == LF_UNION:
        count = r.u16(); prop = r.u16(); field = r.u32(); size = r.numeric()
        name = r.cstr()
        uniq = r.cstr() if (prop & PROP_UNIQUENAME) and r.p < len(b) else None
        return Rec(kind, count=count, prop=prop, field=field, size=size,
                   name=name, unique=uniq, vshape=0)
    if kind == LF_UNION2:
        prop = r.u32(); field = r.u32(); count = r.u16(); size = r.numeric()
        name = r.cstr()
        uniq = r.cstr() if (prop & PROP_UNIQUENAME) and r.p < len(b) else None
        return Rec(LF_UNION, count=count, prop=prop, field=field, size=size,
                   name=name, unique=uniq, vshape=0)
    if kind == LF_ENUM:
        count = r.u16(); prop = r.u16(); utype = r.u32(); field = r.u32()
        name = r.cstr()
        uniq = r.cstr() if (prop & PROP_UNIQUENAME) and r.p < len(b) else None
        return Rec(kind, count=count, prop=prop, utype=utype, field=field,
                   name=name, unique=uniq)
    if kind == LF_POINTER:
        utype = r.u32(); attr = r.u32()
        rec = Rec(kind, utype=utype, ptrtype=attr & 0x1F, mode=(attr >> 5) & 7,
                  const=bool(attr & 0x400), volatile=bool(attr & 0x200),
                  size=(attr >> 13) & 0x3F, containing=None)
        if rec.mode in (2, 3):
            rec.containing = r.u32()
            rec.pm_repr = r.u16()
        return rec
    if kind == LF_MODIFIER:
        t = r.u32(); a = r.u16()
        return Rec(kind, type=t, const=bool(a & 1), volatile=bool(a & 2))
    if kind == LF_ARRAY:
        elem = r.u32(); idx = r.u32(); size = r.numeric()
        return Rec(kind, elem=elem, index=idx, size=size)
    if kind == LF_BITFIELD:
        t = r.u32(); length = r.u8(); pos = r.u8()
        return Rec(kind, type=t, length=length, pos=pos)
    if kind == LF_PROCEDURE:
        rt = r.u32(); cc = r.u8(); fa = r.u8(); n = r.u16(); al = r.u32()
        return Rec(kind, rettype=rt, callconv=cc, nparams=n, arglist=al)
    if kind == LF_MFUNCTION:
        rt = r.u32(); cls = r.u32(); this = r.u32(); cc = r.u8(); fa = r.u8()
        n = r.u16(); al = r.u32(); adj = r.i32()
        return Rec(kind, rettype=rt, cls=cls, this=this, callconv=cc,
                   nparams=n, arglist=al, thisadjust=adj)
    if kind == LF_ARGLIST:
        n = r.u32()
        return Rec(kind, args=list(struct.unpack_from("<%dI" % n, b, 4)))
    if kind == LF_FIELDLIST:
        return Rec(kind, fields=parse_fieldlist(b))
    if kind == LF_METHODLIST:
        methods = []
        while r.p < len(b):
            a = r.u16(); r.u16(); t = r.u32()
            mp = (a >> 2) & 7
            vbo = r.u32() if mp in (MPROP_INTRO, MPROP_PUREINTRO) else None
            methods.append(Rec(LF_ONEMETHOD, type=t, vbaseoff=vbo, **_attr(a)))
        return Rec(kind, methods=methods)
    if kind == LF_VTSHAPE:
        n = r.u16()
        return Rec(kind, count=n)
    return Rec(kind)


class TypeStream:
    def __init__(self, stream: bytes):
        (self.version, hdr_size, self.ti_begin, self.ti_end,
         rec_bytes) = struct.unpack_from("<5I", stream, 0)
        self.records = {}
        p = hdr_size
        end = hdr_size + rec_bytes
        ti = self.ti_begin
        self.unparsed = {}
        while p < end:
            length, kind = struct.unpack_from("<HH", stream, p)
            body = stream[p + 4:p + 2 + length]
            try:
                self.records[ti] = parse_record(kind, body)
            except Exception as e:  # keep going, record the problem
                self.unparsed[ti] = (kind, str(e))
                self.records[ti] = Rec(kind, error=str(e))
            p += 2 + length
            ti += 1

    def __getitem__(self, ti):
        return self.records[ti]

    def get(self, ti):
        return self.records.get(ti)

    def fieldlist(self, ti):
        """Fields of a field list, following LF_INDEX continuations."""
        out = []
        seen = set()
        while ti and ti not in seen:
            seen.add(ti)
            rec = self.records.get(ti)
            if rec is None or rec.leaf != LF_FIELDLIST:
                break
            nxt = 0
            for f in rec.fields:
                if f.leaf == LF_INDEX:
                    nxt = f.type
                else:
                    out.append(f)
            ti = nxt
        return out
