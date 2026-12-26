"""0x60AF60 CScreenCreateChar::ResetMemorizeDivineSpellsPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 67 of the 109
basic blocks of the original.
"""
import world

CASE = world.case(0x60AF60, 1709, 'CScreenCreateChar', 'CScreenCreateChar::ResetMemorizeDivineSpellsPanel', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 0, 'set': {'sub_7260B0#106.ret': 10}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
