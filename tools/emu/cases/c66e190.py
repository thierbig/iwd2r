"""0x66E190 CUIControlScrollBarSpellbookKnownSpells::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 6 of the 7
basic blocks of the original.  draw-4 plants chitin.m_pEngineSpellbook
= 0 to fire the pSpellbook-NULL assertion at 0x66E1A3 (id 0xfcc,
__LINE__ 4044), which plain draws never reach.  The last miss 0x66E1B8
is the dead add-esp,0x10 tail behind the noreturn UtilAssert 0x780C00.
The exe's and eax,0xffff at 0x66E1CF sits after the min (cmp 8 / jb),
whose result is always < 8, so it is a provable no-op -- unlike
OnPageDown/OnScroll, where the mask wraps a value that can overflow.
"""
import world

CASE = world.case(0x66E190, 99, 'CUIControlScrollBarSpellbookKnownSpells', 'CUIControlScrollBarSpellbookKnownSpells::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4, 'set': {'chitin.m_pEngineSpellbook': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
