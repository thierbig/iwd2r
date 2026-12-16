"""Turn raw CodeView records into a small type model.

Every type gets a stable Python object; forward references are resolved
to their definitions by unique name (falling back to the plain name).
"""
from . import tpi as T

# Simple (built-in) type kinds: index & 0xFF  ->  (name, windows_size, category)
PRIMS = {
    0x03: ("void", 0, "void"),
    0x08: ("HRESULT", 4, "int"),
    0x10: ("signed char", 1, "int"), 0x20: ("unsigned char", 1, "uint"),
    0x70: ("char", 1, "int"), 0x71: ("wchar_t", 2, "wchar"),
    0x7A: ("char16_t", 2, "uint"), 0x7B: ("char32_t", 4, "uint"),
    0x7C: ("char8_t", 1, "uint"),
    0x11: ("short", 2, "int"), 0x21: ("unsigned short", 2, "uint"),
    0x12: ("long", 4, "long"), 0x22: ("unsigned long", 4, "ulong"),
    0x13: ("long long", 8, "int"), 0x23: ("unsigned long long", 8, "uint"),
    0x14: ("__int128", 16, "int"), 0x24: ("unsigned __int128", 16, "uint"),
    0x68: ("int8_t", 1, "int"), 0x69: ("uint8_t", 1, "uint"),
    0x72: ("short", 2, "int"), 0x73: ("unsigned short", 2, "uint"),
    0x74: ("int", 4, "int"), 0x75: ("unsigned int", 4, "uint"),
    0x76: ("long long", 8, "int"), 0x77: ("unsigned long long", 8, "uint"),
    0x78: ("__int128", 16, "int"), 0x79: ("unsigned __int128", 16, "uint"),
    0x40: ("float", 4, "float"), 0x41: ("double", 8, "float"),
    0x42: ("long double", 10, "ldouble"),
    0x30: ("bool", 1, "bool"), 0x31: ("bool16", 2, "bool"),
    0x32: ("bool32", 4, "bool"), 0x33: ("bool64", 8, "bool"),
    0x00: ("void", 0, "void"), 0x07: ("void", 0, "void"),
}


class Type:
    kind = "?"


class Prim(Type):
    kind = "prim"

    def __init__(self, name, win_size, cat):
        self.name, self.win_size, self.cat = name, win_size, cat


class Pointer(Type):
    kind = "ptr"

    def __init__(self, target, ref=False):
        self.target, self.ref = target, ref
        self.win_size = 8


class MemberPointer(Type):
    kind = "memptr"

    def __init__(self, target, cls, is_func, win_size):
        self.target, self.cls, self.is_func, self.win_size = target, cls, is_func, win_size


class Array(Type):
    kind = "array"

    def __init__(self, elem, win_bytes):
        self.elem, self.win_bytes = elem, win_bytes
        self.count = None  # filled once element size is known


class Func(Type):
    kind = "func"

    def __init__(self, ret, args, cls=None):
        self.ret, self.args, self.cls = ret, args, cls


class Enum(Type):
    kind = "enum"

    def __init__(self, name):
        self.name = name
        self.underlying = None
        self.values = []


class Member:
    __slots__ = ("name", "type", "win_offset", "bit_len", "bit_pos", "access")

    def __init__(self, name, type_, win_offset, bit_len=None, bit_pos=None, access="public"):
        self.name, self.type, self.win_offset = name, type_, win_offset
        self.bit_len, self.bit_pos, self.access = bit_len, bit_pos, access


class Base:
    __slots__ = ("type", "win_offset", "virtual", "access")

    def __init__(self, type_, win_offset, virtual=False, access="public"):
        self.type, self.win_offset, self.virtual, self.access = type_, win_offset, virtual, access


class Method:
    __slots__ = ("name", "mprop", "vslot", "func")

    def __init__(self, name, mprop, vslot, func):
        self.name, self.mprop, self.vslot, self.func = name, mprop, vslot, func


class Udt(Type):
    kind = "udt"

    def __init__(self, name, tag, win_size, prop, ti):
        self.name, self.tag, self.win_size, self.prop, self.ti = name, tag, win_size, prop, ti
        self.members = []
        self.bases = []
        self.methods = []
        self.own_vfptr = False
        self.vshape_count = 0
        self.incomplete = False
        self.has_vbptr = False

    @property
    def is_union(self):
        return self.tag == "union"


