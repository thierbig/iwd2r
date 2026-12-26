"""0x669830 CScreenSpellbook::sub_669830, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 97 of the 127
basic blocks of the original.
No set reaches the assertions at 0x669A83, 0x669AF8, 0x669B24, 0x669B56,
0x669B86, 0x669BC0, 0x669BF0, 0x669C25, 0x669C55, 0x669CAB, 0x669DD0, 0x669F6F.
No set reaches 0x669A7E, 0x669A9C
(CGameSpriteGroupedSpellList::GetSpellsAtLevel), 0x669AAC, 0x669D5C, 0x669EBD.
"""
import world

CASE = world.case(0x669830, 2003, 'CScreenSpellbook', 'CScreenSpellbook::sub_669830')

SETS = {
    'draw-0': {'seed': 447},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
