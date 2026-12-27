"""0x66E300 CUIControlScrollBarSpellbookKnownSpells::InvalidateItems, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
draw-3 plants chitin.m_pEngineSpellbook = 0 to fire the
pSpellbook-NULL assertion at 0x66E328 (id 0x103c push = __LINE__ 4156),
which plain draws never reach. The last miss 0x66E33D is the dead
add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66E300, 157, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::InvalidateItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
