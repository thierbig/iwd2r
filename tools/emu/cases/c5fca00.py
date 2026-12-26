"""0x5FCA00 CScreenConnection::OnLoadGameButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 96 of the 108
basic blocks of the original.
No set reaches the assertions at 0x5FCA8A, 0x5FCAB2, 0x5FCB1A, 0x5FCB80,
0x5FCE8B. No set reaches 0x5FCAC7, 0x5FCB2F, 0x5FCE67, 0x5FCF06.
"""
import world

CASE = world.case(0x5FCA00, 1397, 'CScreenConnection', 'CScreenConnection::OnLoadGameButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 6},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 189},
    'draw-7': {'seed': 3, 'set': {'InitializeSettings#0.ret': 7090}},
    'draw-8': {'seed': 3, 'set': {
        'CBaldurChitin->GetIniFileName#1.ret': 2,
        'this.m_nProtocol': 3,
        'HostNewSession#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
