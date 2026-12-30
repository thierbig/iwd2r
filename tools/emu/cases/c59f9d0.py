"""0x59F9D0 CInfGame::EndListManipulation, in a made-up world (tools/emu/world.py).

4 sets: three seeds cover the pArea != NULL body
(SetListManipulationThreadId(0) + LeaveCriticalSection(&field_214));
draw-3 passes pArea == NULL so both machines take the early-exit at
0x59f9f6 (return 0). Together they reach all 5 basic blocks.
"""
import world

CASE = world.case(0x59F9D0, 42, 'CInfGame', 'CInfGame::EndListManipulation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
