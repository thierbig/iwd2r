"""0x5164B0 CMessageSetAreaExplored::UnmarshalMessage(BYTE* pData,
DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (3)
    m_bExplored = *(BOOLEAN*)(pData + 3);          (this +0xC)
    UTIL_ASSERT(cnt == dwSize);                    (4 == 4 -- never fires:
                                                    the dwSize != 4 arm is
                                                    covered by the parity
                                                    asm column; ours' noreturn
                                                    UtilAssert has no
                                                    continuation to run)
    return TRUE;

Clone of c516080's simple-unmarshal shape: this seeded 0x66s with
m_bExplored = 0xA5 so the BYTE store must land, pData header bytes
C7 C6 C5 skipped, dwSize seeded 4 in every set (3 + 1 keeps the
count assert quiet on both sides).  UtilAssert cdecl noreturn both
sides.  Returns 'u32' -- always TRUE.

MEASURED (build f3f5acec2, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageSetAreaExplored::UnmarshalMessage',
    'short': 'CMessageSetAreaExplored::Unmarshal',
    'exe': 0x5164B0,
    'ours': 'CMessageSetAreaExplored::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaExplored',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bExplored'),
    'field_mapped': True,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pdata = blk_alloc(8)
    pdata_cell = blk_alloc(4)
    dwsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])
    m.uc.mem_write(pdata_cell, struct.pack('<I', pdata))
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_bExplored'], struct.pack('<B', 0xA5))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')     # header bytes, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<B', inp['explored']))
    m.uc.mem_write(pdata + 4, b'\xDD\xDD\xDD\xDD')
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 4))  # 3 + 1, assert quiet
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    'ex-1': dict(explored=1),
    'ex-0': dict(explored=0),
    'ex-ff': dict(explored=0xFF),
}
