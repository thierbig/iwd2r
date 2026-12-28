"""0x6048A0 CUIControlEditConnectionWithDefault::OnKeyDown, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 6 of the 8 basic blocks of the
original. 'pconn-null' plants chitin.m_pEngineConnection = 0 and drives the
pConnection-null assert at 0x6048be (both sides terminate in assert()); the
last miss is the dead `add esp,0x10` tail 0x6048d3 behind the noreturn
UtilAssert 0x780C00.

Without the fix (commit 250b5cc7e) the set draw-0 differs.
"""
import world

CASE = world.case(0x6048A0, 92, 'CUIControlEditConnectionWithDefault', 'CUIControlEditConnectionWithDefault::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'pconn-null': {'seed': 1, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
