"""0x5DA6E0 CScreenCharacter::UpdateSpecializationPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 72 of the 75
basic blocks of the original.
"""
import world

CASE = world.case(0x5DA6E0, 849, 'CScreenCharacter', 'CScreenCharacter::UpdateSpecializationPanel')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 23},
    'draw-2': {'seed': 406},
    'draw-3': {'seed': 508},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 406, 'set': {'IsValidAlignment#5.ret': 1, 'IsValidAlignment#7.ret': 1}},
    'draw-6': {'seed': 406, 'set': {
        'CUIControlButtonCharacterSpecializationSelection->SetText#2.ret': 4,
        'SetEnabled#7.ret': 0,
        'GetSpecialization#10.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
