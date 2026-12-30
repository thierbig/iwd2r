"""0x47BFA0 CGameContainer::CGameContainer, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 81 of the 117
basic blocks of the original.  The audit sets below decide the doubts the
search could not see: AR6051 area check, the zero-rect synthesis (exe reads
the cell-size globals 0x84d6a0/0x84d6a1, image values 16/12, ours bakes
CPathSearch::GRID_SQUARE_SIZE{X,Y} = 16/12), the three collinear-drop arms,
the empty pick-point arm, a second items-loop round, the empty-resref delete
arm (exe compares against the empty string at 0x8c5cf8), and both
assert-113/114 trips.
"""
import world

CASE = world.case(0x47BFA0, 2190, 'CGameContainer', 'CGameContainer::CGameContainer', ours=('map', '??0CGameContainer@@QAE@PAVCGameArea@@PAVCAreaFileContainer@@PAVCAreaPoint@@GPAVCCreatureFileItem@@I@Z'))

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 3,
        'arg1.m_containerType': 5,
    }},
    'draw-2': {'seed': 3, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 4,
    }},
    'draw-3': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 0,
        'arg1.m_breakDifficulty': 1,
        'CGameAIBase#0.ret': 1,
        'arg1.m_pickPointStart': 1,
    }},
    # pArea->m_resRef == "AR6051" (static-init compare at 47c0ee..47c10e) and
    # the sub_480480 pass over m_lstItems after AddToArea.
    'ar6051': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 0,
        'arg0.m_resRef': b'AR6051',
    }},
    # containerType 4 with all four bounding-rect words zero -> the ctor
    # synthesizes a one-cell rect into *pContainerObject* from m_posX/m_posY
    # (47c14d..47c1c3, then the type-4 center math at 47c5b8).
    'rect-synth': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 1,
        'arg1.m_containerType': 4,
        'arg1.m_boundingRectLeft': 0,
        'arg1.m_boundingRectTop': 0,
        'arg1.m_boundingRectRight': 0,
        'arg1.m_boundingRectBottom': 0,
        'arg3': 100,
        'arg5': 100,
    }},
    # collinear-drop arms: all-x-equal triple (47c46b), all-y-equal (47c467),
    # equal slope through the *1000 idiv (47c463), plus the dropped counter.
    'poly-xeq': {'seed': 2, 'set': {
        'arg1.m_pickPointStart': 0,
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg3': 100,
        'arg5': 100,
        'arg2.0x0': 10 | (10 << 16),
        'arg2.0x4': 10 | (20 << 16),
        'arg2.0x8': 10 | (30 << 16),
        'arg2.0xc': 10 | (40 << 16),
        'arg2.0x10': 10 | (50 << 16),
        'arg2.0x14': 10 | (60 << 16),
        'arg2.0x18': 10 | (70 << 16),
        'arg2.0x1c': 10 | (80 << 16),
        'arg2.0x20': 10 | (90 << 16),
    }},
    'poly-yeq': {'seed': 2, 'set': {
        'arg1.m_pickPointStart': 0,
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg3': 100,
        'arg5': 100,
        'arg2.0x0': 10 | (40 << 16),
        'arg2.0x4': 20 | (40 << 16),
        'arg2.0x8': 30 | (40 << 16),
        'arg2.0xc': 40 | (40 << 16),
        'arg2.0x10': 50 | (40 << 16),
        'arg2.0x14': 60 | (40 << 16),
        'arg2.0x18': 70 | (40 << 16),
        'arg2.0x1c': 80 | (40 << 16),
        'arg2.0x20': 90 | (40 << 16),
    }},
    'poly-slope': {'seed': 2, 'set': {
        'arg1.m_pickPointStart': 0,
        'arg1.m_pickPointCount': 9,
        'arg1.m_itemCount': 1,
        'arg3': 100,
        'arg5': 100,
        'arg2.0x0': 0,
        'arg2.0x4': 10 | (10 << 16),
        'arg2.0x8': 20 | (20 << 16),
        'arg2.0xc': 30 | (30 << 16),
        'arg2.0x10': 40 | (40 << 16),
        'arg2.0x14': 50 | (50 << 16),
        'arg2.0x18': 60 | (60 << 16),
        'arg2.0x1c': 70 | (70 << 16),
        'arg2.0x20': 80 | (80 << 16),
    }},
    # pickPointCount 0 -> m_nPolygon == 0 -> m_pPolygon = NULL (47c4aa).
    'poly-none': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 0,
        'arg1.m_itemCount': 1,
        'arg3': 100,
        'arg5': 100,
    }},
    # m_itemCount 2 -> the items loop runs a second round (47c4d4 via jb).
    'items-2': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 2,
        'arg1.m_startingItem': 0,
        'arg3': 100,
        'arg5': 100,
    }},
    # item 0 with an all-zero m_itemId -> CResRef == "" (string 0x8c5cf8) ->
    # the delete arm 47c54a..47c557 instead of AddTail.
    'item-empty-resref': {'seed': 2, 'set': {
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 1,
        'arg1.m_startingItem': 0,
        'arg3': 100,
        'arg5': 100,
        'arg4.0x0': 0,
        'arg4.0x4': 0,
    }},
    # pickPointStart+pickPointCount > maxPts -> assert-113 (47c07c).
    'assert-113': {'seed': 2, 'set': {
        'arg1.m_pickPointStart': 0,
        'arg1.m_pickPointCount': 2,
        'arg1.m_itemCount': 1,
        'arg3': 1,
        'arg5': 100,
    }},
    # startingItem+itemCount > maxItems -> assert-114 (47c0ad).
    'assert-114': {'seed': 2, 'set': {
        'arg1.m_pickPointStart': 0,
        'arg1.m_pickPointCount': 1,
        'arg1.m_itemCount': 1,
        'arg3': 100,
        'arg5': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
