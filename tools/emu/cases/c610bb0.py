"""0x610BB0 CScreenCreateChar::OnCharacterImportItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 30 of the 40
basic blocks of the original.
No set reaches the assertions at 0x610C36, 0x610C60, 0x610C87, 0x610CF3. No set
reaches 0x610BD6 (CGameObjectArray::GetDeny), 0x610D5C.
"""
import world

CASE = world.case(0x610BB0, 521, 'CScreenCreateChar', 'CScreenCreateChar::OnCharacterImportItemSelect')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
