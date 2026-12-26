"""0x63E2C0 CScreenLoad::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 25 of the 29
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63E2C0, 380, 'CScreenLoad', 'CScreenLoad::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 18},
    'draw-1': {'seed': 1, 'set': {'arg0': 1}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 1, 'set': {'arg0': 0}},
    'draw-5': {'seed': 1, 'set': {'arg0': 0, 'this.m_nCurrentGameSlot': 2}},
    'draw-6': {'seed': 18, 'set': {
        'DeleteSaveGame#0.ret': 15304,
        'this.m_dwErrorTextId': 15305,
        'DismissPopup#0.ret': 3,
    }},
    'draw-7': {'seed': 18, 'set': {
        'RefreshGameSlots#0.ret': 4294967295,
        'this.m_aGameSlots.items[0].m_sFileName': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
