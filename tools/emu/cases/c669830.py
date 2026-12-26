"""0x669830 CScreenSpellbook::sub_669830, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 100 of the 127
basic blocks of the original.
No set reaches the assertions at 0x669A83, 0x669AF8, 0x669B24, 0x669B56,
0x669B86, 0x669BC0, 0x669BF0, 0x669C25, 0x669C55, 0x669CAB, 0x669DD0, 0x669F6F.
No set reaches 0x669D5C, 0x669EBD.
"""
import world

CASE = world.case(0x669830, 2003, 'CScreenSpellbook', 'CScreenSpellbook::sub_669830')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 38},
    'draw-4': {'seed': 29},
    'draw-5': {'seed': 39},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
