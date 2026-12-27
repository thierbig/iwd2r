"""0x6C3910 CGameAnimationTypeMonsterAnkheg::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x6C3910, 1019, 'CGameAnimationTypeMonsterAnkheg', 'CGameAnimationTypeMonsterAnkheg::Render', real=('CAIObjectType::SetRadius',), clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1, 'set': {'this.m_currentVidCell': 0}},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 15},
    # pInfinity NULL fires the ObjAnimation.cpp:15919 assert (exe 0x6c3929
    # push/call UtilAssert 0x780c00, ours the same UTIL_ASSERT) on both
    # sides; the add esp,0x10 tails after the noreturn calls (0x6c393f,
    # 0x6c396c) execute never.  Still unreached: the whole MIRROR_BAM branch
    # (0x6c3992-0x6c39cb) is gated on the class static
    # CGameAnimationType::MIRROR_BAM (ds:0x8f8e14), which ours' definition
    # carries no // 0x8f8e14 label for, so the fixture cannot plant it.
    'assert-null-infinity': {'seed': 2, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
