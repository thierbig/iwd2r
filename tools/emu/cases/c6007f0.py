"""0x6007F0 CScreenConnection::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 24 of the 25
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6007F0, 259, 'CScreenConnection', 'CScreenConnection::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 5, 'set': {'arg0': 0, 'this.m_nErrorState': 9}},
    'draw-1': {'seed': 12, 'set': {'arg0': 0, 'this.m_nErrorState': 7}},
    'draw-2': {'seed': 12, 'set': {'arg0': 1, 'this.m_nErrorState': 7}},
    'draw-3': {'seed': 1, 'set': {'arg0': 2, 'this.m_nErrorState': 11}},
    'draw-4': {'seed': 5, 'set': {
        'arg0': 0,
        'this.m_nErrorState': 9,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-5': {'seed': 25, 'set': {'arg0': 0, 'this.m_nErrorState': 7}},
    'draw-6': {'seed': 19, 'set': {'arg0': 0, 'this.m_nErrorState': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
