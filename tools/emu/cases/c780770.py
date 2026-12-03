"""0x780770 CResTile::GetTileData(this) -- decoded tile pixel pointer.

Evidence + exe disasm: `mov eax,[ecx+0x60]; test eax,eax; jne parsed;
xor eax,eax; ret` then `mov eax,[ecx+0x54]` -- m_pTileData when
m_bParsed, else NULL.  Ours (src/CResTile.cpp) is the identical shape
on the +0x14-drifted CRes layout (m_pTileData 0x54->0x68, m_bParsed
0x60->0x74), seeded through ctx['off'][side]; field_mapped stays off
(the function writes nothing).  returns 'ptr': the parsed set
normalizes to the same heap block offset on both sides, the misses to
0; the parsed-with-null-pointer set pins that the flag alone decides
(no implicit parse-state deref).  """

import struct

CASE = {
    'name': 'CResTile::GetTileData',
    'short': 'CResTile::GetTileData',
    'exe': 0x780770,
    'ours': 'CResTile::GetTileData',
    'convention': 'thiscall',
    'this_class': 'CResTile',
    'this_size': 0x78,          # covers our +0x14-drifted m_bParsed at 0x74
    'members': ('m_bParsed', 'm_pTileData'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    off = ctx['off'][side]
    data = m.preseed_heap(0x20, b'\0' * 0x20, 0) if inp['have_data'] else 0
    m.set_this(off['m_bParsed'], bytes([inp['parsed']]))
    m.set_this(off['m_pTileData'], struct.pack('<I', data))
    return m


SETS = {
    'set1-unparsed':  dict(parsed=0, have_data=1),
    'set2-parsed':    dict(parsed=1, have_data=1),
    'set3-null-data': dict(parsed=1, have_data=0),
}
