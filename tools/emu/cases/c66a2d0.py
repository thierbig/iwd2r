"""0x66A2D0 CScreenSpellbook::UpdateFlash, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 20 of the 27
basic blocks of the original.
No set reaches 0x66A311, 0x66A317, 0x66A323, 0x66A39A, 0x66A3C3, 0x66A3C8.
"""
import world

CASE = world.case(0x66A2D0, 292, 'CScreenSpellbook', 'CScreenSpellbook::UpdateFlash')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_bFlash': 1,
        'this.m_pFlashMemorizeSourceSpell': 0,
        'this.m_pFlashCurrentSpell': 0,
    }},
    'draw-1': {'seed': 3, 'set': {'this.m_bFlash': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_bFlash': 1}},
    'draw-3': {'seed': 7, 'set': {'this.m_bFlash': 1}},
    'draw-4': {'seed': 10, 'set': {'this.m_bFlash': 1}},
    'draw-5': {'seed': 13, 'set': {'this.m_bFlash': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
