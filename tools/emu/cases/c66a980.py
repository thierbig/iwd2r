"""0x66A980 CScreenSpellbook::UpdateMainPanel, in a made-up world (tools/emu/world.py).

15 sets: 14 found by the search in that module, the last one by hand (task
260, the whole function read against ours: no difference). They reach 163 of
the 192 basic blocks of the original. The 29 unreached are 20 exe assert-failure
arms (call 0x780C00; 0x66A9B0 0x66A9C5 0x66AA99 0x66AAAE 0x66AAC2 0x66AAD7
0x66ABDF 0x66AC0C 0x66AC51 0x66AC64 0x66AD28 0x66AD3D 0x66AE27 0x66AE3C
0x66AF08 0x66AF1E 0x66AF38 0x66AF4E 0x66AF8E 0x66AF9B), unreachable in a
healthy world, 0x66AFB1 (what follows one of them when it returns) and 8
blocks of the CSpell helper that the exe inlines: 0x66B01C 0x66B038
0x66B049 0x66B04D 0x66B055 (a resource already held by the fresh object),
0x66B073 0x66B094 (an empty resref in the game's spell table: the world draws
that table, no set reaches it) and 0x66B1F4 (the dtor with a resource that is
not loading).

draw-14: the game has no such spell (CDimm::GetResObject returns NULL at
0x66B0B5): the helper takes 0x66B0B7 0x66B0D4 (pRes = NULL, resref = ""), no
Request, and Demand / GetGenericName / Release are still called on it.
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
    'draw-14': {'seed': 7, 'set': {'this.m_nClassIndex': 0, 'this.field_1654': 2, 'GetResObject#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
