"""0x66C790 CScreenSpellbook::MemorizeSpell, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 36 of the 55
basic blocks of the original.
The button keeps to 0..7 and the class tab to 0..6, the sizes of the arrays.
"""
import world

CASE = world.case(0x66C790, 864, 'CScreenSpellbook', 'CScreenSpellbook::MemorizeSpell', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 394, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-1': {'seed': 74, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-2': {'seed': 2, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-3': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 2}},
    'draw-4': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
