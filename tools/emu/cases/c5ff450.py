"""0x5FF450 CScreenConnection::UpdateSessionList, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 31 of the 37
basic blocks of the original.
No set reaches the assertions at 0x5FF48B, 0x5FF4B5. No set reaches 0x5FF58A,
0x5FF5B0 (CNetwork::GetSessionName).
"""
import world

CASE = world.case(0x5FF450, 570, 'CScreenConnection', 'CScreenConnection::UpdateSessionList')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 38},
    'draw-4': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
