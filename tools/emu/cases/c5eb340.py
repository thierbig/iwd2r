"""0x5EB340 CUIControlButtonCharacterClassSelection::CUIControlButtonCharacterClassSelection, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 22 of the 23
basic blocks of the original.
The inlined GetClass switch runs the arm for every class id 2..12:
'draw-8/9/11' and 'class-6'/'class-12' pin this.m_nID to the two arms
the search never drew (6 -> 0x5eb3dc, 12 -> 0x5eb410); out-of-range
ids reach the line-12808 assertion body 0x5eb44c.  The one miss is
0x5eb461, the add esp,0x10 tail just after the UtilAssert call
0x780c00: UtilAssert never returns, so no input reaches it.
"""
import world

CASE = world.case(0x5EB340, 434, 'CUIControlButtonCharacterClassSelection', 'CUIControlButtonCharacterClassSelection::CUIControlButtonCharacterClassSelection')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 23},
    'draw-6': {'seed': 25},
    'draw-7': {'seed': 398},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 5}},
    'draw-9': {'seed': 4, 'set': {'this.m_nID': 9}},
    'draw-10': {'seed': 14},
    'draw-11': {'seed': 0, 'set': {
        'CSound#0.ret': 4294967293,
        'CUIControlButton3State#0.ret': 1,
        'this.m_nID': 3,
    }},
    'class-6': {'seed': 4, 'set': {'this.m_nID': 6}},
    'class-12': {'seed': 4, 'set': {'this.m_nID': 12}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
