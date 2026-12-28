"""0x673740 CScreenStore::sub_673740, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 32
basic blocks of the original. No set reaches 0x673837 and 0x6738A1 (dead `add esp` behind the noreturn UtilAssert). No set reaches 0x673900 (CDimm::ReleaseResObject): the exe inlines the CSpell release machinery here; ours keeps it out of line.
"""
import world

CASE = world.case(0x673740, 490, 'CScreenStore', 'CScreenStore::sub_673740')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 3, 'set': {'arg0.GetControl(0x3)': 0}, 'fix': {}},
    'draw-2': {'seed': 4, 'set': {'arg0.GetControl(0x2)': 0}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
