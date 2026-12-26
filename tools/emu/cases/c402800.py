"""0x402800 CResWorldMap::Demand(void), differential emu.

75 bytes, thiscall, this = CResWorldMap (0x54; m_bParsed frozen at
[esi+0x50]).  Exe (0x402800 listing) is CResUI::Demand's shape with
the parse INLINED (src/CResWorldMap.cpp Parse carries a NOTE: Inlined
-- ours calls its own Parse; the call resolves per side): pData =
CRes::Demand() (0x77E390); if !m_bParsed (0x40280B) OR GetDemands()
(0x77E550) <= 1 (0x402819-0x40281C): pData != NULL and [edi] ==
"WMAP" 0x50414D57 (0x402822) and [edi+4] == "V1.0" 0x302E3156
(0x40282A) -> m_bParsed [0x50] = 1 (0x402833); !m_bParsed -> NULL
(0x40283A-45), else pData.  Unlike CResUI no m_pHeader is stored and
no pointer members exist -- the only member write is m_bParsed.

Fixture: this = zeroed 0x54 block, m_bParsed planted per side
through the resolved member offset; data block with the 8 magic
bytes.  CRes::Demand / CRes::GetDemands stubbed BOTH sides (same
frozen exe addresses as c401400; ours by map name): the Demand stub
rets the set's data pointer (or NULL), GetDemands rets the demand
count; thiscall nargs 0 pop 0.  If ours' build routed the magic
compare through the CRT memcmp import the case stubs it on the ours
side only as a passthrough compare (single-side stubs are
inline_ok); the 2026-12-20 build inlined the compare, so no stub is
present.

Sets: fresh parse, bad first dword, bad second dword, NULL data,
parsed + busy (skip), parsed + GetDemands()==1 (re-parse), parsed +
re-demand + NULL data.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResWorldMap::Demand',
    'short': 'ResWorldMap::Demand',
    'exe': 0x402800,
    'ours': 'CResWorldMap::Demand',
    'convention': 'thiscall',
    'this_class': 'CResWorldMap',
    'this_size': 0x54,
    'members': ('m_bParsed',),
    'field_mapped': False,
    'extra': {
        'dem_orig': 0x77E390,           # frozen: CRes::Demand
        'dem_ours': ('map', 'CRes::Demand'),
        'gd_orig': 0x77E550,            # frozen: CRes::GetDemands
        'gd_ours': ('map', 'CRes::GetDemands'),
    },
    'returns': 'u32',
}

MAGIC1 = b'WMAP'
MAGIC2 = b'V1.0'


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    data = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    ret = 0
    if inp['pdata']:
        m.uc.mem_write(data + 0, inp['magic1'])
        m.uc.mem_write(data + 4, inp['magic2'])
        ret = data   # CRes::Demand hands back the data block address
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))

    m.add_stub({'name': 'CRes::Demand', 'kind': 'code',
                'addr': addrs['dem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': ret}})
    m.add_stub({'name': 'CRes::GetDemands', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['demands']}})
    return m


SETS = {
    'wm-fresh-parse': dict(pdata=1, parsed=0, demands=2,
                           magic1=MAGIC1, magic2=MAGIC2),
    'wm-bad-magic1': dict(pdata=1, parsed=0, demands=2,
                          magic1=b'WMAP1', magic2=MAGIC2),
    'wm-bad-magic2': dict(pdata=1, parsed=0, demands=2,
                          magic1=MAGIC1, magic2=b'V1.1'),
    'wm-null-data': dict(pdata=0, parsed=0, demands=2,
                         magic1=MAGIC1, magic2=MAGIC2),
    'wm-parsed-busy': dict(pdata=1, parsed=1, demands=5,
                           magic1=MAGIC1, magic2=MAGIC2),
    'wm-parsed-redemand': dict(pdata=1, parsed=1, demands=1,
                               magic1=MAGIC1, magic2=MAGIC2),
    'wm-parsed-redemand-null': dict(pdata=0, parsed=1, demands=1,
                                    magic1=MAGIC1, magic2=MAGIC2),
}
