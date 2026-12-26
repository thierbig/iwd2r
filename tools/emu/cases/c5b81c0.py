"""0x5B81C0 CInfGame::SwapItemPersonal, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 80 of the 560
basic blocks of the original.
"""
import world

CASE = world.case(0x5B81C0, 6507, 'CInfGame', 'CInfGame::SwapItemPersonal', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 4, 'set': {'arg2.0x0': 0}},
    'draw-3': {'seed': 4, 'set': {'this.m_nCharacters': 1, 'chitin.cNetwork.m_nServiceProvider': 0}},
    'draw-4': {'seed': 7, 'set': {'arg1': 2, 'ShouldCheckItemRequirements#0.ret': 0}},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 7},
    'draw-7': {'seed': 7, 'set': {'arg1': 2}},
    'draw-8': {'seed': 9, 'set': {'GetMinCONRequired#0.ret': 2}},
    'draw-9': {'seed': 4, 'set': {
        'chitin.cNetwork.m_idLocalPlayer': 3,
        'this.m_nCharacters': 1,
        'chitin.cNetwork.m_nServiceProvider': 0,
    }},
    'draw-10': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
