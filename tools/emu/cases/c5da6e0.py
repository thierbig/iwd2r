"""0x5DA6E0 CScreenCharacter::UpdateSpecializationPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 73 of the 75
basic blocks of the original.

The two misses are the `add esp,0x10` dead tails that follow the two
noreturn UtilAssert calls: 0x5da727 after the line-3440 pPanel assert
(whose body 0x5da712 the panel-null set does reach, as EQUAL(assert))
and 0x5da995 after the line-3500 UTIL_ASSERT(FALSE) in the default
class arm (whose body 0x5da97f the default sets already reach).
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
    # GetPanel(6) returning NULL fires the line-3440 assert (0x5da712)
    # on both sides: the exe via its inline check + UtilAssert 0x780c00,
    # ours via UTIL_ASSERT(pPanel != NULL).
    'panel-null': {'seed': 6, 'set': {'this+0x30.GetPanel(0x6)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
