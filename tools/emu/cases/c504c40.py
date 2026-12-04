"""0x504C40 CMessageSaveGame::MarshalMessage(pData, dwSize).

Two stores plus one constant store (exe 0x504C40-0x504C7E): *dwSize = 4,
then **pData = low byte of m_strRef (this+0xC, `mov al,[esi+0xC]` /
`mov [edx],al`) -- the exe declares 4 bytes but writes 1; ours keeps
that quirk explicitly (src/CMessage.cpp:23243 NOTE).  The exe's
UTIL_ASSERT guard compares the .data global 0x8abe0c (STATICBUFFERSIZE,
initializer 16384, ZERO store instructions to it in .text) against 4
and calls UtilAssert 0x780c00 at 0x504C67 only when it is < 4 -- an
arm no real run reaches; ours constant-folds the same 0x4000
(src/CMessage.cpp:49) so the arm compiles out entirely (our body at
0x681e40: `*dwSize=4`, the byte store, `ret 8`, no branch).  Same
source-level check, same reachable behaviour, so the case drives the
only reachable path on both sides; no stubs needed.

Returns 'void' -- `void MarshalMessage(...)`; EAX ignored (`ret 8`).
m_strRef values cover the low-byte truncation edges: the store keeps
only bits 0-7 of the STRREF, so high-byte-only and 0xFF-low variants
pin the truncation on both sides.
"""

import struct

CASE = {
    'name': 'CMessageSaveGame::MarshalMessage',
    'short': 'SaveGame::Marshal',
    'exe': 0x504C40,
    'ours': 'CMessageSaveGame::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSaveGame',
    'this_size': 0x10,
    'members': ('m_strRef',),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(8)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel overwritten
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))
    m.set_this(ctx['off'][side]['m_strRef'], struct.pack('<I', inp['strRef']))
    return m


SETS = {
    # ordinary strref: low byte 0x78
    'set1-normal': dict(strRef=0x12345678),
    # zero message id
    'set2-zero': dict(strRef=0),
    # only the high byte set: store writes 0x00
    'set3-high-only': dict(strRef=0xAB000000),
    # all ones: store writes 0xFF
    'set4-ff': dict(strRef=0xFFFFFFFF),
    # boundary: exactly 4 (what the assert compares against) in the strref
    'set5-low-boundary': dict(strRef=0x00000004),
}
