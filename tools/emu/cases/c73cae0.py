"""0x73CAE0 CGameSprite::sub_73CAE0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 4
basic blocks of the original.  assert-null passes a NULL ability pointer so the UTIL_ASSERT at ObjCreatureAI.cpp line 10073 fires on both sides.
"""
import world

CASE = world.case(0x73CAE0, 39, 'CGameSprite', 'CGameSprite::sub_73CAE0', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'assert-null': {'seed': 0, 'set': {'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
