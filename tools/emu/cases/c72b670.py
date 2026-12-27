"""0x72B670 CGameSprite::ResolvePausedAction, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 29 of the 31
basic blocks of the original.

The two missed blocks are the pObject->m_marker.SetType(CMarker::ELLIPSE)
calls after CGameObjectArray::GetShare succeeds: draw-0 pins the
CGameSprite->GetObjectType#0 stub ret to 49 (TYPE_SPRITE, ds:0x84c507) so
the cmp against it passes and CMarker::SetType (0x7670D0) is reached on
both sides. Without that pin the same set runs the jne tail instead --
the flip proves the pin drives the branch.
"""
import world

CASE = world.case(0x72B670, 501, 'CGameSprite', 'CGameSprite::ResolvePausedAction', clean=True)

SETS = {
    'draw-0': {'seed': 36, 'set': {'Orderable#0.ret': 1,
                                   'CGameSprite->GetObjectType#0.ret': 49}},
    'draw-1': {'seed': 39},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 36},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 36, 'set': {'arg0.m_actionID': 27,
                                   'Orderable#0.ret': 1,
                                   'CGameSprite->GetObjectType#0.ret': 49}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
