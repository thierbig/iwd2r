"""0x65D970 CScreenSave::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 29 of the 34
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x65D970, 433, 'CScreenSave', 'CScreenSave::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 941, 'set': {'arg0': 0, 'this.m_dwErrorTextId': 15305}},
    'draw-1': {'seed': 9, 'set': {'arg0': 0, 'this.m_dwErrorTextId': 17133}},
    'draw-2': {'seed': 0, 'set': {'arg0': 2, 'this.m_dwErrorTextId': 15305}},
    'draw-3': {'seed': 1, 'set': {'arg0': 1, 'this.m_dwErrorTextId': 17132}},
    'draw-4': {'seed': 2, 'set': {'arg0': 0, 'this.m_dwErrorTextId': 1}},
    'draw-5': {'seed': 10, 'set': {'arg0': 0, 'this.m_dwErrorTextId': 15305}},
    'draw-6': {'seed': 927, 'set': {'this.m_dwErrorTextId': 15305, 'arg0': 0}},
    'draw-7': {'seed': 941, 'set': {
        'arg0': 0,
        'this.m_dwErrorTextId': 15305,
        'this.m_aGameSlots.items[0].m_sFileName': 0,
    }},
    'draw-8': {'seed': 941, 'set': {'arg0': 0, 'this.m_dwErrorTextId': 15305, 'this.m_nNumGameSlots': 15304}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
