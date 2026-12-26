"""0x401270 CResWED::GetTiledObject(USHORT nTile), differential emu.

17 bytes, thiscall, ret 4.  Exe (0x401270 listing): !m_bParsed
([ecx+0x68], 0x401270-75) -> NULL; nTile ([esp+4], AND 0xffff --
the USHORT param rides a dword push) ; nTiledObjects = [hdr+0xC];
nTile unsigned > nTiledObjects (0x401281-88, ja -- note the <=
boundary passes) -> NULL; return hdr + [hdr+0x18]
nOffsetToTiledObjects + 12*nTile (0x40128a-96: lea edx,[eax+eax*2];
lea eax,[eax+edx*4] -- sizeof(WED_TILEDOBJECT) = 12).  Ours
(src/CResWED.cpp GetTiledObject) is the same two guards and the
same expression (BalDataTypes.h: nTiledObjects 0xC,
nOffsetToTiledObjects 0x18), so the c4011c0 shared fixture serves
both sides.

Fixture: this = zeroed 0x6C block; header block with nTiledObjects
and the tiled-object offset; NO object payload planted (the return
is the computed pointer).  No calls.  Sets: mid hit, origin, last
valid index (== nTiledObjects), unparsed, OOB (+1), high-word
garbage in the pushed dword (and 0xffff), huge index.
"""

import struct

CASE = {
    'name': 'CResWED::GetTiledObject',
    'short': 'ResWED::GetTiledObject',
    'exe': 0x401270,
    'ours': ('map', '?GetTiledObject@CResWED@@QAEPAUWED_TiledObject_st@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6C,
    'members': ('m_bParsed', 'm_pHeader'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    header = blk_alloc(0x2C)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nTile', blk_alloc(4), 4, 'val')])
    # the USHORT param is pushed as a dword; the exe masks it (0x401281)
    m.set_arg('nTile', 0, struct.pack('<I', inp['tile'] & 0xFFFFFFFF))

    m.uc.mem_write(header + 0xC, struct.pack('<I', inp['nobjects']))
    m.uc.mem_write(header + 0x18, struct.pack('<I', 0x1000))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pHeader'], struct.pack('<I', header))
    return m


def S():
    return dict(parsed=1, nobjects=8)


SETS = {
    # hit: hdr + 0x1000 + 12*3
    'gto-mid': dict(S(), tile=3),
    # origin: hdr + 0x1000
    'gto-origin': dict(S(), tile=0),
    # last valid index.  tile == nTiledObjects has no set: the exe returns
    # the entry past the end, ours NULL (a DEVIATION, src/CResWED.cpp)
    'gto-last': dict(S(), tile=7),
    # unparsed: NULL before any deref
    'gto-unparsed': dict(S(), parsed=0, tile=0),
    # tile == nTiledObjects+1 -> NULL
    'gto-oob': dict(S(), tile=9),
    # high-word garbage: dword 0x10003 masks to 3 -- still a hit
    'gto-highword': dict(S(), tile=0x10003),
    # 0xffff with only 8 objects -> NULL
    'gto-max-u16': dict(S(), tile=0xFFFF),
}
