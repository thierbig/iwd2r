"""0x516370 CMessageSetAreaRestEncounter::Run -- push m_probDay/m_probNight
into the target area's rest-encounter header.

Evidence docs/evidence/516370.md; read from the vanilla disassembly
(0x516370-0x516420).

Shape (c5160E0's Run family, two WORD stores):
GetShare(m_targetId [+4], THREAD_ASYNCH, &pObject, INFINITE) through
g_pBaldurChitin -> m_pObjectGame -> m_cObjectArray (0x599A50), retrying
SHARED/DENIED; anything but SUCCESS exits with no writes and no release.
On a hit: area = *(obj + 0x12) (CGameObject::m_pArea -- the exe INLINES
GetArea); if area != 0 the exe stores WORD *(area+0x194) = m_probDay
[this+0xC] and WORD *(area+0x196) = m_probNight [this+0xE]
(CAreaFileRestEncounter::m_probDay/m_probNight -- CGameArea
m_headerRestEncounter 0xEC + 0xA8/0xAA); finally ReleaseShare 0x599E70
-- on SUCCESS only, null area included.

ours matches shape-for-shape (pArea->GetHeaderRestEncounter()->m_probDay
= m_probDay, ...m_probNight = m_probNight).  The exe inlines both
accessor walks; ours calls GetArea/GetHeaderRestEncounter out-of-line,
so those are ours-only inline_ok stubs (shape-only divergence -- the
two WORD *writes* are compared on both sides).

Fixture: the chitin seam of c5160E0; one pobj blob with the area pointer
(or 0) at +0x12; the area block is body-WRITTEN (the two WORD stores) so
it lives on the preseeded heap and the stores join the compared
heap-diff stream.  Traps: area+0x194/+0x196 are seeded with values !=
m_probDay/m_probNight -- a missed or mis-targeted store goes RED.  No
UtilAssert stub: Run must not assert on either side (a stray assert
aborts loudly).

MEASURED (build 61f945c61, 2026-12-22): 4/4 EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c5160E0 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_AREA_ORIG = 0x12       # CGameObject::m_pArea (exe, unaligned pack(2))
REST_ENC_ORIG = 0xEC        # CGameArea::m_headerRestEncounter (exe)
PROB_DAY_ORIG = 0xA8        # CAreaFileRestEncounter::m_probDay (exe)
PROB_NIGHT_ORIG = 0xAA      # CAreaFileRestEncounter::m_probNight (exe)

CASE = {
    'name': 'CMessageSetAreaRestEncounter::Run',
    'short': 'CMessageSetAreaRestEncounter::Run',
    'exe': 0x516370,
    'ours': 'CMessageSetAreaRestEncounter::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAreaRestEncounter',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_probDay', 'm_probNight'),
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
              'gethre_ours': ('map',
                              '?GetHeaderRestEncounter@CGameArea@@'
                              'QAEPAVCAreaFileRestEncounter@@XZ')},
    'returns': 'void',
}

# trap seeds: != every prob value in SETS, and distinct from each other
# so a mis-targeted store is identifiable in the diff.
TRAP_DAY = 0x1111
TRAP_NIGHT = 0x2222


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
        pobj_area = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        hre_off = layout.our_offsets(
            pdb, 'CGameArea')['m_headerRestEncounter'][0]
        prob_day = layout.our_offsets(
            pdb, 'CAreaFileRestEncounter')['m_probDay'][0]
        prob_night = layout.our_offsets(
            pdb, 'CAreaFileRestEncounter')['m_probNight'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        pobj_area = POBJ_AREA_ORIG
        hre_off, prob_day, prob_night = (REST_ENC_ORIG, PROB_DAY_ORIG,
                                         PROB_NIGHT_ORIG)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)
    area = blk_alloc(0x80)                  # body-written -> preseeded below
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', inp['sourceId']))
    m.set_this(ctx['off'][side]['m_probDay'],
               struct.pack('<H', inp['dayVal']))
    m.set_this(ctx['off'][side]['m_probNight'],
               struct.pack('<H', inp['nightVal']))
    # area is written by the body: preseeded heap so the WORD stores join
    # the compared heap-diff stream (c5160E0's area pattern).
    area = m.preseed_heap(0x80, b'', 0)
    # traps: both targets start != the message's own values.
    m.uc.mem_write(area + hre_off + prob_day,
                   struct.pack('<H', TRAP_DAY))
    m.uc.mem_write(area + hre_off + prob_night,
                   struct.pack('<H', TRAP_NIGHT))
    parea = area if inp['area'] else 0
    m.uc.mem_write(pobj + pobj_area, struct.pack('<I', parea))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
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
        # exe inlines *(obj + 0x12) and the +0x194/+0x196 stores; ours
        # calls GetArea / GetHeaderRestEncounter out-of-line (inline_ok:
        # shape-only divergence, the *writes* are compared on both sides)
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': parea}})
        m.add_stub({'name': 'CGameArea::GetHeaderRestEncounter',
                    'kind': 'code', 'addr': addrs['gethre_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': area + hre_off}})
    return m


SETS = {
    # hit first try, area != 0: two WORD stores + ReleaseShare.
    's1-hit': dict(targetId=0x1234, sourceId=0xAAAA, dayVal=0x2A,
                   nightVal=0x3B, hit=True, retry=False, area=True),
    # SHARED then DENIED at GetShare, then through.
    's2-hit-retry': dict(targetId=-2, sourceId=0x7FFFFFFF, dayVal=0xBEE,
                         nightVal=0xF00, hit=True, retry=True, area=True),
    # GetShare miss: loop exits, no writes, no release.
    's3-miss': dict(targetId=0x99, sourceId=0xBEEF, dayVal=0x2A,
                    nightVal=0x3B, hit=False, retry=False, area=True),
    # hit but the object has no area: writes skipped, ReleaseShare stays.
    's4-area-null': dict(targetId=0x555, sourceId=0xD00D, dayVal=0x2A,
                         nightVal=0x3B, hit=True, retry=False, area=False),
}
