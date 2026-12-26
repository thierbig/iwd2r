"""0x600600 CScreenConnection::ResetImportPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 20
basic blocks of the original.
No set reaches the assertion at 0x600635.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1, draw-2, draw-3
differ.
"""
import world

CASE = world.case(0x600600, 364, 'CScreenConnection', 'CScreenConnection::ResetImportPanel')

SETS = {
    'draw-0': {'seed': 2, 'set': {'FindFirstFileA#0': 4294967295, 'FindFirstFileA#3': 4294967295}},
    'draw-1': {'seed': 0, 'set': {'FindFirstFileA#0': 5, 'FindFirstFileA#3': 5}},
    'draw-2': {'seed': 13, 'set': {'FindFirstFileA#0': 4294967295, 'FindFirstFileA#3': 4294967295}},
    'draw-3': {'seed': 15, 'set': {'FindFirstFileA#0': 4294967295, 'FindFirstFileA#3': 4294967295}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
