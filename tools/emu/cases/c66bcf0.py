"""0x66BCF0 CScreenSpellbook::ResetSpellInfoPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 30 of the 33
basic blocks of the original.
No set reaches 0x66BDD8 and 0x66BE53 (dead `add esp` behind the noreturn
UtilAssert). No set reaches 0x66BEB2 (CDimm::ReleaseResObject): the exe
inlines the CSpell release machinery here; ours keeps it out of line.
"""
import world

CASE = world.case(0x66BCF0, 492, 'CScreenSpellbook', 'CScreenSpellbook::ResetSpellInfoPanel')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 3, 'set': {'arg0.GetControl(0x3)': 0}, 'fix': {}},
    'draw-2': {'seed': 4, 'set': {'arg0.GetControl(0x2)': 0}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
