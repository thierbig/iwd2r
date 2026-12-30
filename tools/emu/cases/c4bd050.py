"""0x4BD050 CGameEffectReplaceSelf::ApplyEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 59 of the 74
basic blocks of the original.
"""
import world

CASE = world.case(0x4BD050, 1249, 'CGameEffectReplaceSelf', 'CGameEffectReplaceSelf::ApplyEffect', real=('CGameAnimationType::GetEllipseRect',), stub=('CUtil::UtilAssert',), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 8},
    # the exe's inlined GetListType asserts m_animation != NULL (cmp
    # [edx+0x50f0],ebp 0x4BD3FD / jne 0x4BD421 / UtilAssert(2086)
    # 0x4BD405..0x4BD415) before the virtual call -- plant a denied sprite
    # whose m_animation is NULL so both machines stop at their assert stub
    # (world.py records terminated=('assert', calls) and compares the prefix).
    'null-anim': {'seed': 0, 'set': {'GetDeny#0.out2.m_animation.m_animation': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
