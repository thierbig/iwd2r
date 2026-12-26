"""0x5645A0 IcewindCGameEffectDominate::ApplyEffect, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 77 of the 90
basic blocks of the original. 564a18 is the static action guard (needs a prior run in the same process), 564889 the allocator NULL arm; 564813/56483c the sub_586CF0 FALSE arm, 5648b1 the EA_ENEMY pick, 564917-564936 the portrait arms - present but unsteered in this seed pool
"""
import world

CASE = world.case(0x5645A0, 1586, 'IcewindCGameEffectDominate', 'IcewindCGameEffectDominate::ApplyEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 820, 'set': {'GetCharacterPortraitNum#1.ret': 4294967295}},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 27},
    'draw-4': {'seed': 44},
    'draw-5': {'seed': 13},
    'draw-6': {'seed': 18},
    'draw-7': {'seed': 26},
    'draw-8': {'seed': 37},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
