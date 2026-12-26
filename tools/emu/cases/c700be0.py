"""0x700BE0 CGameSprite::OnLightningStrike, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 33 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x700BE0, 818, 'CGameSprite', 'CGameSprite::OnLightningStrike', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 857},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
