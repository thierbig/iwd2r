"""0x608DB0 CScreenCreateChar::ResetExportPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
The four missed blocks 0x608DD9, 0x608DFC, 0x608E25, 0x608E66 are the
dead `add esp,0x10` tails of the four UTIL_ASSERT blocks (lines 1777,
1780, 1782, 1790): the assert call 0x780C00 never returns, so the pop
tail is unreachable on either side (structural, not chased).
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
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'chars-nonnull': {'seed': 0, 'set': {'this.m_pCharacters': 1}},
    'edit-null': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'arg0.GetControl(0x7)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
