"""0x614AE0 CScreenCreateChar::ExportCharacter, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 51 of the 64
basic blocks of the original.
No set reaches the assertions at 0x614B13, 0x614D83. No set reaches 0x614BD2,
0x614C28, 0x614C42, 0x614C52, 0x614C61, 0x614C6F, 0x614D79.
"""
import world

CASE = world.case(0x614AE0, 797, 'CScreenCreateChar', 'CScreenCreateChar::ExportCharacter')

SETS = {
    'draw-0': {'seed': 177, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 267, 'set': {'this.m_pCharacters': 0}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 267, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'IsNameOnExportList#3.ret': 1}},
    'draw-5': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'IsNameOnExportList#3.ret': 1,
        'GetImportCharacters#0.ret.0x0': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
