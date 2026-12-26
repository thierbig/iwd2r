"""0x60F430 CScreenCreateChar::UpdateMemorizeArcaneSpellsPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 60 of the 71
basic blocks of the original.
No set reaches the assertions at 0x60F4D3, 0x60F515, 0x60F544, 0x60F595. No set
reaches 0x60F6A9 (CDimm::ReleaseResObject), 0x60F7B3 (CDimm::ReleaseResObject).
"""
import world

CASE = world.case(0x60F430, 977, 'CScreenCreateChar', 'CScreenCreateChar::UpdateMemorizeArcaneSpellsPanel')

SETS = {
    'draw-0': {'seed': 765},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 18},
    'draw-6': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
