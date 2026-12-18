"""0x423790 CResBIO::~CResBIO -- the complete destructor.

exe (objdump 0x423790-0x42379B): `mov DWORD PTR [ecx],0x8480C8` (the
CResBIO vtable), `jmp 0x77E2F0` (CRes::~CRes, tail call with this in
ecx).  The scalar deleting thunk 0x423770 (vtable 0x8480C8 slot 1)
calls it; that thunk is not this row.

Ours: ??1CResBIO@@UAE@XZ (empty braces, src/CResBIO.cpp).

Stub: CRes::~CRes (exe 0x77E2F0 / ours ??1CRes@@UAE@XZ), thiscall, no
args -- its real body dumps the resource out of g_pChitin->cDimm, which
does not exist under the emulator; the call (and its `this`) is what is
compared.  vptr_norm: the vtable store's value is each image's own
CResBIO vtable, normalized.

Sets: m_bParsed 0, 1 and a sentinel (the dtor must touch nothing but
the vptr).

MEASURED (oracle emu, 2026-12-17): 3/3 EQUAL.
"""

import struct

CASE = {
    'name': 'CResBIO::~CResBIO',
    'short': 'CResBIO::dtor',
    'exe': 0x423790,
    'ours': ('map', '??1CResBIO@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResBIO',
    'this_size': 0x54,
    'members': ('m_bParsed',),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'base_orig': 0x77E2F0,
        'base_ours': ('map', '??1CRes@@UAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.add_stub({'name': 'CRes::~CRes', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m


SETS = {
    'zeroed': dict(parsed=0),
    'parsed': dict(parsed=1),
    'parsed-sentinel': dict(parsed=0xDEADC0DE),
}
