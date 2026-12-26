"""0x612800 CScreenCreateChar::UpdateCharacterAppearance, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
No set reaches 0x61281D (CGameObjectArray::GetShare).
"""
import world

CASE = world.case(0x612800, 293, 'CScreenCreateChar', 'CScreenCreateChar::UpdateCharacterAppearance')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {
        'EquipAll#0.ret': 2,
        'CGameAnimationType->SetSequence#0.ret': 1,
        'SetAnimationType#0.ret': 0,
    }},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
