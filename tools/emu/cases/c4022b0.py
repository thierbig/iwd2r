"""0x4022B0 CResBIO::Release() -- release the resource, drop the parsed
latch only when the demand count runs out.

exe (objdump 0x4022B0-0x4022D1; the body is COMDAT-folded with
CResCHR::Release): push esi/edi; call CRes::Release 0x77E5F0 -> edi;
ecx = this; call CRes::GetDemands 0x77E550; test eax,eax; jg 0x4022CD
keeps [esi+0x50]; else [esi+0x50] = 0; return edi.  Ours:
?Release@CResBIO@@QAEHXZ (src/CResBIO.cpp).

Callees (the c402980 CResBinary::Release pattern):
  CRes::Release -- STUBBED both sides (exe 0x77E5F0 / ours map symbol):
    the real body walks g_pChitin->cDimm; the stub returns 2, which
    flows straight to the return.
  CRes::GetDemands -- runs REAL both sides (exe 0x77E550 / ours
    ?GetDemands@CRes@@QAEHXZ, `mov eax,[this+0x40]; ret`), watched so
    the per-side call lists must agree.

Sets drive the jg both ways and its edges (1, 0, -1, INT_MIN, INT_MAX)
and an already-clear latch.

MEASURED (oracle emu, 2026-12-17): 7/7 EQUAL.
"""

import struct

CASE = {
    'name': 'CResBIO::Release',
    'short': 'CResBIO::Release',
    'exe': 0x4022B0,
    'ours': ('map', '?Release@CResBIO@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBIO',
    'this_size': 0x54,
    'members': ('field_40', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'rel_orig': 0x77E5F0,
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x54, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.set_this(off['field_40'], struct.pack('<i', inp['f40']))
    m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 2}})
    m.add_watch({'name': 'CRes::GetDemands', 'addr': addrs['gd_' + side],
                 'conv': 'thiscall', 'nargs': 0})
    return m


W = dict(parsed=1)

SETS = {
    'demands3-keep': dict(W, f40=3),
    'demands1-keep': dict(W, f40=1),
    'demands0-clear': dict(W, f40=0),
    'demands-negative-clear': dict(W, f40=-1),
    'demands-min-clear': dict(W, f40=-0x80000000),
    'demands-max-keep': dict(W, f40=0x7FFFFFFF),
    'already-clear': dict(W, f40=0, parsed=0),
}
