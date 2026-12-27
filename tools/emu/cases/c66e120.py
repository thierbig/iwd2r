"""0x66E120 CUIControlScrollBarSpellbookKnownSpells::OnScrollDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 6 of the 7
basic blocks of the original.
draw-4 plants chitin.m_pEngineSpellbook = 0 to fire the
pSpellbook-NULL assertion at 0x66E134 (id 0xfb5, __LINE__ 4021),
which plain draws never reach. The last miss 0x66E149 is the dead
add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66E120, 106, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
