"""0x637580 CScreenJournal::ResetAnnotatePanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 46 of the 57
basic blocks of the original.
No set reaches the assertions at 0x637660, 0x63767C, 0x637698, 0x6376B4. No set
reaches 0x63784A (CUIControlButton::SetEnabled), 0x637852.
"""
import world

CASE = world.case(0x637580, 785, 'CScreenJournal', 'CScreenJournal::ResetAnnotatePanel')

SETS = {
    'draw-0': {'seed': 191},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 191, 'set': {
        'SetEnabled#1.ret': 1,
        'SetEnabled#2.ret': 11,
        'CUIControlButton->SetText#0.ret': 3,
    }},
    'draw-4': {'seed': 191, 'set': {'FetchString#3.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
