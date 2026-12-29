"""0x700BE0 CGameSprite::OnLightningStrike, in a made-up world (tools/emu/world.py).

5 sets; the search found the three draws, reaching 33 of the 36 basic
blocks; anim-51/anim-52 pin the armor item's GetAnimationType word
(high byte 51/52 = class armors) to drive the two switch arms that
raise nProb by 35/70 (exe 700c7f mov BYTE [esp+0x10],0x41 and
700c88 add BYTE [esp+0x10],0x46); 700e7c stays missed = failed-new arm.
"""
import world

CASE = world.case(0x700BE0, 818, 'CGameSprite', 'CGameSprite::OnLightningStrike', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 857},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'anim-51': {'seed': 857, 'set': {'GetAnimationType#0.ret': 13057}},  # 0x3301: low byte 1 != 87, high byte 51 -> nProb 30+35
    'anim-52': {'seed': 857, 'set': {'GetAnimationType#0.ret': 13313}},  # 0x3401: high byte 52 -> nProb 30+70
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
