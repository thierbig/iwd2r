"""0x516080 CMessageSetAreaType::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (3)
    m_areaType = *(WORD*)(pData + 3);              (this +0xC)
    UTIL_ASSERT(cnt == dwSize);                    (5 == 5 -- never fires:
                                                    the dwSize != 5 arm is
                                                    covered by the parity
                                                    asm column; ours' noreturn
                                                    UtilAssert has no
                                                    continuation to run)
    return TRUE;

Clone of c5158a0's simple-unmarshal shape: this seeded 0x66s with
m_areaType = 0xA5 so the WORD store must land, pData header bytes
C7 C6 C5 skipped, dwSize seeded 5 in every set (5 == 5 keeps the
count assert quiet on both sides).  UtilAssert cdecl noreturn both
sides.  Returns 'u32' -- always TRUE.

MEASURED (build e3eaa558e, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageSetAreaType::UnmarshalMessage',
    'short': 'CMessageSetAreaType::Unmarshal',
    'exe': 0x516080,
    'ours': 'CMessageSetAreaType::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaType',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_areaType'),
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
    m.set_this(ctx['off'][side]['m_areaType'], struct.pack('<H', 0xA5))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')     # header bytes, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<H', inp['areaType']))
    m.uc.mem_write(pdata + 5, b'\xDD\xDD\xDD')
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 5))  # 3 + 2, assert quiet
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    'at-1': dict(areaType=1),
    'at-0': dict(areaType=0),
    'at-ffff': dict(areaType=0xFFFF),
}
