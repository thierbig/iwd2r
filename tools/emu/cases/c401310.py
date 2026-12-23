"""0x401310 CResWED::Release(), differential emu.

20 bytes, thiscall, 0 stack args, ret int.  Exe (0x401310 listing):
call CRes::Release 0x77E5F0 -> edi (the return code); call
CRes::GetDemands 0x77E550 (real-safe leaf: mov eax,[ecx+0x40]);
jg keep (demands dword > 0, signed); else clear the six parsed-state
fields: m_bParsed [esi+0x68], m_pHeader [esi+0x50], m_pLayers
[esi+0x54], m_pPolyHeader [esi+0x58], m_pPolyList [esi+0x60],
m_pPolyPoints [esi+0x64]; return edi either way.  Ours
(src/CResWED.cpp Release) is the same: CRes::Release(); if
GetDemands() <= 0 the same six clears; return rc -- the c4022b0
(CResBIO::Release) shared fixture shape serves both sides.

Fixture: this = CResWED block with the six fields planted with
distinct nonzero values (so a clear is observable and a keep leaves
them untouched) and field_40 driving the demands; CRes::Release
stubbed both sides (nargs 0, ret 2 -- the stub ret is the outer
function's return on both sides); CRes::GetDemands watched both
sides and run REAL (the [this+0x40] leaf).  Sets: demands 3/1 keep,
0/-1/INT_MIN clear, INT_MAX keep, plus an already-clear block.
"""

import struct

CASE = {
    'name': 'CResWED::Release',
    'short': 'ResWED::Release',
    'exe': 0x401310,
    'ours': ('map', '?Release@CResWED@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('field_40', 'm_bParsed', 'm_pHeader', 'm_pLayers',
                'm_pPolyHeader', 'm_pPolyList', 'm_pPolyPoints'),
    'field_mapped': False,
    'extra': {
        'rel_orig': 0x77E5F0,           # frozen: CRes::Release
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'gd_orig': 0x77E550,            # frozen: CRes::GetDemands
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}

FIELDS = ('m_bParsed', 'm_pHeader', 'm_pLayers', 'm_pPolyHeader',
          'm_pPolyList', 'm_pPolyPoints')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    for i, name in enumerate(FIELDS):
        m.uc.mem_write(this + off[name],
                       struct.pack('<I', inp['planted'][i]))
    m.uc.mem_write(this + off['field_40'],
                   struct.pack('<i', inp['demands']))

    m.add_stub({'name': 'CRes::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 2}})
    m.add_watch({'name': 'CRes::GetDemands', 'addr': addrs['gd_' + side],
                 'conv': 'thiscall', 'nargs': 0})
    return m


def S(demands, planted=True):
    return dict(demands=demands,
                planted=tuple(0x11110000 + 4 * i for i in range(6))
                if planted else (0, 0, 0, 0, 0, 0))


SETS = {
    # demands > 0 keeps the parsed state; rc = 2 from the stubbed release
    'rel-busy3': dict(S(3)),
    'rel-busy1': dict(S(1)),
    'rel-busymax': dict(S(0x7FFFFFFF)),
    # demands <= 0 clears all six fields
    'rel-free0': dict(S(0)),
    'rel-free-1': dict(S(-1)),
    'rel-freemin': dict(S(-0x80000000)),
    # already-clear block, demands 0: clears clear zeros
    'rel-alreadyclear': dict(S(0, planted=False)),
}
