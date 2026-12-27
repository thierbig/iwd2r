"""0x66DB60 CUIControlButtonSpellbookSpell::OnRButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.  draw-3 plants chitin.m_pEngineSpellbook
= 0 to fire the pSpellbook-NULL assertion at 0x66DB8B (id 0xe92,
__LINE__ 3730), which plain draws never reach.  The last miss 0x66DBA0
is the dead add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66DB60, 204, 'CUIControlButtonSpellbookSpell', 'CUIControlButtonSpellbookSpell::OnRButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
