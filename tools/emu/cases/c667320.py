"""0x667320 CUIControlButtonSinglePlayerViewCharacterDone::CUIControlButtonSinglePlayerViewCharacterDone, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 8
basic blocks of the original.
No set reaches the assertion at 0x667375.
"""
import world

CASE = world.case(0x667320, 175, 'CUIControlButtonSinglePlayerViewCharacterDone', 'CUIControlButtonSinglePlayerViewCharacterDone::CUIControlButtonSinglePlayerViewCharacterDone', real=('CBaldurEngine::FetchString',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
