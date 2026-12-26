"""0x516510 CMessageSetAreaExplored::Run -- set/clear the visible
area's explored bit.

Evidence docs/evidence/516510.md; read from the vanilla disassembly
(0x516510-0x5164B0's sibling shape).  NO asserts, NO GetShare: the exe
walks the visible area -- elem = *(game + 0x37E2 + *(BYTE*)
(game+0x37E0) * 4), i.e. CInfGame::GetVisibleArea() 0x453040 -- and if
elem == 0 returns; otherwise the BYTE at this+0xC (m_bExplored)
selects CVisibilityMap::SetAreaExplored 0x553740 : SetAreaUnexplored
0x5537A0 with ECX = elem + m_visibility (receiver, untouched here).

ours matches shape-for-shape (pArea = GetObjectGame()->GetVisibleArea();
m_bExplored ? m_visibility.SetAreaExplored() : SetAreaUnexplored()).
The exe inlines the chitin->game and visible-area walks; ours calls
GetVisibleArea out-of-line -- ours-only inline_ok stub.  The two
CVisibilityMap callees are stubbed on BOTH sides with the receiver
masked (arg_masks[0] = 0): which callee the branch selects is exactly
the compared fact; the callee bodies (bit twiddling in the visibility
map) are out of scope.

Fixture: chitin seam of c5160E0; elem plain-allocated (nothing
dereferences it -- both callees are stubs and the exe's ECX compute is
pure arithmetic).  The game_areas slot holds elem, or 0 in the
null-visible set (early return, no callee call).  No UtilAssert stub:
Run must not assert on either side.

MEASURED (build 93d58bbe3, 2026-12-22): 3/3 EQUAL.
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c5160E0 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
VIS_AREA_ORIG = 0x37E0      # CInfGame::m_visibleArea (exe BYTE index)
GAME_AREAS_ORIG = 0x37E2    # CInfGame::m_gameAreas (exe pointer array)

CASE = {
    'name': 'CMessageSetAreaExplored::Run',
    'short': 'CMessageSetAreaExplored::Run',
    'exe': 0x516510,
    'ours': 'CMessageSetAreaExplored::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaExplored',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bExplored'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'setexplore_orig': 0x553740,
              'setexplore_ours': ('map',
                                  '?SetAreaExplored@CVisibilityMap@@QAEXXZ'),
              'setunexplore_orig': 0x5537A0,
              'setunexplore_ours': ('map',
                                    '?SetAreaUnexplored@CVisibilityMap@@QAEXXZ'),
              'getvisarea_ours': ('map',
                                  '?GetVisibleArea@CInfGame@@QAEPAVCGameArea@@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        vis_area = layout.our_offsets(pdb, 'CInfGame')['m_visibleArea'][0]
        game_areas = layout.our_offsets(pdb, 'CInfGame')['m_gameAreas'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        vis_area, game_areas = VIS_AREA_ORIG, GAME_AREAS_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    elem = blk_alloc(0x640)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', inp['sourceId']))
    m.set_this(ctx['off'][side]['m_bExplored'],
               struct.pack('<B', inp['explored']))
    # visible area: game_areas[idx] = elem, or 0 for the null set.
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + vis_area, struct.pack('<B', inp['idx']))
    m.uc.mem_write(game_side + game_areas + inp['idx'] * 4,
                   struct.pack('<I', elem if inp['vis'] else 0))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # Both callees on BOTH sides; the receiver is masked -- which stub
    # the branch picks is the compared fact.
    m.add_stub({'name': 'CVisibilityMap::SetAreaExplored', 'kind': 'code',
                'addr': addrs['setexplore_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVisibilityMap::SetAreaUnexplored', 'kind': 'code',
                'addr': addrs['setunexplore_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the visible-area walk; ours calls GetVisibleArea
        # out-of-line (same 0x37E0/0x37E2 game layout on both sides).
        m.add_stub({'name': 'CInfGame::GetVisibleArea', 'kind': 'code',
                    'addr': addrs['getvisarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    # mirror the exe walk: slot holds elem, or 0.
                    'default': {'ret': elem if inp['vis'] else 0}})
    return m


SETS = {
    # m_bExplored = 1: SetAreaExplored once.
    's1-explore': dict(targetId=0x1234, sourceId=0xAAAA, explored=1,
                       idx=1, vis=True),
    # m_bExplored = 0: SetAreaUnexplored instead.
    's2-unexplore': dict(targetId=-2, sourceId=0x7FFFFFFF, explored=0,
                         idx=2, vis=True),
    # no visible area: early return, no callee call at all.
    's3-no-visible': dict(targetId=0x99, sourceId=0xBEEF, explored=1,
                          idx=3, vis=False),
}
