"""0x401400 CResUI::Demand(void), differential emu.

94 bytes, thiscall, this = CResUI (0x60).  Exe (0x401400 listing):
pData = CRes::Demand() (direct non-virtual call 0x77E390, ret in
edi); if !m_bParsed ([esi+0x5C], 0x40140B) OR GetDemands()
(0x77E550) <= 1 (0x401419-0x40141C jg 0x401459): parse block --
pData != NULL -> m_pHeader [0x50] = pData FIRST (0x401422, before
the magic compares), then [edi] == "CHUI" 0x49554843 (0x401425) and
[edi+4] == "V1  " 0x20203156 (0x40142D) gate m_pPanels [0x54] =
pData + [edi+0x10] (nOffsetToPanelTable, 0x401436-9), m_pControlTable
[0x58] = pData + [edi+0xC] (nOffsetToControlTable, 0x40143E-3) and
m_bParsed [0x5C] = 1 (0x401446); !m_bParsed -> return NULL
(0x40144D-58), else return pData (0x401459).  So a bad magic STILL
writes m_pHeader, and m_bParsed=1 with GetDemands()<=1 re-parses.

Ours (src/CResUI.cpp Demand) is the same shape; ours' UI_HEADER
field offsets equal the exe's frozen reads (src/BalDataTypes.h
pack(2): nOffsetToControlTable 0xC, nOffsetToPanelTable 0x10), so
one shared-shaped data block is planted for both sides.

Fixture: this = zeroed 0x60 block; data block carries exactly the
four fields the exe reads (magic, version, ctl offset, panel
offset).  CRes::Demand / CRes::GetDemands stubbed BOTH sides (their
own rows): the Demand stub rets the set's planted data pointer (or
NULL), GetDemands rets the set's demand count; both thiscall nargs 0
pop 0 (no stack args, callee pops none).  Member writes on `this`
compare through final_state; the data block is read-only.

Sets drive: fresh parse of a valid header, bad version (m_pHeader
written, NULL returned), bad magic, NULL data (no writes), parsed +
busy (skip, no writes), parsed + GetDemands()==1 (re-parse), parsed +
GetDemands()==1 + NULL data (falls through to return NULL), zero
table offsets (both pointers land on the data block itself).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResUI::Demand',
    'short': 'ResUI::Demand',
    'exe': 0x401400,
    'ours': 'CResUI::Demand',
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x60,
    'members': ('m_pHeader', 'm_pPanels', 'm_pControlTable', 'm_bParsed'),
    'field_mapped': False,
    'extra': {
        'dem_orig': 0x77E390,           # frozen: CRes::Demand
        'dem_ours': ('map', 'CRes::Demand'),
        'gd_orig': 0x77E550,            # frozen: CRes::GetDemands
        'gd_ours': ('map', 'CRes::GetDemands'),
    },
    'returns': 'u32',
}

MAGIC1 = b'CHUI'
MAGIC2 = b'V1  '


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    data = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    ret = 0
    if inp['pdata']:
        m.uc.mem_write(data + 0, inp['magic1'])
        m.uc.mem_write(data + 4, inp['magic2'])
        m.uc.mem_write(data + 0xC, struct.pack('<I', inp['ctl_off']))
        m.uc.mem_write(data + 0x10, struct.pack('<I', inp['panel_off']))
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
    # fresh parse: zeroed this (m_bParsed = 0), valid magic -> full
    # member write set, returns data
    'dem-fresh-parse': dict(pdata=1, parsed=0, demands=2,
                            magic1=MAGIC1, magic2=MAGIC2,
                            ctl_off=0x100, panel_off=0x2300),
    # version magic wrong: m_pHeader still written, m_bParsed stays 0,
    # returns NULL
    'dem-bad-version': dict(pdata=1, parsed=0, demands=2,
                            magic1=MAGIC1, magic2=b'V2  ',
                            ctl_off=0x100, panel_off=0x2300),
    # file magic wrong: same arm
    'dem-bad-magic': dict(pdata=1, parsed=0, demands=2,
                          magic1=b'CHU1', magic2=MAGIC2,
                          ctl_off=0x100, panel_off=0x2300),
    # no data at all: no member writes, returns NULL
    'dem-null-data': dict(pdata=0, parsed=0, demands=2,
                          magic1=MAGIC1, magic2=MAGIC2,
                          ctl_off=0, panel_off=0),
    # parsed + busy (GetDemands() > 1): parse block skipped entirely,
    # returns data, no writes
    'dem-parsed-busy': dict(pdata=1, parsed=1, demands=5,
                            magic1=MAGIC1, magic2=MAGIC2,
                            ctl_off=0x100, panel_off=0x2300),
    # parsed but GetDemands() <= 1: re-parse of the valid header,
    # member writes happen again, returns data
    'dem-parsed-redemand': dict(pdata=1, parsed=1, demands=1,
                                magic1=MAGIC1, magic2=MAGIC2,
                                ctl_off=0x40, panel_off=0x80),
    # parsed + redemand + NULL data: inner block skipped, !m_bParsed is
    # FALSE so the fall-through returns NULL (pData) with no writes
    'dem-parsed-redemand-null': dict(pdata=0, parsed=1, demands=1,
                                     magic1=MAGIC1, magic2=MAGIC2,
                                     ctl_off=0, panel_off=0),
    # valid magic with zero table offsets: both pointers land on the
    # data block itself (pData + 0)
    'dem-zero-offsets': dict(pdata=1, parsed=0, demands=2,
                             magic1=MAGIC1, magic2=MAGIC2,
                             ctl_off=0, panel_off=0),
}
