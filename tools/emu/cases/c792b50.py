"""0x792B50 CChitin::DoFixReadonlyPermissions(CString) -> void [static, cdecl].

Exe: 0x792BA0 when the path itself is found, clear the read-only bit of its
attributes (and al,0xfe); then path + "\\*.*": for every match that is not a dot
entry (0x792BED), recurse into a directory (0x792C13) and clear the read-only
bit of the entry (0x792C4E).  The attributes are read and written once per
entry whether or not the bit was set.

Runs on a directory tree held in Python; the recursion is real.  The exe calls
MFC's CFileFind out of line, so its methods are modelled; ours runs the compat
class for real down to FindFirstFileA / FindNextFileA.  What both record: the
patterns searched and every attribute read and written, by path.
"""
import struct

import lib_model

CASE = {
    'name': 'CChitin::DoFixReadonlyPermissions',
    'short': 'DoFixReadonlyPermissions',
    'exe': 0x792B50,
    'ours': ('map', '?DoFixReadonlyPermissions@CChitin@@SAXVCString@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        **lib_model.extra('cstring', 'mem_ours'),
        'ctor_orig': 0x7E6724, 'dtor_orig': 0x7E6761,
        'find_orig': 0x7E67E7, 'next_orig': 0x7E6A07,
        'dots_orig': 0x7E69CE, 'path_orig': 0x7E6AD6,
        'first_ours': ('map', '?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z'),
        'next_ours': ('map', '?FindNextFileA@@YAHPAXPAUWIN32_FIND_DATAA@@@Z'),
        'close_ours': ('map', '?FindClose@@YAHPAX@Z'),
        'get_orig': 0x8472F0,
        'get_ours': ('map', '?GetFileAttributesA@@YAIPBD@Z'),
        'set_orig': 0x8470FC,
        'set_ours': ('map', '?SetFileAttributesA@@YAHPBDI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, cell, fvt = blk_alloc(0x10), blk_alloc(4), blk_alloc(0x60)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 0x10, [('path', cell, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    uc, tree = m.uc, inp['tree']
    uc.mem_write(cell, struct.pack('<I', lib.new_chars(inp['path'])))

    def matches(pattern):
        text = pattern.decode('latin-1')
        head, _sep, tail = text.rpartition('\\')
        if tail == '*.*':
            if head not in tree:
                return []
            return [('.', 0x10), ('..', 0x10)] + list(tree[head])
        return [e for e in tree.get(head, ()) if e[0] == tail]

    def attr(path):
        head, _sep, tail = path.decode('latin-1').rpartition('\\')
        return dict(tree.get(head, ())).get(tail, 0xFFFFFFFF)

    def get(mach, a):
        path = lib.chars(a[0])
        return attr(path), [path]

    def set_(mach, a):
        return 1, [lib.chars(a[0]), a[1]]

    def stub(name, key, conv, nargs, action, addr=None):
        iat = side == 'orig' and key in ('get', 'set')
        std = conv == 'thiscall' or iat
        m.add_stub({'name': name, 'kind': 'iat' if iat else 'code',
                    'addr': addr or addrs[f'{key}_{side}'], 'conv': conv,
                    'nargs': nargs, 'pop': 4 * nargs if std else 0, 'action': action})

    stub('GetFileAttributesA', 'get', 'cdecl', 1, get)
    stub('SetFileAttributesA', 'set', 'cdecl', 2, set_)
    if side == 'orig':
        # finder object -> [directory, current, entries still to come]
        finds, isdir, trip = {}, STUB_PAGE + 0x400, STUB_PAGE + 0x440
        uc.mem_write(fvt, struct.pack('<I', trip) * 0x18)
        uc.mem_write(fvt + 0x38, struct.pack('<I', isdir))     # MatchesMask

        def ctor(mach, a):
            uc.mem_write(a[0], struct.pack('<I', fvt))
            return a[0], None

        def find(mach, a):
            pattern = lib.chars(a[1])
            rest = matches(pattern)
            root = pattern.rpartition(b'\\')
            finds[a[0]] = [root[0] + root[1], None, rest]
            return int(bool(rest)), [pattern]

        def advance(mach, a):
            f = finds[a[0]]
            f[1] = f[2].pop(0)
            return int(bool(f[2])), None

        def path(mach, a):
            f = finds[a[0]]
            lib.put(a[1], f[0] + f[1][0].encode('latin-1'))
            return a[1], None

        stub('ctor', 'ctor', 'thiscall', 0, ctor)
        stub('dtor', 'dtor', 'thiscall', 0, lambda mach, a: (0, None))
        stub('find', 'find', 'thiscall', 2, find)
        stub('next', 'next', 'thiscall', 0, advance)
        stub('dots', 'dots', 'thiscall', 0,
             lambda mach, a: (int(finds[a[0]][1][0] in ('.', '..')), None))
        stub('path', 'path', 'thiscall', 1, path)
        stub('mask', None, 'thiscall', 1,
             lambda mach, a: (int(bool(finds[a[0]][1][1] & a[1])), None), addr=isdir)
        m.add_stub({'name': 'another CFileFind slot', 'kind': 'code', 'addr': trip,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'noreturn': True})
    else:
        handles = {}

        def fill(buf, entry):
            lib._fill(buf, (entry[0].encode('latin-1'), entry[1]))

        def first(mach, a):
            pattern = lib.chars(a[0])
            rest = matches(pattern)
            if not rest:
                return 0xFFFFFFFF, [pattern]
            handle = 0x700 + len(handles)
            handles[handle] = rest
            fill(a[1], rest.pop(0))
            return handle, [pattern]

        def following(mach, a):
            rest = handles[a[0]]
            if not rest:
                return 0, None
            fill(a[1], rest.pop(0))
            return 1, None

        stub('find', 'first', 'cdecl', 2, first)
        stub('next', 'next', 'cdecl', 2, following)
        stub('close', 'close', 'cdecl', 1, lambda mach, a: (1, None))
    return m


# {directory: ((name, attributes), ...)}; 1 read-only, 0x10 directory, 0x20 archive
_TREE = {
    '': (('save', 0x11),),
    'save': (('a.sav', 0x21), ('sub', 0x11), ('b.sav', 0x20)),
    'save\\sub': (('deep', 0x10), ('c.sav', 0x23)),
    'save\\sub\\deep': (('d.sav', 0xFFFFFFFF), ('e', 1)),
}
SETS = {
    'missing': dict(path=b'nothing', tree=_TREE),
    'empty-folder': dict(path=b'temp', tree={'': (('temp', 0x10),), 'temp': ()}),
    'one-file': dict(path=b'temp', tree={'': (('temp', 0x11),), 'temp': (('x', 0x27),)}),
    'tree': dict(path=b'save', tree=_TREE),
    'plain-file': dict(path=b'f.txt', tree={'': (('f.txt', 0x21),)}),
    'contents-only': dict(path=b'save', tree={k: v for k, v in _TREE.items() if k}),
}
