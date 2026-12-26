"""0x5165E0 CMessageEndGame::UnmarshalMessage(BYTE* pData, DWORD
dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (3)
    field_C = *(DWORD*)(pData + 3);                (this +0xC)
    field_10 = *(DWORD*)(pData + 7);               (this +0x10)
    UTIL_ASSERT(cnt == dwSize);                    (11 == 11 -- never
                                                    fires: the dwSize
                                                    != 11 arm is covered
                                                    by the parity asm
                                                    column; ours' noreturn
                                                    UtilAssert has no
                                                    continuation to run)
    return TRUE;

Clone of c5164B0's simple-unmarshal shape, two dwords wide (c516300
read the WORD variant): this seeded 0x66s with field_C/field_10
pre-plant 0xA5A5A5A5 so both stores must land, pData header bytes
C7 C6 C5 skipped, dwSize seeded 11 in every set (3 + 8 keeps the
count assert quiet on both sides).  UtilAssert cdecl noreturn both
sides.  Returns 'u32' -- always TRUE.

MEASURED (build 2df903eb9, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageEndGame::UnmarshalMessage',
    'short': 'CMessageEndGame::Unmarshal',
    'exe': 0x5165E0,
    'ours': 'CMessageEndGame::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEndGame',
    'this_size': 0x14,
    'members': ('field_C', 'field_10'),
    'field_mapped': True,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    pdata = blk_alloc(16)
    pdata_cell = blk_alloc(4)
    dwsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])
    m.uc.mem_write(pdata_cell, struct.pack('<I', pdata))
    m.set_this(0, b'\x66' * 0x14)
    m.set_this(ctx['off'][side]['field_C'], struct.pack('<I', 0xA5A5A5A5))
    m.set_this(ctx['off'][side]['field_10'], struct.pack('<I', 0xA5A5A5A5))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')     # header bytes, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['fieldC']))
    m.uc.mem_write(pdata + 7, struct.pack('<I', inp['field10']))
    m.uc.mem_write(pdata + 11, b'\xDD\xDD\xDD\xDD\xDD')
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 11))  # 3 + 8, assert quiet
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    'eg-plain': dict(fieldC=0x1234, field10=0x5678),
    'eg-neg': dict(fieldC=-1, field10=0x7FFFFFFF),
    'eg-zero': dict(fieldC=0, field10=0),
}
