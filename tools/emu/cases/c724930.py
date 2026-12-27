"""0x724930 CGameSprite::AddKnownSpell, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 14 of the 18
basic blocks of the original. draw-7 pins the CGameSpriteSpellList::Add
stub to fail, taking the shared FALSE epilogue at 0x724A2F via the
jne at 0x724A0F. Still unreached: the dead `add esp,0x10` tails
0x724958/0x7249B9/0x7249E3 behind the noreturn UtilAsserts, and
0x7249CD whose `*arg3 >= 9` check the head assert at 0x72493C
(line 0x6550) already noreturn-asserted — unreachable.
"""
import world

CASE = world.case(0x724930, 262, 'CGameSprite', 'CGameSprite::AddKnownSpell')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 202},
    'draw-5': {'seed': 3, 'set': {'arg1.0x0': 1}},
    'draw-6': {'seed': 3, 'set': {'Add#0.ret': 1, 'this.m_spells[3].m_spellsByClass.m_nHighestLevel': 6}},
    # add-false: the spell-list Add stub fails; the jne at 0x724A0F takes
    # the shared FALSE epilogue 0x724A2F.
    'draw-7': {'seed': 3, 'set': {'Add#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
