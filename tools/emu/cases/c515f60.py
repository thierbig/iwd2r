"""0x515F60 CMessageSetAreaType::MarshalMessage(this, BYTE** pData,
DWORD* dwSize) -- __thiscall ret 8.

Evidence docs/evidence/515F60.md; read from the vanilla disassembly
(0x515F60-0x516080).

Shape (c515950's GetShare family, WORD wire):
GetShare(m_targetId [+4]) through g_pBaldurChitin -> m_pObjectGame ->
m_cObjectArray (0x599A50), retrying SHARED/DENIED; anything but SUCCESS
stores *dwSize = 0 and returns with no wire and no release.  On a hit:
area = *(obj + 0x12) (CGameObject::m_pArea -- the exe INLINES GetArea),
ReleaseShare 0x599E70, *dwSize = 2 (OVERWRITE), the STATICBUFFERSIZE
gate (UtilAssert 0x780C00, never fires -- 2 sits under the 0x4000 image
constant), and the wire: WORD [0] = *(WORD*)(area + 0x40)
(CAreaFileHeader::m_areaType -- ours' NOTE: the exe reads the TARGET'S
area type too, so ours' deliberate-deviation comment matches the exe and
stays).  The final *dwSize != 2 assert (0x516052) is dead both sides.

The exe reads the area pointer straight off +0x12 and the type straight
off +0x40 (inlined accessors); ours CALLS GetArea() out-of-line (an
ours-only stub rets the area block) and resolves m_pArea and
CAreaFileHeader::m_areaType live from the build's PDB in build().

Fixture: the chitin seam of c4f8470/c515950 (chitin pointer parked just
inside the game block, GetShare/ReleaseShare mask their receiver, each
side's own array address), one pobj blob with the area pointer at
+0x12, one area block with the type WORD at +0x40, *dwSize seeded
0xEEEEEEEE so the final value must be proven by a store.  Trap: this'
own m_areaType (+0xC) is seeded with a DIFFERENT value than the area's
-- if either side marshalled the message field instead of the target's
area header the wire would go RED.

MEASURED (build e3eaa558e, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c4f8470 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_AREA_ORIG = 0x12       # CGameObject::m_pArea (exe, unaligned pack(2))
AREA_TYPE_ORIG = 0x40       # CAreaFileHeader::m_areaType (exe)
WIRE_SIZE = 2

CASE = {
    'name': 'CMessageSetAreaType::MarshalMessage',
    'short': 'CMessageSetAreaType::Marshal',
    'exe': 0x515F60,
    'ours': 'CMessageSetAreaType::MarshalMessage',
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
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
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
        game_shift = GAME_ARRAY_ORIG - game_array
        pobj_area = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        area_type = layout.our_offsets(
            pdb, 'CAreaFileHeader')['m_areaType'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        pobj_area, area_type = POBJ_AREA_ORIG, AREA_TYPE_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    ppdata = blk_alloc(8 + WIRE_SIZE)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)
    area = blk_alloc(0x80)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 8 + WIRE_SIZE, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', inp['sourceId']))
    # trap: the message's OWN m_areaType differs from the target area's
    m.set_this(ctx['off'][side]['m_areaType'], struct.pack('<H', inp['areaType']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + pobj_area, struct.pack('<I', area))
    m.uc.mem_write(area + area_type, struct.pack('<H', inp['areaVal']))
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
        # exe inlines *(obj + 0x12); ours calls GetArea out-of-line
        # (inline_ok: shape-only divergence, the *write* to the wire is
        # compared on both sides)
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': area}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # hit first try: WORD wire from the TARGET area's header
    's1-hit': dict(targetId=0x1234, sourceId=0xAAAA, areaType=0x111,
                   areaVal=3, hit=True, retry=False),
    # SHARED then DENIED at GetShare, then through
    's2-hit-retry': dict(targetId=-2, sourceId=0x7FFFFFFF, areaType=0x222,
                         areaVal=0xFFFF, hit=True, retry=True),
    # GetShare miss: *dwSize = 0 early-out, no wire, no release
    's3-miss': dict(targetId=0x99, sourceId=0xBEEF, areaType=0x333,
                    areaVal=3, hit=False, retry=False),
}
