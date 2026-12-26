"""0x5D8570 CScreenCharacter::ResetExportPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 15 of the 23
basic blocks of the original.
No set reaches the assertions at 0x5D8586, 0x5D85AD, 0x5D8636.
"""
import world

CASE = world.case(0x5D8570, 271, 'CScreenCharacter', 'CScreenCharacter::ResetExportPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'UpdateCharacterList#0.ret': 3}},
    'draw-4': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'UpdateCharacterList#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