class Model:
    def __init__(self, ts: T.TypeStream):
        self.ts = ts
        self.cache = {}
        self.udts = []      # complete udts, in TPI order
        self.enums = []
        self.warnings = []
        self._defs = {}     # unique/plain name -> defining type index
        for ti, r in ts.records.items():
            if r.leaf in T.CLASS_KINDS or r.leaf in (T.LF_UNION, T.LF_ENUM):
                if not (r.prop & T.PROP_FWDREF):
                    for key in (r.unique, r.name):
                        if key:
                            self._defs.setdefault((self._tagkey(r.leaf), key), ti)
        for ti, r in ts.records.items():
            if r.leaf in T.CLASS_KINDS or r.leaf == T.LF_UNION:
                if not (r.prop & T.PROP_FWDREF):
                    self.resolve(ti)
            elif r.leaf == T.LF_ENUM and not (r.prop & T.PROP_FWDREF):
                self.resolve(ti)

    @staticmethod
    def _tagkey(leaf):
        if leaf == T.LF_UNION:
            return "union"
        if leaf == T.LF_ENUM:
            return "enum"
        return "class"

    def _definition(self, r):
        for key in (r.unique, r.name):
            if key:
                ti = self._defs.get((self._tagkey(r.leaf), key))
                if ti is not None:
                    return ti
        return None

    def resolve(self, ti):
        if ti in self.cache:
            return self.cache[ti]
        if ti < 0x1000:
            kind = ti & 0xFF
            mode = (ti >> 8) & 0xF
            name, size, cat = PRIMS.get(kind, ("unknown_0x%x" % kind, 0, "void"))
            base = self.cache.setdefault(kind, Prim(name, size, cat))
            if mode == 0:
                return base
            t = Pointer(base)
            self.cache[ti] = t
            return t
        r = self.ts.get(ti)
        if r is None:
            t = Prim("unknown_ti_0x%x" % ti, 0, "void")
            self.cache[ti] = t
            return t
        leaf = r.leaf
        if leaf in T.CLASS_KINDS or leaf == T.LF_UNION:
            if r.prop & T.PROP_FWDREF:
                d = self._definition(r)
                if d is not None:
                    t = self.resolve(d)
                    self.cache[ti] = t
                    return t
                u = Udt(r.name, "union" if leaf == T.LF_UNION else T.CLASS_KINDS[leaf],
                        0, r.prop, ti)
                u.incomplete = True
                self.cache[ti] = u
                return u
            u = Udt(r.name, "union" if leaf == T.LF_UNION else T.CLASS_KINDS[leaf],
                    r.size, r.prop, ti)
            self.cache[ti] = u
            self._fill_udt(u, r)
            self.udts.append(u)
            return u
        if leaf == T.LF_ENUM:
            if r.prop & T.PROP_FWDREF:
                d = self._definition(r)
                if d is not None:
                    t = self.resolve(d)
                    self.cache[ti] = t
                    return t
            e = Enum(r.name)
            self.cache[ti] = e
            e.underlying = self.resolve(r.utype)
            for f in self.ts.fieldlist(r.field):
                if f.leaf == T.LF_ENUMERATE:
                    e.values.append((f.name, f.value))
            if not (r.prop & T.PROP_FWDREF):
                self.enums.append(e)
            return e
        if leaf == T.LF_MODIFIER:
            t = self.resolve(r.type)
            self.cache[ti] = t
            return t
        if leaf == T.LF_POINTER:
            if r.mode in (2, 3):
                p = MemberPointer(None, None, r.mode == 3, r.size or 8)
                self.cache[ti] = p
                p.target = self.resolve(r.utype)
                p.cls = self.resolve(r.containing)
                return p
            p = Pointer(None, ref=r.mode in (1, 4))
            self.cache[ti] = p
            p.target = self.resolve(r.utype)
            return p
        if leaf == T.LF_ARRAY:
            a = Array(None, r.size)
            self.cache[ti] = a
            a.elem = self.resolve(r.elem)
            return a
        if leaf in (T.LF_PROCEDURE, T.LF_MFUNCTION):
            f = Func(None, [])
            self.cache[ti] = f
            f.ret = self.resolve(r.rettype)
            al = self.ts.get(r.arglist)
            if al is not None and al.leaf == T.LF_ARGLIST:
                f.args = [self.resolve(a) for a in al.args]
            if leaf == T.LF_MFUNCTION:
                f.cls = r.cls
            return f
        t = Prim("unsupported_leaf_0x%x" % leaf, 0, "void")
        self.cache[ti] = t
        return t

    def _fill_udt(self, u, r):
        if r.vshape:
            vs = self.ts.get(r.vshape)
            if vs is not None and vs.leaf == T.LF_VTSHAPE:
                u.vshape_count = vs.count
        for f in self.ts.fieldlist(r.field):
            if f.leaf == T.LF_MEMBER:
                ft = self.ts.get(f.type) if f.type >= 0x1000 else None
                if ft is not None and ft.leaf == T.LF_BITFIELD:
                    u.members.append(Member(f.name, self.resolve(ft.type), f.offset,
                                            ft.length, ft.pos, f.access))
                else:
                    u.members.append(Member(f.name, self.resolve(f.type), f.offset,
                                            access=f.access))
            elif f.leaf == T.LF_BCLASS:
                u.bases.append(Base(self.resolve(f.type), f.offset, False, f.access))
            elif f.leaf in (T.LF_VBCLASS, T.LF_IVBCLASS):
                u.bases.append(Base(self.resolve(f.type), None, True, f.access))
                if f.leaf == T.LF_IVBCLASS:
                    u.bases[-1].access = "indirect"
                u.has_vbptr = True
            elif f.leaf == T.LF_VFUNCTAB:
                u.own_vfptr = True
            elif f.leaf == T.LF_ONEMETHOD:
                u.methods.append(Method(f.name, f.mprop, f.vbaseoff, f.type))
            elif f.leaf == T.LF_METHOD:
                ml = self.ts.get(f.mlist)
                if ml is not None and ml.leaf == T.LF_METHODLIST:
                    for m in ml.methods:
                        u.methods.append(Method(f.name, m.mprop, m.vbaseoff, m.type))
