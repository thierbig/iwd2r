"""0x66A400 CScreenSpellbook::DrawFlash, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
No set reaches 0x66A41F.
"""
import world

CASE = world.case(0x66A400, 307, 'CScreenSpellbook', 'CScreenSpellbook::DrawFlash')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0, 'set': {'this.m_pFlashCurrentSpell': 0}},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
