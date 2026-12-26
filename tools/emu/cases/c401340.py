"""0x401340 CResWED::Parse(void* pData), differential emu.

108 bytes, thiscall ret 4.  Exe (0x401340 listing): m_pLayers
[ecx+0x54] = 0 FIRST (0x401346); pData NULL ([esp+4], 0x401344/4D) ->
return OLD m_bParsed [ecx+0x68] (0x40134F-52); m_pHeader [ecx+0x50] =
pData (0x401355); [pData] != "WED " 0x20444557 (0x401358) -> ret 0;
[pData+4] != "V1.3" 0x332e3156 (0x401365) -> ret 0 (the exe compares
inline, no memcmp call); then m_pLayers [0x54] = pData +
[pData+0x10] nOffsetToLayerHeaders (0x401373-8), m_pPolyHeader
[0x58] = pData + [pData+0x14] nOffsetToPolyHeader (0x40137B-80),
m_pScreenSectionList [0x5C] = pData + [polyhdr+0xC]
nOffsetToScreenSectionList (0x401383-8), m_pPolyList [0x60] = pData +
[polyhdr+4] (0x40138B-93), m_pPolyPoints [0x64] = pData +
[polyhdr+8] (0x401396-9E), m_bParsed [0x68] = 1 (0x4013A6), return 1
(0x40139E-A3).  Bad magic STILL leaves m_pHeader written and
m_pLayers NULL.  Ours (src/CResWED.cpp Parse) is the same shape;
BalDataTypes.h WED_WEDHEADER +0x10/+0x14 and WED_POLYHEADER
+4/+8/+0xC equal the exe's frozen reads, so one shared-shaped data
block serves both sides.

Fixture: this = zeroed 0x6C block (m_bParsed planted per set); data
block carries the magics and the four offsets.  No calls (ours'
memcmp lowers inline in the 2026-12-20 build; if it ever emits a
call, this case needs a single-side ours stub).  Sets: full parse,
NULL data (returns old flag), NULL data with m_bParsed=1 (returns 1
but still zeroes m_pLayers), both bad magics, zero offsets (all five
pointers land on pData), and a fresh-parse with a nonzero planted
m_bParsed.
"""

import struct

CASE = {
    'name': 'CResWED::Parse',
    'short': 'ResWED::Parse',
    'exe': 0x401340,
    'ours': ('map', '?Parse@CResWED@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('m_pHeader', 'm_pLayers', 'm_pPolyHeader',
                'm_pScreenSectionList', 'm_pPolyList', 'm_pPolyPoints',
                'm_bParsed'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

MAGIC1 = b'WED '
MAGIC2 = b'V1.3'


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', blk_alloc(4), 4, 'val')])

    ret = 0
    if inp['pdata']:
        data = blk_alloc(0x40)
        polyhdr = blk_alloc(0x14)
        m.uc.mem_write(data + 0, inp['magic1'])
        m.uc.mem_write(data + 4, inp['magic2'])
        m.uc.mem_write(data + 0x10, struct.pack('<I', inp['layers_off']))
        m.uc.mem_write(data + 0x14, struct.pack('<I', polyhdr - data))
        m.uc.mem_write(polyhdr + 4, struct.pack('<I', inp['polylist_off']))
        m.uc.mem_write(polyhdr + 8, struct.pack('<I', inp['points_off']))
        m.uc.mem_write(polyhdr + 0xC, struct.pack('<I', inp['sections_off']))
        ret = data
    m.set_arg('pData', 0, struct.pack('<I', ret))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    return m


SETS = {
    # full parse: five pointers + m_bParsed=1, ret 1
    'parse-ok': dict(pdata=1, parsed=0, magic1=MAGIC1, magic2=MAGIC2,
                     layers_off=0x100, polylist_off=0x400,
                     points_off=0x600, sections_off=0x500),
    # NULL data: only m_pLayers zeroed, returns the OLD m_bParsed (0)
    'parse-null-data': dict(pdata=0, parsed=0, magic1=MAGIC1, magic2=MAGIC2,
                            layers_off=0, polylist_off=0, points_off=0,
                            sections_off=0),
    # NULL data with m_bParsed=1: returns 1, m_pLayers still zeroed
    'parse-null-data-parsed': dict(pdata=0, parsed=1, magic1=MAGIC1,
                                   magic2=MAGIC2, layers_off=0,
                                   polylist_off=0, points_off=0,
                                   sections_off=0),
    # file magic wrong: m_pHeader written, m_pLayers NULL, ret 0
    'parse-bad-magic1': dict(pdata=1, parsed=0, magic1=b'WED1',
                             magic2=MAGIC2, layers_off=0x100,
                             polylist_off=0x400, points_off=0x600,
                             sections_off=0x500),
    # version magic wrong: same arm
    'parse-bad-version': dict(pdata=1, parsed=0, magic1=MAGIC1,
                              magic2=b'V1.2', layers_off=0x100,
                              polylist_off=0x400, points_off=0x600,
                              sections_off=0x500),
    # zero offsets: every derived pointer lands on pData
    'parse-zero-offsets': dict(pdata=1, parsed=0, magic1=MAGIC1,
                               magic2=MAGIC2, layers_off=0,
                               polylist_off=0, points_off=0,
                               sections_off=0),
    # reparse over a planted m_bParsed=1 (e.g. second Demand): same writes
    'parse-reparse': dict(pdata=1, parsed=1, magic1=MAGIC1, magic2=MAGIC2,
                          layers_off=0x100, polylist_off=0x400,
                          points_off=0x600, sections_off=0x500),
}
