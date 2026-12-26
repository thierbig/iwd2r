"""0x60A920 CScreenCreateChar::ResetMemorizeArcaneSpellsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 63 of the 101
basic blocks of the original.
"""
import world

CASE = world.case(0x60A920, 1588, 'CScreenCreateChar', 'CScreenCreateChar::ResetMemorizeArcaneSpellsPanel', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4, 'set': {'sub_7260B0#54.ret': 0}},
    'draw-4': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
