"""0x66C790 CScreenSpellbook::MemorizeSpell, in a made-up world (tools/emu/world.py).

10 sets: the button keeps to 0..7 and the class tab to 0..6, the sizes of
the arrays; cls-assert fires the line-76 class-bound assert; four plain
draws wander the known-spell tail. They reach 37 of the 55 basic blocks.
The other 18: 66c7d3/66c82d/66ca01/66ca30 are dead tails after noreturn
asserts; 66c948/66c95d re-test the level bound the stubs cannot change;
66c817 needs GetRemainingSpellSlots > 0, which our build inlines (the
stubbed original draws it) and the inline computes <= 0 on planted fields;
66c9ec and the field_148C match tail (66ca37..66ca84) need a non-empty
real spell list behind GetSpellsAtLevel -- draws that get there DIFF on
the stub-vs-inline ret asymmetry, so they stay out.
"""
import world

CASE = world.case(0x66C790, 864, 'CScreenSpellbook', 'CScreenSpellbook::MemorizeSpell', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 394, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-1': {'seed': 74, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-2': {'seed': 2, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-3': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 2}},
    'draw-4': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 1}},
    'cls-assert': {'seed': 5, 'set': {'arg1': 0, 'this.m_nClassIndex': 7}},   # line 76 assert
    # the deeper tail needs a real non-empty spell list behind GetSpellsAtLevel;
    # plain draws that reach further than the keyed sets
    'seed-43': {'seed': 43, 'set': {}},
    'seed-77': {'seed': 77, 'set': {}},
    'seed-101': {'seed': 101, 'set': {}},
    'seed-143': {'seed': 143, 'set': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
