"""0x790600 CChitin::ReadIniFiles() -> void.

Exe: nothing when [this+0x4c] is set.  Otherwise the ini's [Alias] section,
read through GetPrivateProfileStringA (256-byte buffer, empty default, the
name from [vtable+0xa0]):

  0x79067D  no "HD0:" -> one alias "path:=.\\"
  0x790705  else "HD0:=" + value in lower case, then "CD1:", "CD2:", ... as
            "CDn:=value" in lower case until one is empty (0x7907DA); the
            counter is a byte (0x79077C)
  0x7906C9  an alias that AddAlias (0x781a90, the list at +0x1916) refuses is
            deleted through its vtable

Runs on the string model of tools/emu/lib_model.py.  The CAlias constructor is
stubbed and records the text it gets; the ini is a Python table.
"""
import struct

import lib_model

CASE = {
    'name': 'CChitin::ReadIniFiles',
    'short': 'ReadIniFiles',
    'exe': 0x790600,
    'ours': ('map', '?ReadIniFiles@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1C60,
    'members': ('field_4C', 'lAliases'),
    'field_mapped': False,
    'extra': {
        **lib_model.extra('cstring', 'mem_ours'),
        'ini_orig': 0x84730C,
        'ini_ours': ('map', '?GetPrivateProfileStringA@@YAIPBD00PADI0@Z'),
        'lower_orig': 0x7FD102,
        'lower_ours': ('map', '?MakeLower@CString@@QAEXXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'alias_orig': 0x781720,
        'alias_ours': ('map', '??0CAlias@@QAE@AAVCString@@@Z'),
        'add_orig': 0x781A90,
        'add_ours': ('map', '?AddAlias@CAliasList@@QAEHPAVCAlias@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this, vt, avt = blk_alloc(size), blk_alloc(0x200), blk_alloc(0x40)
    orig = side == 'orig'
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    lib = lib_model.Lib(m, side, addrs)
    uc = m.uc
    ininame = lib.new_chars(b'.\\Icewind2.ini')
    name, drop, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x420, STUB_PAGE + 0x440
    uc.mem_write(vt, struct.pack('<I', trip) * 0x80)
    uc.mem_write(vt + 0xA0, struct.pack('<I', name))
    uc.mem_write(this, struct.pack('<I', vt))
    uc.mem_write(avt, struct.pack('<I', trip) * 0x10)
    uc.mem_write(avt + 4, struct.pack('<I', drop))
    m.set_this(ctx['off'][side]['field_4C'], struct.pack('<I', inp['skip']))
    aliases, results = [], list(inp['add'])

    def ini(mach, a):
        section, key, default = (lib.chars(p) for p in a[:3])
        text = inp['ini'].get(key.decode('latin-1'), default)[:a[4] - 1]
        uc.mem_write(a[3], text + b'\0')
        return len(text), [section, key, default, a[4], lib.chars(a[5])]

    def lower(mach, a):
        lib.put(a[0], lib.get(a[0]).lower())
        return 0, None

    def new(mach, a):
        # both classes are the exe's 0x28 bytes; the size is not the point
        ptr = lib.big_block(a[0])
        aliases.append(ptr)
        return ptr, []

    def alias(mach, a):
        uc.mem_write(a[0], struct.pack('<I', avt))
        return a[0], [aliases.index(a[0]), lib.get(a[1])]

    def add(mach, a):
        ok = results.pop(0) if results else 1
        return ok, [mach._norm(a[0]), aliases.index(a[1])]

    for n, conv, nargs, action in (('lower', 'thiscall', 0, lower), ('new', 'cdecl', 1, new),
                                   ('alias', 'thiscall', 1, alias), ('add', 'thiscall', 1, add)):
        m.add_stub({'name': n, 'kind': 'code', 'addr': addrs[f'{n}_{side}'], 'conv': conv,
                    'nargs': nargs, 'pop': 0 if conv == 'cdecl' else 4 * nargs, 'action': action})
    m.add_stub({'name': 'GetPrivateProfileStringA', 'kind': 'iat' if orig else 'code',
                'addr': addrs['ini_' + side], 'conv': 'cdecl', 'nargs': 6,
                'pop': 24 if orig else 0, 'action': ini})
    m.add_stub({'name': 'GetIniFileName', 'kind': 'code', 'addr': name, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': lambda mach, a: (ininame, [])})
    m.add_stub({'name': 'delete CAlias', 'kind': 'code', 'addr': drop, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': lambda mach, a: (0, [aliases.index(a[0]), a[1] & 1])})
    m.add_stub({'name': 'another vtable slot', 'kind': 'code', 'addr': trip,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'noreturn': True})
    return m


_FULL = {'HD0:': b'C:\\Games\\IWD2\\', 'CD1:': b'D:\\Data\\', 'CD2:': b'E:\\CD2\\',
         'CD4:': b'F:\\never read\\'}
_MANY = {'HD0:': b'x', **{f'CD{i}:': b'%d' % i for i in range(1, 13)}}
SETS = {k: dict(dict(skip=0, ini={}, add=()), **v) for k, v in {
    'skip': dict(skip=1, ini=_FULL),
    'no-ini': dict(),
    'no-ini-refused': dict(add=(0,)),
    'hd-only': dict(ini={'HD0:': b'C:\\IWD2\\'}),
    'full': dict(ini=_FULL),
    'full-refused': dict(ini=_FULL, add=(0, 1, 0)),
    'two-digits': dict(ini=_MANY),
    'cd-without-hd': dict(ini={'CD1:': b'D:\\'}),
    'long-value': dict(ini={'HD0:': b'A' * 400}),
}.items()}
