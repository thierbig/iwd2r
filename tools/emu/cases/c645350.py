"""0x645350 CUIControlButtonMapAreaMap::SetActiveNotes, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 44 of the 47
basic blocks of the original.
No set reaches 0x6454B0, 0x6454ED, 0x6455FE.
"""
import world

CASE = world.case(0x645350, 700, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::SetActiveNotes')

SETS = {
    'draw-0': {'seed': 371, 'set': {'arg0': 1}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 570, 'set': {'arg0': 1}},
    'draw-4': {'seed': 3, 'set': {'this.field_7BE.count': 3}},
    'draw-5': {'seed': 3, 'set': {
        'CUIControlButtonMapNote->SetInactiveRender#0.ret': 4294967294,
        'this.field_7BE.count': 3,
        'CUIControlButtonMapNote->SetActive#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
