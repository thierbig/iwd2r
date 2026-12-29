"""0x706B40 CGameSprite::SetDirection, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x706B40, 308, 'CGameSprite', 'CGameSprite::SetDirection', ours=('map', '?SetDirection@CGameSprite@@QAEXABVCPoint@@@Z'))

SETS = {
    'draw-0': {'seed': 3, 'set': {'this.m_nDirection': 1}},
    'draw-1': {'seed': 321},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
    # m_pos == posDest takes the equal path (direction = m_nNewDirection);
    # m_nNewDirection = -9 with m_nDirection = -1 makes direction - m_nDirection
    # exactly -8, so the walk-back arm (m_nSequence 10 + m_walkBackwards) fires
    # and (direction + 8) % 16 goes negative -- exe 706c3d dec/or/inc fixup.
    'walkfix': {'seed': 0, 'set': {'this.m_pos.0': 5, 'this.m_pos.4': 7,
                                   'arg0.0x0': 5, 'arg0.0x4': 7,
                                   'this.m_nNewDirection': -9,
                                   'this.m_nDirection': -1,
                                   'this.m_nSequence': 10,
                                   'this.m_walkBackwards': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
