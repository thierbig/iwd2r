"""0x600B50 CScreenConnection::HandleEMEvent, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 78 of the 177
basic blocks of the original.
No set reaches the assertion at 0x60136F. No set reaches 0x600BF2, 0x600C14,
0x600C28, 0x600C3E, 0x600C4D, 0x600C54, 0x600C5C, 0x600C63, 0x600C77, 0x600C95,
0x600CA4, 0x600CAF (CGameSpy::sub_4D0B20), 0x600CC6, 0x600CCA and 83 further
blocks.
"""
import world

CASE = world.case(0x600B50, 2370, 'CScreenConnection', 'CScreenConnection::HandleEMEvent')

SETS = {
    'draw-0': {'seed': 34, 'set': {'arg0': 1, 'arg1': 2}},
    'draw-1': {'seed': 1, 'set': {'arg0': 0, 'arg1': 2, 'chitin.cNetwork.m_bIsHost': 1}},
    'draw-2': {'seed': 36, 'set': {'arg0': 2}},
    'draw-3': {'seed': 0, 'set': {'arg0': 0}},
    'draw-4': {'seed': 2, 'set': {'arg0': 1}},
    'draw-5': {'seed': 1, 'set': {'arg0': 2, 'arg1': 2}},
    'draw-6': {'seed': 34, 'set': {'arg0': 1}},
    'draw-7': {'seed': 34, 'set': {'arg0': 0}},
    'draw-8': {'seed': 0, 'set': {'arg0': 0, 'HostNewSession#0.ret': 1}},
    'draw-9': {'seed': 11, 'set': {'arg0': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
