"""0x75EC50 CGameSprite::ChangeAnimation, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 40 of the 90
basic blocks of the original. 0x75ed4e-0x75ed66: inlined CResHelper::SetResRef CancelRequest guard needs a prior pRes; ChangeAnimation's CCreatureFile is fresh, pRes==NULL by construction (je 0x75ed48) so the exe cannot take it either. 0x75ef38-0x75ef4d: assert arm needs GetDeny success AND [sprite+0x50f0]==NULL.
"""
import world

CASE = world.case(0x75EC50, 1508, 'CGameSprite', 'CGameSprite::ChangeAnimation', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetDeny#0.ret': 65535}},
    'draw-1': {'seed': 7, 'set': {'GetDeny#0.ret': 14, 'FindKey#0.ret': 0}},
    'draw-2': {'seed': 0, 'set': {'GetDeny#0.ret': 65535, 'GetResObject#0.ret': 0}},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.ret': 65535}},
    'draw-4': {'seed': 3, 'set': {'GetDeny#0.ret': 1}},
    'draw-5': {'seed': 4, 'set': {'GetDeny#0.ret': 65535}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
