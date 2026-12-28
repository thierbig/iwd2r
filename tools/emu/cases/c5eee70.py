"""0x5EEE70 CUIControlTextDisplayCharacterPortraits::OnItemSelected, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 9 of the 11
basic blocks of the original.
'chitin-null' plants m_pEngineCharacter = 0 and fires the line-15169
assertion body 0x5eee83.  The two misses are dead tails behind the
noreturn UtilAssert 0x780c00: 0x5eee98 (add esp,0x10 after the
pCharacter assert) and 0x5eeebc (add esp,0x10 + ret after the
default-arm assert 0x5eeeb7; the default push block itself is
reached via draw-2).
"""
import world

CASE = world.case(0x5EEE70, 118, 'CUIControlTextDisplayCharacterPortraits', 'CUIControlTextDisplayCharacterPortraits::OnItemSelected')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
    'chitin-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
