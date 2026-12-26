"""0x5161D0 CMessageSetAreaRestEncounter::MarshalMessage(this, BYTE**
pData, DWORD* dwSize) -- __thiscall ret 8.

Evidence docs/evidence/5161D0.md; read from the vanilla disassembly
(0x5161D0-0x516300).

Shape (c515F60's GetShare family, two-WORD wire):
GetShare(m_targetId [+4]) through g_pBaldurChitin -> m_pObjectGame ->
m_cObjectArray (0x599A50), retrying SHARED/DENIED; anything but SUCCESS
stores *dwSize = 0 and returns with no wire and no release.  On a hit:
area = *(obj + 0x12) (CGameObject::m_pArea -- the exe INLINES GetArea),
ReleaseShare 0x599E70, *dwSize = 4 (OVERWRITE), the STATICBUFFERSIZE
gate (UtilAssert 0x7bcf, never fires -- 4 sits under the 0x4000 image
constant), and the wire: WORD [0] = *(WORD*)(area + 0x194) and WORD [2]
= *(WORD*)(area + 0x196) (CAreaFileRestEncounter::m_probDay/m_probNight
-- CGameArea m_headerRestEncounter 0xEC + 0xA8/0xAA; ours' NOTEs: the
exe reads the TARGET'S area fields too, so ours' deliberate-deviation
comments match the exe and stay).  The final *dwSize != 4 assert
(0x7bd8) is dead both sides.

The exe reads the area pointer straight off +0x12 and the rest-
encounter header straight off +0x194/+0x196 (inlined accessors); ours
CALLS GetArea() and GetHeaderRestEncounter() out-of-line (ours-only
inline_ok stubs ret the area / area+0xEC blocks) and resolves m_pArea,
m_headerRestEncounter and the two prob fields live from the build's PDB
in build().

Fixture: the chitin seam of c515F60 (chitin pointer parked just inside
the game block, GetShare/ReleaseShare mask their receiver, each side's
own array address), one pobj blob with the area pointer at +0x12, one
area block with the prob WORDs at +0x194/+0x196, *dwSize seeded
0xEEEEEEEE so the final value must be proven by a store.  Traps: this'
own m_probDay/m_probNight (+0xC/+0xE) are seeded with DIFFERENT values
than the area's -- if either side marshalled the message fields instead
of the target's rest-encounter header the wire would go RED.

MEASURED (build 61f945c61, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c515F60 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_AREA_ORIG = 0x12       # CGameObject::m_pArea (exe, unaligned pack(2))
REST_ENC_ORIG = 0xEC        # CGameArea::m_headerRestEncounter (exe)
PROB_DAY_ORIG = 0xA8        # CAreaFileRestEncounter::m_probDay (exe)
PROB_NIGHT_ORIG = 0xAA      # CAreaFileRestEncounter::m_probNight (exe)
WIRE_SIZE = 4

CASE = {
    'name': 'CMessageSetAreaRestEncounter::MarshalMessage',
    'short': 'CMessageSetAreaRestEncounter::Marshal',
    'exe': 0x5161D0,
    'ours': 'CMessageSetAreaRestEncounter::MarshalMessage',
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
                              'QAEPAVCAreaFileRestEncounter@@XZ'),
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
    # traps: the message's OWN prob fields differ from the target area's
    m.set_this(ctx['off'][side]['m_probDay'],
               struct.pack('<H', inp['dayTrap']))
    m.set_this(ctx['off'][side]['m_probNight'],
               struct.pack('<H', inp['nightTrap']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + pobj_area, struct.pack('<I', area))
    m.uc.mem_write(area + hre_off + prob_day,
                   struct.pack('<H', inp['dayVal']))
    m.uc.mem_write(area + hre_off + prob_night,
                   struct.pack('<H', inp['nightVal']))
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
        # exe inlines *(obj + 0x12) and the +0x194/+0x196 loads; ours
        # calls GetArea / GetHeaderRestEncounter out-of-line (inline_ok:
        # shape-only divergence, the *writes* to the wire are compared
        # on both sides)
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetHeaderRestEncounter',
                    'kind': 'code', 'addr': addrs['gethre_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': area + hre_off}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # hit first try: two-WORD wire from the TARGET area's rest-encounter
    # header.
    's1-hit': dict(targetId=0x1234, sourceId=0xAAAA, dayVal=3, nightVal=9,
                   dayTrap=0x111, nightTrap=0x222, hit=True, retry=False),
    # SHARED then DENIED at GetShare, then through.
    's2-hit-retry': dict(targetId=-2, sourceId=0x7FFFFFFF, dayVal=0xFFFF,
                         nightVal=0x8000, dayTrap=0x111, nightTrap=0x222,
                         hit=True, retry=True),
    # GetShare miss: *dwSize = 0 early-out, no wire, no release.
    's3-miss': dict(targetId=0x99, sourceId=0xBEEF, dayVal=3, nightVal=9,
                    dayTrap=0x111, nightTrap=0x222, hit=False, retry=False),
}
