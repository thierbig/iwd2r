"""0x60B610 CScreenCreateChar::ResetMemorizeDomainSpellsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 50 of the 66
basic blocks of the original.
No set reaches the assertions at 0x60B6D3, 0x60B718, 0x60B896, 0x60B8B2,
0x60B8EB, 0x60B907, 0x60B981.
"""
import world

CASE = world.case(0x60B610, 1056, 'CScreenCreateChar', 'CScreenCreateChar::ResetMemorizeDomainSpellsPanel')

SETS = {
    'draw-0': {'seed': 241},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 241, 'set': {
        'GetSpellsAtLevel#22.ret.m_List.items.0x0': 3,
        'GetSpellsAtLevel#9.ret.m_List.items.0x0': 0,
    }},
    'draw-4': {'seed': 241, 'set': {'Remove#3.ret': 27, 'GetSpellsAtLevel#4.ret.m_List.count': 0}},
    # Fire the button loop's UTIL_ASSERT(pButton != NULL) (exe 0x60B981,
    # guard cmp edi,ebx / jne 0x60b999 after pPanel->GetControl).
    'button-null': {'seed': 241, 'set': {'GetControl#6.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
