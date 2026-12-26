"""0x5160E0 CMessageSetAreaType::Run -- apply m_areaType to the world.

Evidence docs/evidence/5160E0.md; read from the vanilla disassembly
(0x5160E0-0x5161D0).

Shape (c515F60's GetShare family, no-arg Run like c5158E0):
GetShare(m_targetId [+4], THREAD_ASYNCH, &pObject, INFINITE) through
g_pBaldurChitin -> m_pObjectGame -> m_cObjectArray (0x599A50), retrying
SHARED/DENIED; anything but SUCCESS exits with no writes and no release.
On a hit: area = *(obj + 0x12) (CGameObject::m_pArea -- the exe INLINES
GetArea); if area != 0 the exe stores WORD *(area+0x40) (CAreaFile
Header::m_areaType), then walks the visible area -- elem =
*(game + 0x37E2 + *(BYTE*)(game+0x37E0) * 4), i.e.
CInfGame::GetVisibleArea() 0x453040 -- and stores WORD *(elem+0x624)
(CGameArea::GetInfinity() 0x453080 -> CInfinity::m_areaType, 0x4CC +
0x158) and WORD *(elem+0x40) (m_header.m_areaType); finally
ReleaseShare 0x599E70 -- on SUCCESS only, null area included.

ours matches shape-for-shape (pArea->m_header.m_areaType,
GetVisibleArea()->GetInfinity()->m_areaType, GetVisibleArea()->
m_header.m_areaType).  The exe inlines all three accessor walks; ours
calls GetArea/GetVisibleArea/GetInfinity out-of-line, so those are
ours-only inline_ok stubs (shape-only divergence -- the three WORD
*writes* are compared on both sides).  m_visibleArea/m_gameAreas sit at
the same 0x37E0/0x37E2 in both images (CInfGame.h static_asserts), so
one game block serves both sides' walk.

Fixture: chitin seam of c515F60; one pobj blob with the area pointer
(or 0) at +0x12; area and elem blocks are body-WRITTEN (the WORD
stores) so they live on the preseeded heap and the stores join the
compared heap-diff stream.  Traps: area+0x40, elem+0x624 and elem+0x40
are all seeded with values != m_areaType -- a missed or mis-targeted
store goes RED.  No UtilAssert stub: Run must not assert on either
side (a stray assert aborts loudly).

MEASURED (build 07a844b68 re-measure at fixed HEAD, 2026-12-22): 4/4 EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c515F60 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_AREA_ORIG = 0x12       # CGameObject::m_pArea (exe, unaligned pack(2))
AREA_TYPE_ORIG = 0x40       # CAreaFileHeader::m_areaType (exe)
VIS_AREA_ORIG = 0x37E0      # CInfGame::m_visibleArea (exe BYTE index)
GAME_AREAS_ORIG = 0x37E2    # CInfGame::m_gameAreas (exe pointer array)
INF_TYPE_ORIG = 0x158       # CInfinity::m_areaType (exe)

CASE = {
    'name': 'CMessageSetAreaType::Run',
    'short': 'CMessageSetAreaType::Run',
    'exe': 0x5160E0,
    'ours': 'CMessageSetAreaType::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaType',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_areaType'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'getarea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
              'getvisarea_ours': ('map',
                                  '?GetVisibleArea@CInfGame@@QAEPAVCGameArea@@XZ'),
              'getinf_ours': ('map',
                              '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ')},
    'returns': 'void',
}

# trap seeds: != every m_areaType in SETS, and distinct from each other
# so a mis-targeted store is identifiable in the diff.
TRAP_AREA = 0x1111
TRAP_INF = 0x2222
TRAP_HDR = 0x3333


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
        pobj_area = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        area_type = layout.our_offsets(
            pdb, 'CAreaFileHeader')['m_areaType'][0]
        inf_off = layout.our_offsets(pdb, 'CGameArea')['m_cInfinity'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        pobj_area, area_type = POBJ_AREA_ORIG, AREA_TYPE_ORIG
        vis_area, game_areas = VIS_AREA_ORIG, GAME_AREAS_ORIG
        inf_off = 0x4CC                     # exe: GetInfinity = &m_cInfinity
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)
    area = blk_alloc(0x80)                  # body-written -> preseeded below
    elem = blk_alloc(0x640)                 # body-written -> preseeded below
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', inp['sourceId']))
    m.set_this(ctx['off'][side]['m_areaType'],
               struct.pack('<H', inp['areaType']))
    # area/elem are written by the body: preseeded heap so the WORD
    # stores join the compared heap-diff stream (c5158E0's sw pattern).
    area = m.preseed_heap(0x80, b'', 0)
    elem = m.preseed_heap(0x640, b'', 0)
    # traps: all three targets start != m_areaType.
    m.uc.mem_write(area + area_type, struct.pack('<H', TRAP_AREA))
    m.uc.mem_write(elem + 0x624, struct.pack('<H', TRAP_INF))
    m.uc.mem_write(elem + area_type, struct.pack('<H', TRAP_HDR))
    # belt-and-braces: if ours ever inlines GetInfinity, the inline read
    # of m_cInfinity still lands on elem+0x4CC.
    m.uc.mem_write(elem + inf_off, struct.pack('<I', elem + inf_off))
    parea = area if inp['area'] else 0
    m.uc.mem_write(pobj + pobj_area, struct.pack('<I', parea))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + vis_area, struct.pack('<B', inp['idx']))
    m.uc.mem_write(game_side + game_areas + inp['idx'] * 4,
                   struct.pack('<I', elem))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': ({'writes': [(2, [pobj])], 'ret': 0}
                      if inp['hit'] else {'ret': 2}),
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp.get('retry'):
        gs['rets'] = [4, 5]              # SHARED then DENIED, then default
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    if side == 'ours':
        # exe inlines *(obj + 0x12); ours calls GetArea out-of-line.
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': parea}})
        # exe inlines the visible-area walk; ours calls GetVisibleArea
        # and GetInfinity out-of-line (same 0x37E0/0x37E2 game layout,
        # 0x4CC + 0x158 = 0x624 on both sides).
        m.add_stub({'name': 'CInfGame::GetVisibleArea', 'kind': 'code',
                    'addr': addrs['getvisarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': elem}})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['getinf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': elem + inf_off}})
    return m


SETS = {
    # hit first try, area != 0: three WORD stores + ReleaseShare.
    's1-hit': dict(targetId=0x1234, sourceId=0xAAAA, areaType=0x2A,
                   idx=1, hit=True, retry=False, area=True),
    # SHARED then DENIED at GetShare, then through; elem slot 2.
    's2-hit-retry': dict(targetId=-2, sourceId=0x7FFFFFFF, areaType=0xBEE,
                         idx=2, hit=True, retry=True, area=True),
    # GetShare miss: loop exits, no writes, no release.
    's3-miss': dict(targetId=0x99, sourceId=0xBEEF, areaType=0x2A,
                    idx=1, hit=False, retry=False, area=True),
    # hit but the object has no area: writes skipped, ReleaseShare stays.
    's4-area-null': dict(targetId=0x555, sourceId=0xD00D, areaType=0x2A,
                         idx=3, hit=True, retry=False, area=False),
}
