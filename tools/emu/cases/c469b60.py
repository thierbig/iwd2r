"""CGameArea::CGameArea (exe 0x469B60) - thiscall(BYTE id), ret 4.

The block is filled with 0xA5 before the run, so a member that one side leaves
alone and the other clears shows.  Every member is compared by name, at its own
offset on each side.  The constructors of the embedded classes are stubbed and
compared as calls (which member, which arguments); they have rows of their own.
What this constructor stores into them afterwards is compared by name: the area
in m_cInfinity (0x469F36) and the height map of m_visibility (0x469EA0).

m_terrainTable and m_visibleTerrainTable come from the image's own tables
(0x8A8168, 0x8A8154), so they are compared by value.

Not compared: m_ptMousePos.  The exe leaves it unset; ours clears it (compat's
CPoint starts at zero).
"""
import struct
from pathlib import Path

import lib_model

CASE = {
    'name': 'CGameArea::CGameArea',
    'short': 'CGameArea::CGameArea',
    'exe': 0x469B60,
    'ours': ('map', '??0CGameArea@@QAE@E@Z'),
    'convention': 'thiscall', 'this_class': 'CGameArea', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'bitmap_orig': 0x7B2A40, 'bitmap_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'notes_orig': 0x47A730, 'notes_ours': ('map', '??0CGameAreaNotes@@QAE@XZ'),
        'infinity_orig': 0x5CC360, 'infinity_ours': ('map', '??0CInfinity@@QAE@XZ'),
        'search_orig': 0x547900, 'search_ours': ('map', '??0CSearchBitmap@@QAE@XZ'),
        'visibility_orig': 0x551770, 'visibility_ours': ('map', '??0CVisibilityMap@@QAE@XZ'),
        'sound_orig': 0x7A8BB0, 'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'vars_orig': 0x54FB40, 'vars_ours': ('map', '??0CVariableHash@@QAE@H@Z'),
        'named_orig': 0x550A20, 'named_ours': ('map', '??0CNamedCreatureVariableHash@@QAE@H@Z'),
        'initcs_orig': 0x8472D4,
        'initcs_ours': ('map', '?InitializeCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'static1_orig': 0x8D212C, 'static1_ours': ('map', '?dword_8D212C@CGameArea@@2HA'),
        'static2_orig': 0x8D2138, 'static2_ours': ('map', '?byte_8D2138@CGameArea@@2EA'),
        **lib_model.extra('cstring', 'mem_ours'),
    },
    'returns': 'void',                       # EAX is `this`
}

SETS = {'id-0': dict(id=0), 'id-1': dict(id=1), 'id-ff': dict(id=0xFF),
        'id-wide': dict(id=0xABCDEF12)}

# embedded objects: compared through their constructor calls and `NESTED`
EMBEDDED = {'field_1FC', 'field_214', 'm_bmLum', 'm_bmHeight', 'm_cGameAreaNotes', 'm_cInfinity',
            'm_search', 'm_visibility', 'm_sndAmbientDay', 'm_sndAmbientNight', 'm_variables',
            'm_namedCreatures', 'INIFile'}
# lists: everything behind the vtable pointer (head, tail, count, free, blocks, block size)
LISTS = {'m_entryPoints', 'm_lVertSort', 'm_lVertSortBack', 'm_lVertSortFlight', 'm_lVertSortAdd',
         'm_lVertSortBackAdd', 'm_lVertSortFlightAdd', 'm_lVertSortRemove', 'm_lVertSortBackRemove',
         'm_lVertSortFlightRemove', 'm_lTiledObjects', 'field_AAA'}
NESTED = {('m_cInfinity', 'm_pArea'): 0x68E, ('m_visibility', 'm_pDynamicHeight'): 0x8B8}
SIZE = 0xB40


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import Machine, blk_alloc

    src = Path(__file__).resolve().parent.parent.parent.parent / 'src'
    exe = layout.exe_members_dir('CGameArea', str(src))
    nested = {k: v for k, v in NESTED.items() if v is not None}
    off = {n: o for n, (o, _s) in exe.items()}
    size = {}
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        ours = layout.our_offsets(pdb, 'CGameArea')
        off = {n: ours[n][0] for n in exe}
        nested = {k: layout.nested_offset(pdb, 'CGameArea', k) for k in nested}
    # The exe side has no member sizes, only gaps; the widths of the types are
    # the same in both builds, so take them from the declarations.
    for n in exe:
        size[n] = WIDTH.get(n, exe[n][1])
    by_off = {o: n for n, o in off.items()}

    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10, [('id', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    this = lib.big_block(SIZE)
    m.this_addr = this
    m.uc.mem_write(this, b'\xA5' * SIZE)
    m.uc.mem_write(arg, struct.pack('<I', inp['id']))
    m.uc.mem_write(addrs['static1_' + side], b'\xA5' * 4)
    m.uc.mem_write(addrs['static2_' + side], b'\xA5')

    def member(name, key, nargs=0, **kw):
        def action(_m, a):
            return a[0], [by_off.get(a[0] - this, hex(a[0] - this)), *a[1:]]
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action, **kw})

    for name, key, nargs in (('CVidBitmap', 'bitmap', 0), ('CGameAreaNotes', 'notes', 0),
                             ('CInfinity', 'infinity', 0), ('CSearchBitmap', 'search', 0),
                             ('CVisibilityMap', 'visibility', 0), ('CSound', 'sound', 0),
                             ('CVariableHash', 'vars', 1),
                             ('CNamedCreatureVariableHash', 'named', 1)):
        member(name, key, nargs)
    exe_side = side == 'orig'
    member('InitializeCriticalSection', 'initcs', 1, kind='iat' if exe_side else 'code',
           conv='stdcall' if exe_side else 'cdecl', pop=4 if exe_side else 0)

    def value(at, n):
        raw = bytes(m.uc.mem_read(this + at, n))
        return 'this' if raw == struct.pack('<I', this) else raw.hex()

    def after():
        out = [f'{n}={value(off[n], size[n])}' for n in exe 
               if n not in EMBEDDED | LISTS | {'m_ptMousePos'}]
        out += [f'{n}={value(off[n] + 4, 0x18)}' for n in sorted(LISTS)]
        out += [f'{".".join(k)}={value(o, 4)}' for k, o in nested.items()]
        out += [f'INIFile={lib.get(this + off["INIFile"] + 0x1C)} {value(off["INIFile"] + 4, 0x18)}',
                bytes(m.uc.mem_read(addrs['static1_' + side], 4)).hex(),
                bytes(m.uc.mem_read(addrs['static2_' + side], 1)).hex()]
        return ['after', sorted(out)]
    m.at_end.append(after)
    return m


# Members with padding behind them: the width of their type.
WIDTH = {'m_id': 1, 'm_firstRender': 1, 'm_nRandomMonster': 1, 'field_436': 1, 'field_241': 1,
         'm_sndAmbientVolume': 1, 'field_AE6': 1, 'm_bTravelSquare': 1}
