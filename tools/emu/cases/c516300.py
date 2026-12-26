"""0x516300 CMessageSetAreaRestEncounter::UnmarshalMessage(BYTE* pData,
DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (3)
    m_probDay   = *(WORD*)(pData + 3);             (this +0xC)
    m_probNight = *(WORD*)(pData + 5);             (this +0xE)
    UTIL_ASSERT(cnt == dwSize);                    (7 == 7 -- never fires:
                                                    the dwSize != 7 arm is
                                                    covered by the parity
                                                    asm column; ours' noreturn
                                                    UtilAssert has no
                                                    continuation to run)
    return TRUE;

Clone of c516080's simple-unmarshal shape: this seeded 0x66s with
m_probDay = 0xA5 / m_probNight = 0x5A so both WORD stores must land,
pData header bytes C7 C6 C5 skipped, dwSize seeded 7 in every set
(7 == 7 keeps the count assert quiet on both sides).  UtilAssert cdecl
noreturn both sides.  Returns 'u32' -- always TRUE.

MEASURED (build 61f945c61, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageSetAreaRestEncounter::UnmarshalMessage',
    'short': 'CMessageSetAreaRestEncounter::Unmarshal',
    'exe': 0x516300,
    'ours': 'CMessageSetAreaRestEncounter::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaRestEncounter',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_probDay', 'm_probNight'),
    'field_mapped': True,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pdata = blk_alloc(10)
    pdata_cell = blk_alloc(4)
    dwsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])
    m.uc.mem_write(pdata_cell, struct.pack('<I', pdata))
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_probDay'], struct.pack('<H', 0xA5))
    m.set_this(ctx['off'][side]['m_probNight'], struct.pack('<H', 0x5A))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')     # header bytes, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<H', inp['dayVal']))
    m.uc.mem_write(pdata + 5, struct.pack('<H', inp['nightVal']))
    m.uc.mem_write(pdata + 7, b'\xDD\xDD\xDD')
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 7))  # 3 + 2 + 2, quiet
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    'at-7': dict(dayVal=1, nightVal=2),
    'at-0': dict(dayVal=0, nightVal=0),
    'at-ffff': dict(dayVal=0xFFFF, nightVal=0x8000),
}
