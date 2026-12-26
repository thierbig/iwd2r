"""0x6F50A0 CGameSprite::sub_6F50A0, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 38 of the 40
basic blocks of the original.  The last two (6f51d8, 6f52b1) are the
operator-new-returns-NULL arms behind 0x6f51a0 (new 0x54, the CVariable)
and 0x6f5233 (new 0x1e, the CMessageSetVariable) -- the emu's operator new
never fails, so they are unreachable as EQUAL.
"""
import world

CASE = world.case(0x6F50A0, 652, 'CGameSprite', 'CGameSprite::sub_6F50A0', clean=True)

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 27},
    # 0x6f5184 `je 0x6f5192` sends a NULL CVariableHash::FindKey result
    # (virtual [edx+4]) into the new-CVariable arm: operator new(0x54),
    # zero-init, CString copy (0x7fc98f), CVariable::SetName 0x452c60,
    # [esi+0x28]=1, hash stored into the manager, delete 0x7fc984, join
    # 0x6f5219.  The corpus never draws a NULL stub ret here, so pin the
    # first lookup's ret to 0.
    'var-new-0': {'seed': 19, 'set': {'CVariableHash->FindKey#0.ret': 0}},
    'var-new-1': {'seed': 6, 'set': {'CVariableHash->FindKey#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
