"""0x78FDF0 CChitin::GetGameVersionInfo(HINSTANCE) -> void [static, cdecl].

Exe: the module's version block (GetModuleFileNameA with 256 bytes,
GetFileVersionInfoSizeA, new[], GetFileVersionInfoA), then three queries:

  0x78FE93  PrivateBuild present -> m_sBuildNumber (0x8fb938) is formatted with
            "%-2.2i%-2.2i%2.2s" from the compile-time date "Oct 16 2002" and
            time "15:36:32", else ""
  0x78FF61  ProductVersion -> m_sVersionNumber (0x8fb940), else ""
  0x78FFC2  ProductName -> m_sGameName (0x8fb944), else ""

No version block (size 0) leaves the three alone.  Runs on the string model of
tools/emu/lib_model.py; the three statics are compared by content at the end,
and the query strings, sizes and handles as call arguments.  strstr and atoi
are modelled on both sides.
"""
import struct

import lib_model

CASE = {
    'name': 'CChitin::GetGameVersionInfo',
    'short': 'GetGameVersionInfo',
    'exe': 0x78FDF0,
    'ours': ('map', '?GetGameVersionInfo@CChitin@@SAXPAUHINSTANCE__@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        **lib_model.extra('cstring', 'mem_ours', without=('s_format',)),
        'new_orig': 0x7FC95B, 'new_ours': ('map', '??_U@YAPAXI@Z'),
        'delete_orig': 0x7FC984, 'delete_ours': ('map', '??_V@YAXPAX@Z'),
        'format_orig': 0x7FAEE8,
        'format_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'module_orig': 0x847114,
        'module_ours': ('map', '?GetModuleFileNameA@@YAIPAUHINSTANCE__@@PADI@Z'),
        'size_orig': 0x7DE144,
        'size_ours': ('map', '?GetFileVersionInfoSizeA@@YAIPBDPAI@Z'),
        'info_orig': 0x7DE13E,
        'info_ours': ('map', '?GetFileVersionInfoA@@YAHPBDIIPAX@Z'),
        'query_orig': 0x7DE138,
        'query_ours': ('map', '?VerQueryValueA@@YAHPBXPBDPAPAXPAI@Z'),
        'strstr_orig': 0x7E9F00, 'strstr_ours': ('map', '_strstr'),
        # ours' atoi is a UCRT dllimport: the call site is `call [__imp__atoi]`
        # (ours 0x4a42fb), so bind the stub at the import slot, kind 'iat'.
        'atoi_orig': 0x7E7B8E, 'atoi_ours': ('map', '__imp__atoi'),
        'build_orig': 0x8FB938,
        'build_ours': ('map', '?m_sBuildNumber@CChitin@@2VCString@@A'),
        'version_orig': 0x8FB940,
        'version_ours': ('map', '?m_sVersionNumber@CChitin@@2VCString@@A'),
        'game_orig': 0x8FB944,
        'game_ours': ('map', '?m_sGameName@CChitin@@2VCString@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, cell = blk_alloc(0x10), blk_alloc(4)
    orig = side == 'orig'
    m = Machine(side, pe, addrs[side], 'cdecl', this, 0x10, [('hInstance', cell, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    uc = m.uc
    uc.mem_write(cell, struct.pack('<I', 0x00400000))
    statics = {n: addrs[f'{n}_{side}'] for n in ('build', 'version', 'game')}
    for n, at in statics.items():
        lib.name_cell(at, n)     # store records compare by tag, not address
        lib.put(at, b'old ' + n.encode())
    texts = {k: lib.new_chars(v) for k, v in inp['info'].items()}
    blocks = []

    def module(mach, a):
        # the buffer starts as the build date, as in the exe
        was = lib.chars(a[1])
        uc.mem_write(a[1], inp['module'] + b'\0')
        return len(inp['module']), [a[0], was, a[2]]

    def size(mach, a):
        uc.mem_write(a[1], struct.pack('<I', 0x4321))
        return inp['size'], [lib.chars(a[0])]

    def info(mach, a):
        return 1, [lib.chars(a[0]), a[1], a[2], blocks.index(a[3])]

    def query(mach, a):
        key = lib.chars(a[1])
        ptr = texts.get(key.rpartition(b'\\')[2].decode())
        if ptr:
            uc.mem_write(a[2], struct.pack('<I', ptr))
            uc.mem_write(a[3], struct.pack('<I', len(lib.chars(ptr)) + 1))
        return int(bool(ptr)), [blocks.index(a[0]), key]

    def new(mach, a):
        blocks.append(lib.big_block(a[0]))
        return blocks[-1], [a[0]]

    def fmt(mach, a):
        f = lib.chars(a[1])
        assert f == b'%-2.2i%-2.2i%2.2s', f
        out = b'%-2.2i%-2.2i%2.2s' % (a[2], a[3], lib.chars(a[4]))
        lib.put(a[0], out)
        return 0, [f, a[2], a[3], lib.chars(a[4])]

    def strstr(mach, a):
        at = lib.chars(a[0]).find(lib.chars(a[1]))
        return (a[0] + at if at >= 0 else 0), None

    for n, nargs, action in (('module', 3, module), ('size', 2, size), ('info', 4, info),
                             ('query', 4, query)):
        m.add_stub({'name': n, 'kind': 'iat' if orig and n == 'module' else 'code',
                    'addr': addrs[f'{n}_{side}'], 'conv': 'cdecl', 'nargs': nargs,
                    'pop': 4 * nargs if orig else 0, 'action': action})
    for n, nargs, action in (
            ('new', 1, new), ('delete', 1, lambda mach, a: (0, [blocks.index(a[0])])),
            ('format', 5, fmt), ('strstr', 2, strstr),
            ('atoi', 1, lambda mach, a: (int(lib.chars(a[0]).split()[0]), None))):
        m.add_stub({'name': n, 'kind': 'iat' if n == 'atoi' and not orig else 'code',
                    'addr': addrs[f'{n}_{side}'], 'conv': 'cdecl',
                    'nargs': nargs, 'pop': 0, 'action': action})
    m.at_end.append(lambda: ['statics', {n: lib.get(at) for n, at in statics.items()}])
    return m


_ALL = {'PrivateBuild': b'1', 'ProductVersion': b'2, 0, 1, 0',
        'ProductName': b'Icewind Dale II'}
SETS = {k: dict(dict(module=b'C:\\IWD2\\iwd2.exe', size=0x500, info=_ALL), **v)
        for k, v in {
    'all': dict(),
    'no-block': dict(size=0),
    'no-build': dict(info={k: v for k, v in _ALL.items() if k != 'PrivateBuild'}),
    'no-version': dict(info={k: v for k, v in _ALL.items() if k != 'ProductVersion'}),
    'no-name': dict(info={k: v for k, v in _ALL.items() if k != 'ProductName'}),
    'none': dict(info={}),
    'empty-texts': dict(info={k: b'' for k in _ALL}),
}.items()}
