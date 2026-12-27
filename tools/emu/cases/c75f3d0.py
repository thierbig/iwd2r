"""0x75F3D0 CGameSprite::sub_75F3D0, in a made-up world (tools/emu/world.py).

11 sets: the 8 the search found, plus three steered at branches the plain
draws never turn.  hide-marker/show-marker plant the creature's m_id (7) at
the head of the area's m_pObjectMarker.m_lstObjectIds (.count/.n0.data set
keys) so the marker's Find succeeds and RemoveObject reaches its RemoveAt --
0x75F462 hide, 0x75F68E show -- behind CAIObjectType::sub_40CCA0 returning a
real shared object, which the fixture already does.  show-visible pins
m_animationID to 0x4401 for the m_visibleTerrainTable GetNearestOpenSquare
branch (0x75F589 0x75F5A8 0x75F5B3 0x75F653).  The 14 blocks still unreached
are dead: 9 tails behind the noreturn UtilAssert of the two argument checks
(0x75F492 0x75F4A8 0x75F527 0x75F53D 0x75F578 0x75F5A5 0x75F60D 0x75F6D4
0x75F771) and 5 re-tests of m_animation, already proven nonzero by the
GetPersonalSpace call each path makes (0x75F562 0x75F58F 0x75F5F7 0x75F6BE
0x75F75B).  They reach 44 of the 58 basic blocks of the original.
"""
import world

CASE = world.case(0x75F3D0, 1062, 'CGameSprite', 'CGameSprite::sub_75F3D0', clean=True)

MARKER = 'this.m_pArea.m_pObjectMarker.m_lstObjectIds'

SETS = {
    'draw-0': {'seed': 24},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 817},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 30},
    'draw-7': {'seed': 11},
    'hide-marker': {'seed': 24, 'set': {'arg0': 1, 'this.m_baseStats.field_294': 0, 'this.m_id': 7,
                                        MARKER + '.count': 1, MARKER + '.n0.data': 7}},
    'show-marker': {'seed': 24, 'set': {'arg0': 0, 'this.m_id': 7,
                                        MARKER + '.count': 1, MARKER + '.n0.data': 7}},
    'show-visible': {'seed': 24, 'set': {'arg0': 0,
                                        'this.m_animation.m_animation.m_animationID': 0x4401}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
