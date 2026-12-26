"""0x66CAF0 CScreenSpellbook::UnmemorizeSpell, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 103 of the 145
basic blocks of the original.
The button keeps to 0..23 and the class tab to 0..6, the sizes of the arrays.
"""
import world

CASE = world.case(0x66CAF0, 2340, 'CScreenSpellbook', 'CScreenSpellbook::UnmemorizeSpell', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'arg1': 18,
        'this.m_nClassIndex': 4,
        'RemoveKnownSpell#0.ret': 2,
        'this.field_1488': 8,
    }},
    'draw-1': {'seed': 902, 'set': {'arg1': 15, 'this.m_nClassIndex': 3}},
    'draw-2': {'seed': 0, 'set': {'arg1': 5, 'this.m_nClassIndex': 1}},
    'draw-3': {'seed': 1, 'set': {'arg1': 18, 'this.m_nClassIndex': 4}},
    'draw-4': {'seed': 3, 'set': {'arg1': 0, 'this.m_nClassIndex': 3}},
    'draw-5': {'seed': 7, 'set': {'arg1': 6, 'this.m_nClassIndex': 0, 'this.field_1670': 0}},
    'draw-6': {'seed': 21, 'set': {'arg1': 13, 'this.m_nClassIndex': 1}},
    'draw-7': {'seed': 1, 'set': {'arg1': 18, 'this.m_nClassIndex': 4, 'RemoveKnownSpell#0.ret': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
