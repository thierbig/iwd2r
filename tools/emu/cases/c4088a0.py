"""0x4088A0 GetCommType, /OPT:ICF-folded BROADCAST_OTHERS body (three classes).

Evidence docs/evidence/4088A0.md: the exe folds every BROADCAST_OTHERS
GetCommType onto ONE body (`mov ax,ds:0x84820c; ret`, objdump
0x4088a0: 66 a1 0c 82 84 00 / c3); the SHORT table at 0x848208 reads
[1, 2, 3, 4, 5, 0xFFFF], so 0x84820C holds 3 = CMessage::
BROADCAST_OTHERS.  Vtable slots all holding 0x4088A0: 0x84D580
(CMessageSpellLevelImmumityUpdate), 0x84D548
(CMessageProjectileImmumityUpdate), 0x84D328
(CMessageProjectileTrailingVFX).  Ours keeps one source-level copy per
class (src/CMessage.cpp // 0x4088A0 markers), each
`return BROADCAST_OTHERS;`; this case pins ONE of the three
(?GetCommType@CMessageSpellLevelImmumityUpdate@@UAEFXZ -- the bodies
are identical COMDATs, so one symbol covers the folded body; the other
two carry the same marker and return value).  The fork's
`return CMessage::SEND;` variant on the trailing-VFX class was NOT
kept -- the exe byte at 0x84820C is 3.  returns 'u16'; one set.
"""

CASE = {
    'name': 'CMessageSpellLevelImmumityUpdate::GetCommType',
    'short': 'GetCommType-folded(4088A0)',
    'exe': 0x4088A0,
    'ours': '?GetCommType@CMessageSpellLevelImmumityUpdate@@UAEFXZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
