"""0x608EA0 CScreenCreateChar::ResetImportPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 13
basic blocks of the original.
No set reaches the assertion at 0x608EB3.
"""
import world

CASE = world.case(0x608EA0, 168, 'CScreenCreateChar', 'CScreenCreateChar::ResetImportPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'UpdateCharacterList#0.ret': 3,
        'GetImportCharacters#0.ret': 1,
    }},
    'draw-4': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'UpdateHelp#0.ret': 1,
        'arg0.m_nID': 1,
        'GetImportCharacters#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
