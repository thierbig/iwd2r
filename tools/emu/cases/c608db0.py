"""0x608DB0 CScreenCreateChar::ResetExportPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 19
basic blocks of the original.
No set reaches the assertions at 0x608DC4, 0x608E51.
"""
import world

CASE = world.case(0x608DB0, 233, 'CScreenCreateChar', 'CScreenCreateChar::ResetExportPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 2}},
    'draw-4': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'GetImportCharacters#0.ret': 2,
        'UpdateHelp#0.ret': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
