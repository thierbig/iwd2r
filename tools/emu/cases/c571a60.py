"""0x571A60 CProjectileCircleOfDeath::sub_571A60() -- the Circle of
Death level budget: share the source, ask its type, either read its
sorcerer/wizard level sum or use the flat 11, release the share, then
add rand()%4 + 1 that many times.

exe end 0x571b28 (listing, this window): mov eax,[0x8cf6dc];
mov eax,[eax+0x1c54] -- chitin -> m_pObjectGame INLINED; objarray
INLINED as game+0x372c (lea ecx,[eax+0x372c]); GetShare 0x599a50
push order (id, flags=[0x851873], &pSource, -1) with SUCCESS compared
against byte 0x85186c; failure -> UtilAssert 0x780c00 (file 0x8af2c0,
line 0x18b) then FALLS THROUGH and reads the uninit pSource; then
pSource vcall [vt+4] GetObjectType, BYTE compared to [0x84c507]
(TYPE_SPRITE == 0x31); sprite: lea ecx,[eax+0x920] (derived stats
EMBEDDED) call 0x4478c0 SumSorcererWizardLevels, movzx di,al;
non-sprite: edi=0xb.  ReleaseShare 0x599e70 (id, flags, -1).  Budget
loop: rand 0x7e8160, and eax,0x80000003 with the negative-modulo
fixup (undriven: rand's high bit never sets), lea esi,[esi+eax+1],
dec edi / jne -- eax held SUM, edi held COUNT.
ours src/CProjectileArea.cpp:879; compiled (this run) -- same chain
through REAL accessor calls where the exe inlined them: GetObjectGame
/ GetObjectArray leaves run unwatched on both images' own offsets,
reconciled by the c405f60 game_pad plant so the GetShare/ReleaseShare
`this` is the SAME absolute game+0x372c; m_sourceId exe +0x72 vs ours
+0x74 (CProjectile::m_sourceId, ours resolved live from the build
PDB); GetDerivedStats ours 0x5c43c0 = lea eax,[ecx+0x920]; ret --
byte-identical to the exe's inline +0x920, so SumSorcererWizardLevels'
`this` compares equal with NO padding; levels movzx esi,al vs exe's
movzx di,al + movsx eax,di (a BYTE's movzx-to-16 is always < 0x8000,
so the exe's sign extension is dead -- both sides see 0..255);
budget loop identical and/carry idiom (ours counts edi UP from 0,
exe counts edi DOWN from n -- same sum, different live registers).

Stubbed (identical contract both sides):
  CGameObjectArray::GetShare -- exe 0x599a50 / ours map, thiscall
    nargs 4 pop 16, masks [None,None,0xff,0,None] (&pSource slot
    masked: the frame scratch addresses differ per image; the stub's
    WRITE of pSource lands at the real slot either way), default
    {writes: [(2,[pSource])], ret: 0}.
  CGameObjectArray::ReleaseShare -- exe 0x599e70 / ours map, nargs 3
    pop 12, masks [None,0xff,None], default {ret: 0}.
  vstub GetObjectType at STUB_PAGE+0x1a0 -- both images plant a
    synthetic sprite vtable whose slot +4 holds the vstub, so the
    [vt+4] vcall lands on it; ret is the per-set type byte.
  CDerivedStats::SumSorcererWizardLevels -- exe 0x4478c0 / ours map,
    thiscall nargs 0 pop 0, `this` compared (pSource+0x920), default
    {ret: levels}.
  rand -- exe 0x7e8160 (static CRT) / ours map ?iwd2r_rand@@YAHXZ,
    cdecl nargs 0, default {ret: 0} plus per-set rets lists sized to
    the level count: real rand values drive the %4 accumulation.

Layout: field_mapped False -- the only member read is m_sourceId,
planted per-side (exe 0x72 / ours PDB).  Globals: SUCCESS 0 and
THREAD_ASYNCH 4 planted at exe 0x85186c/0x851873 and ours' named
static-const symbols (the 0xC548E8-class literals rot -- c405f60
fix 2); TYPE_SPRITE 0x31 planted at exe 0x84c507 and ours
?TYPE_SPRITE@CGameObject@@2EB, with the vstub returning exactly 0x31
for the sprite arm.

Arms: 'sprite-1' (one rand), 'sprite-8' (eight rands, full 0x7fff/0
range through the %4 accumulator), 'nonsprite-11' (vstub returns
TYPE_SPRITE+1 -> flat 11, SumSorcererWizardLevels NEVER in the call
list -- the reach claim this set pins), 'sprite-zero' (levels 0 ->
jle, return 0, zero rand calls), 'id-neg' (0x80000001 passes through
as the compared GetShare/ReleaseShare id).

Undriven, by design: the GetShare-failure arm (exe UtilAssert then a
read of the uninit pSource; ours UTIL_ASSERT(FALSE) then returns 0 --
the documented NOTE in src/CProjectileArea.cpp:887 makes the two
sides diverge by design, so driving it would only re-measure the
documented divergence), and the rand>=0x80000000 modulo fixup (no
real rand value sets the high bit).

Precedents: c405f60 (the closest case: same game seam, same
GetShare/ReleaseShare-family stub shapes, same named-constant
planting), c5705d0 (chitin global seam), c529ce0 (state-lane
framing).

Expected verdict: EQUAL per set -- LONG return (the budget) compared,
no writes anywhere (the only memory the body touches is the stubbed
calls' business), and the call lists are identical: GetShare,
[GetObjectType vstub], [SumSorcererWizardLevels], ReleaseShare, then
n rands.  ours' accessor leaves and GetDerivedStats run for real and
are unwatched -- no one-sided stubs needed.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileCircleOfDeath::sub_571A60',
    'short': 'CoD-LevelBudget',
    'exe': 0x571A60,
    'ours': 'CProjectileCircleOfDeath::sub_571A60',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEH'
                    'EPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ss_orig': 0x4478C0,
        'ss_ours': ('map', '?SumSorcererWizardLevels@CDerivedStats@@QAEEXZ'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'typ_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
    },
    'returns': 'u32',  # LONG budget
}

EXE_SRCID_OFF = 0x72       # CProjectile::m_sourceId, exe listing
EXE_GAME_IN_CHITIN = 0x1C54  # CBaldurChitin::m_pObjectGame
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray (embedded)
EXE_DSTATS_OFF = 0x920     # CGameSprite::m_derivedStats (embedded)
EXE_SUCCESS = 0x85186C
EXE_TA = 0x851873
EXE_TYPE_SPRITE = 0x84C507
TYPE_SPRITE = 0x31         # the exe's byte, planted both sides
OTV = None                 # set at import below


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    otv = STUB_PAGE + 0x1A0

    this = blk_alloc(0x100)
    psrc = blk_alloc(0x1000)
    sprvt = blk_alloc(0x10)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image seams (exe frozen from the listing; ours live from the
    # build PDB -- c405f60/c509730 discipline).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        srcid = (layout.our_offsets(pdb, 'CProjectile')
                 ['m_sourceId'][0])
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        suc = addrs['suc_ours']
        ta = addrs['ta_ours']
        typ = addrs['typ_ours']
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        srcid = EXE_SRCID_OFF
        game_in_chitin = EXE_GAME_IN_CHITIN
        array_off, game_pad = EXE_ARRAY_OFF, 0
        suc, ta, typ = EXE_SUCCESS, EXE_TA, EXE_TYPE_SPRITE

    # Source fixture: id at its per-image offset, synthetic sprite
    # vtable whose slot +4 is the GetObjectType vstub, derived-stats
    # anchor at +0x920 (identical offset both sides) so the compared
    # SumSorcererWizardLevels `this` needs no padding.
    m.uc.mem_write(this + srcid, struct.pack('<I', inp['id'] & 0xFFFFFFFF))
    m.uc.mem_write(sprvt + 4, struct.pack('<I', otv))
    m.uc.mem_write(psrc, struct.pack('<I', sprvt))
    m.uc.mem_write(psrc + EXE_DSTATS_OFF, struct.pack('<I', psrc))

    # Game seam: plant m_pObjectGame so ours' real accessor pair
    # computes game+0x372c, the exe's inlined objarray address.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))

    # Named constants (exe frozen, ours map-resolved addresses).
    m.uc.mem_write(suc, bytes([0]))          # SUCCESS
    m.uc.mem_write(ta, bytes([4]))           # THREAD_ASYNCH
    m.uc.mem_write(typ, bytes([TYPE_SPRITE]))

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': {'writes': [(2, [psrc])], 'ret': 0}})

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': otv, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp['type'] & 0xFF}})

    m.add_stub({'name': 'CDerivedStats::SumSorcererWizardLevels',
                'kind': 'code', 'addr': addrs['ss_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp['levels'] & 0xFF}})

    rnd = {'name': 'rand', 'kind': 'code', 'addr': addrs['rand_' + side],
           'conv': 'cdecl', 'nargs': 0, 'pop': 0,
           'default': {'ret': 0}}
    if inp['rets']:
        rnd['rets'] = list(inp['rets'])
    m.add_stub(rnd)

    return m


W = dict(id=0x1234, type=TYPE_SPRITE, levels=1, rets=[])

SETS = {
    # One level: GetShare, vcall, SumSorcerer, ReleaseShare, one rand.
    # rand 7 -> 7%4+1 == 4.
    'sprite-1': dict(W, levels=1, rets=[7]),
    # Eight levels, rands spanning the real range: 0x7fff,0,3,1,2,0x40,7,5
    # -> budget 4+1+4+2+3+1+4+2 == 21.
    'sprite-8': dict(W, levels=8,
                     rets=[0x7FFF, 0, 3, 1, 2, 0x40, 7, 5]),
    # Non-sprite source: flat 11 levels, SumSorcererWizardLevels must
    # NOT be in either call list; eleven rands.
    'nonsprite-11': dict(W, type=TYPE_SPRITE + 1, levels=11,
                         rets=[0, 3, 2, 1, 0x7FFF, 7, 6, 5, 4, 3, 9]),
    # Level sum 0: jle straight to the 0 return, zero rand calls.
    'sprite-zero': dict(W, levels=0),
    # BYTE 0x90 level sum: both sides see +144 (exe's movsx after the
    # movzx-to-16 is dead for a byte) -- 144 rands, default ret 0, so
    # budget == 144 (every term rand%4+1 == 1).
    'sprite-144': dict(W, levels=0x90),
    # Negative id passes through as the compared GetShare/ReleaseShare
    # first argument on both sides.
    'id-neg': dict(W, id=0x80000001, levels=2, rets=[0, 2]),
}
