"""0x4CB820 CGameText::SetPositionInView, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 23 of the 23
basic blocks of the original.  draw-6 plants chitin.pActiveEngine = 0 so
the inlined ternary's pVidMode-NULL arm (0x4CB83D) counts; it must keep
m_vidCell.pRes set (the pRes == NULL arm dereferences pVidMode).
"""
import world

CASE = world.case(0x4CB820, 394, 'CGameText', 'CGameText::SetPositionInView', clean=True)

SETS = {
    'draw-0': {'seed': 940, 'set': {'this.m_vidCell.pRes': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 4, 'set': {'this.m_vidCell.pRes': 0}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 0, 'set': {'chitin.pActiveEngine': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
