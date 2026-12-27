"""0x66EB30 CUIControlButtonSpellbookPopupDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.  draw-3 plants chitin.m_pEngineSpellbook
= 0 to fire the pSpellbook-NULL assertion at 0x66EB40 (id 0x112e,
__LINE__ 4398), which plain draws never reach.  The last miss 0x66EB55
is the dead add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x66EB30, 51, 'CUIControlButtonSpellbookPopupDone', 'CUIControlButtonSpellbookPopupDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
