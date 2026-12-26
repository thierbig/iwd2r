"""0x66C0F0 CScreenSpellbook::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 40 of the 51
basic blocks of the original.
"""
import world

CASE = world.case(0x66C0F0, 622, 'CScreenSpellbook', 'CScreenSpellbook::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 12, 'set': {'this.m_nErrorState': 2}},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 156, 'set': {'this.m_nErrorState': 1}},
    'draw-3': {'seed': 14},
    'draw-4': {'seed': 156, 'set': {'this.m_nErrorState': 2}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 14, 'set': {'arg0': 0}},
    'draw-8': {'seed': 12, 'set': {'RestParty#0.ret': 2}},
    'draw-9': {'seed': 12, 'set': {'RestParty#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
