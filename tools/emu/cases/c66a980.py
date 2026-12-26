"""0x66A980 CScreenSpellbook::UpdateMainPanel, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 161 of the 192
basic blocks of the original. Unreached: 0x66A9B0 0x66A9C5 0x66AA99
0x66AAAE 0x66AAC2 0x66AAD7 0x66ABDF 0x66AC0C 0x66AC51 0x66AC64 0x66AD28
0x66AD3D 0x66AE27 0x66AE3C -- all exe assert-failure arms (call 0x780C00),
unreachable in a healthy world.
"""
import world

CASE = world.case(0x66A980, 2624, 'CScreenSpellbook', 'CScreenSpellbook::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-1': {'seed': 4, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-2': {'seed': 22, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-3': {'seed': 0, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-4': {'seed': 5, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-5': {'seed': 19, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-6': {'seed': 11, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-7': {'seed': 1, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-8': {'seed': 9, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-9': {'seed': 17, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-10': {'seed': 5, 'set': {'this.m_nClassIndex': 7, 'this.field_1654': 2}},
    'draw-11': {'seed': 1, 'set': {
        'this.m_nClassIndex': 0,
        'this.field_1654': 2,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 1,
        'this.m_nSelectedCharacter': 1,
        'GetShare#0.ret': 4,
    }},
    'draw-12': {'seed': 13, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
    'draw-13': {'seed': 39, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
