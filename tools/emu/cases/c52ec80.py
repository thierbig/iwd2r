"""emu case 0x52EC80 CProjectileExplodingFlame::AIUpdate (ours 0x6d9110).

AIUpdate() drives the flame projectile every AI tick.  After the empty
CString local is constructed (exe 0x52eca0, BEFORE the time-stop gate),
the time-stop gate exits when the game's m_nTimeStop is non-zero and
m_nTimeStopCaster != m_id.  m_nState == 0 (flying): FrameAdvance on
m_animation, the arrival ellipse ((dy*dy*16)/9 + dx*dx vs (speed+1)^2
-- magic 0x38e38e39 is unsigned /9), then either OnArrival or the
target wheel: m_targetId == INVALID_INDEX -> UpdateBasedOnTargetPoint
(targetPos), otherwise GetShare(id) on the game's object array -- fail
-> RemoveSelf; shared area == m_pArea -> GetPos + ReleaseShare +
UpdateBasedOnTargetPoint(shared pos); mismatch -> RemoveSelf +
ReleaseShare.  Then the trail gate: byte m_trailTick incremented and
stored, spawn iff it became 1, and the spawn path resets it to 0
(0x52EE49) before the first allocation:
three chunks, each operator-new first (null -> skip the whole chunk),
then two rand draws, then the trail ctor (VC6 order -- ours' clang port
spells it out with operator new + placement new, see the src comment).
The sparkle block: m_bSparkle -> operator-new + ctor (colour word,
TYPE_SPARKLE word static, 25 word static) + AddToArea; either way
m_sound.SetCoordinates(pos).  m_nState != 0 (exploding): m_lingerCount-
down zero reloads it from m_lingerPeriod and calls AreaEffect(FALSE)
(the 0x52D430 sibling case) -- non-zero ret decrements m_strikesLeft;
strikes-out (< 1 after dec) removes from the area, Deletes the id
(INFINITE, NULL, THREAD_ASYNCH) and delete-this on SUCCESS;
otherwise the reloaded countdown is decremented.

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
surface is the stub call streams plus the surviving this-object state
(m_trailTick reset, m_lingerCountdown reload/dec, m_strikesLeft dec).

Waivers (all listing-verified under /tmp/task97-nsb9f):

 1. Stack-placement technique: the fake vtables (VT_ANIM/VT_THIS/
    VT_SPK/VT_SHARED), the shared object SHARED, the sparkle pocket
    SPK, the three trail pockets NT1..NT3 and POS all live in the
    STACK region -- writes there are dropped by the kept-write
    predicate and internal offsets normalize to the generic 'STACK*',
    so the exe/ours member-offset divergence (this m_pos 6/8, m_posZ
    0xe/0x10, m_id 0x5c/0x64, m_pArea 0xea/0x108, m_sound 0xee/0x10c,
    m_trailColorRanges 0x4b2/0x4e4, m_trailTick 0x4b9/0x4eb, shared
    area 0x12/ours) is invisible by construction.  Per-set survivor
    state is planted per side at the per-side offsets, so the final
    tick/countdown/strikes comparisons stay real -- reconciled by
    field_mapped=True (full per-member byte map for this class,
    exe_only/ours_only empty).

 2. Member-address arguments fold to 'this': AddToArea's &m_pos and
    SetCoordinates' receiver &m_sound are masked 0xFFFF0000 (this is
    allocated first at BLK_LO); the trail ctor's ranges pointer
    (&this[m_trailColorRanges]) likewise.  The trail ctor's sEmpty /
    target CPoint / velocity arguments are stack locals on BOTH sides
    -> recorded as 'STACK*' -- the trail arithmetic itself was
    verified by listing comparison: divisors 4*delta/3, delta, 2*delta/
    3 (exe <<2/imul 0x55555556, raw, lea+imul; ours identical ternaries
    over m_deltaX/m_deltaY, both sides 0xa4/0xa8 post-task-107), x = (pos.x +
    SECOND-rand % 5 - 2) << 10 - div, y with the FIRST rand (exe
    0x52ee44..0x52f01d / ours 0x6d92b0..0x6d936c); target contents
    never reach the record on either side.

 3. Object-array alignment: both sides reach the CGameObjectArray at
    game+0x372c (exe literal; ours m_cObjectArray live-asserted);
    the array object sits at BLK_LO+0x8000 ('sent:anim'), game =
    A_obj - arr and chitin = game - m_pObjectGame (0x1c54,
    PDB-asserted) PER SIDE with the per-side global planted (exe
    0x8cf6dc / ours g_pBaldurChitin, [chitin+0x1c] planted too per the
    0x52d430 case).  Both sides' GetShare/ReleaseShare/Delete
    receivers fold to the same A_OBJ value; ours' GetObjectGame /
    GetObjectArray accessors execute natively (un-stubbed callees are
    never recorded).

 4. Zero-value neutrality: the image statics are byte-identical in
    both binaries and read from each side's own image, no plants --
    INVALID_INDEX dword (exe 0x851878 / ours 0xc528f4) = 0xffffffff,
    TYPE_SPARKLE word (exe 0x84d600 / ours ?TYPE_SPARKLE@
    CGameObject84D624@@2GB 0xc5261c) = 1, SUCCESS / THREAD_ASYNCH
    bytes 0x00 (exe 0x85186c/0x851873, ours 0xc528e8/0xc528ef).
    Exe's sparkle-25 word static 0x84d5f0 (= 25) faces ours' literal
    push 0x19 -- equal values; the wallMode byte (exe 0x85bd6d = 1 /
    ours literal 1) likewise.

 5. Operator-new size divergence (kept class-size packing family):
    exe trail new 0x104 / sparkle new 0xca vs ours 0x110 / 0xd8 --
    the size argument is masked 0xFFFFFF00 on both sides (0x104 and
    0x110 both fold to 0x100; 0xca and 0xd8 both fold to 0), which
    still separates the trail/sparkle allocation classes.  Layouts
    are NOT changed.

 6. Ctor plumbing: trail/sparkle ctors are stubbed with ret 'ecx'
    (receiver passthrough); the sparkle ctor's three WORD arguments
    are masked 0xFFFF (exe push-word high-half garbage vs ours
    movzx); the CString ctor differs in shape (exe literal-arg ctor
    0x7fcc88 pushing its image's empty-literal address, ours default
    ctor ??0CString@@QAE@XZ pushing nothing): _rec_args masks values
    but cannot drop a slot, so BOTH sides declare one stack arg and
    mask it to 0 (ours' slot reads stale stack above the retaddr) --
    one construction recorded on both sides, dtor 0x7fcc1a /
    ??1CString@@QAE@XZ at the single exit.

 7. UB shape never driven: the sparkle operator-new-null path
    null-derefs in BOTH binaries (exe 0x52f0de xor eax,eax -> mov
    edx,[eax]; ours 0x6d941d xor ecx,ecx -> mov eax,[ecx] -- same
    shape, ported faithfully), so no set drives new -> null with the
    sparkle on.  The TRAIL new-null path is drivable (exe je skips
    the whole chunk incl. the rand draws, ours' placement-new port
    now matches) and 'trail-new-null' drives chunk 2.

 8. Virtual pockets are identical addresses on both sides because
    every dispatch is a vcall in both binaries through the SAME vtable
    slots: this +0x00 delete-this (push 1), +0x48 RemoveFromArea,
    +0x70 OnArrival, +0x74 RemoveSelf, +0x84 UpdateBasedOnTargetPoint;
    sparkle +0x08 AddToArea; shared object +0x1c GetPos (exe
    0x52edd7 [edx+0x1c] / ours 0x6d9257 [eax+0x1c]).  All of those are
    the one-level `mov edx,[obj] / call [edx+slot]` shape.  The ONE
    exception is m_animation -- an object POINTER, not a vtable: exe
    0x52ece8 mov ecx,[esi+0x192] -> 0x52ecee mov edx,[ecx] (its
    vptr) -> 0x52ecf0 call [edx] slot 0 FrameAdvance -- so the fixture
    seeds two levels there: [this+m_animation] = VT_ANIM (object),
    [VT_ANIM] = VT_ANIMVT (its vtable), [VT_ANIMVT] = P_FRAME.
    Pocket stubs sit at fixed STUB_PAGE addresses; the vtable arrays
    planted at [this]/[SPK]/[SHARED] are STACK values.

 9. ours calls its helpers through ILT thunks; stubs are placed at the
    map-resolved real bodies and fire when the thunk jmp lands:
    CString ctor 0x4163bf -> 0x8fad80, CString dtor 0x42058b ->
    0x8fadb0, operator new 0x408738 -> 0xb96045 (one body serves the
    trail and sparkle sites), iwd2r_rand 0x4088be -> 0x8fca20, trail
    ctor 0x407536 -> 0x53c330, sparkle ctor 0x42075c -> 0x597860,
    SetCoordinates 0x418a84 -> 0x7d1bc0, GetShare 0x404c4b ->
    0x59d620, ReleaseShare 0x414dc1 -> 0x59d?? (map), Delete
    0x40ac5e -> 0x59cf40, AreaEffect 0x4038eb -> 0x6d9e90.
"""

import struct
from pathlib import Path

import layout

STUB_PAGE = 0x61000000          # machine.STUB_PAGE
P_FRAME = STUB_PAGE + 0x300     # [VT_ANIMVT + 0x00]
P_DEL = STUB_PAGE + 0x310       # VT_THIS + 0x00 (delete this, push 1)
P_RFA = STUB_PAGE + 0x320       # VT_THIS + 0x48 RemoveFromArea
P_OA = STUB_PAGE + 0x330        # VT_THIS + 0x70 OnArrival
P_RS = STUB_PAGE + 0x340        # VT_THIS + 0x74 RemoveSelf
P_UBOTP = STUB_PAGE + 0x350     # VT_THIS + 0x84 UBOTP(x, y)
P_ADD = STUB_PAGE + 0x360       # VT_SPK + 0x08 AddToArea
P_GETPOS = STUB_PAGE + 0x370    # VT_SHARED + 0x1C GetPos

STACK_LO = 0x10000000           # machine.STACK_LO
VT_ANIM = STACK_LO + 0x100      # m_animation object pointer
VT_ANIMVT = STACK_LO + 0x120    # its vtable (slot 0 = FrameAdvance)
VT_THIS = STACK_LO + 0x140
VT_SPK = STACK_LO + 0x1C0
VT_SHARED = STACK_LO + 0x200
SHARED = STACK_LO + 0x240
SPK = STACK_LO + 0x280
NT1 = STACK_LO + 0x2A0
NT2 = STACK_LO + 0x2C0
NT3 = STACK_LO + 0x2E0
POS = STACK_LO + 0x600
A_OBJ = 0x12008000              # BLK_LO + 0x8000 -> 'sent:anim'

MID_V = 1                       # m_id; time-stop caster owner value

# exe literals (CProjectileExplodingFlame)
EXE_POS = 0x6
EXE_POSZ = 0xE
EXE_SPEED = 0x70
EXE_TID = 0x76
EXE_TPOS = 0xC8
EXE_STATE = 0x2A8
EXE_ANIM = 0x192
EXE_DX = 0xA4
EXE_DY = 0xA8
EXE_COL = 0x9A
EXE_SPARK = 0xE2
EXE_SND = 0xEE
EXE_STRIKES = 0x2A6
EXE_LPER = 0x2AC
EXE_LCNT = 0x2AE
EXE_RANGES = 0x4B2
EXE_TICK = 0x4B9
EXE_MID = 0x5C
EXE_AREA = 0xEA
EXE_SAREA = 0x12                # CGameObject::m_pArea (shared object)
EXE_TS = 0x4B40                 # CInfGame::m_nTimeStop
EXE_CASTER = 0x4B44             # CInfGame::m_nTimeStopCaster
EXE_ARR = 0x372C                # CInfGame::m_cObjectArray
EXE_POG = 0x1C54                # CBaldurChitin::m_pObjectGame

CASE = {
    'name': 'CProjectileExplodingFlame::AIUpdate',
    'short': 'ProjExpFlameAIUpdate',
    'exe': 0x52EC80,
    'ours': ('map', '?AIUpdate@CProjectileExplodingFlame@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingFlame',
    'this_size': 0x4C0,         # exe extent 0x4ba + tick; ours grows via ctx
    'members': (),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        'cstrc_orig': 0x7FCC88,
        'cstrc_ours': ('map', '??0CString@@QAE@XZ'),
        'cstrd_orig': 0x7FCC1A,
        'cstrd_ours': ('map', '??1CString@@QAE@XZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'tc_orig': 0x70FD50,
        'tc_ours': ('map', '??0CGameObject85BF7C@@QAE@GPAEABVCString@@'
                           'PAVCGameArea@@ABVCPoint@@H3GEE@Z'),
        'sc_orig': 0x51AE40,
        'sc_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'setc_orig': 0x7AA5E0,
        'setc_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAV'
                           'CGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAV'
                            'CGameObject@@I@Z'),
        'ae_orig': 0x52D430,
        'ae_ours': ('map', '?AreaEffect@CProjectileExploding@@QAEHE@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_POS + 4 == 0xA
        assert EXE_TPOS + 4 == 0xCC
        assert EXE_LPER + 2 == EXE_LCNT
        assert EXE_STRIKES + 6 == EXE_LPER
        return {'pos': EXE_POS, 'posz': EXE_POSZ, 'speed': EXE_SPEED,
                'tid': EXE_TID, 'tpos': EXE_TPOS, 'state': EXE_STATE,
                'anim': EXE_ANIM, 'dx': EXE_DX, 'dy': EXE_DY,
                'col': EXE_COL, 'spark': EXE_SPARK, 'snd': EXE_SND,
                'strikes': EXE_STRIKES, 'lper': EXE_LPER,
                'lcnt': EXE_LCNT, 'ranges': EXE_RANGES, 'tick': EXE_TICK,
                'mid': EXE_MID, 'area': EXE_AREA, 'sarea': EXE_SAREA,
                'ts': EXE_TS, 'caster': EXE_CASTER, 'arr': EXE_ARR,
                'pog': EXE_POG}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CProjectileExplodingFlame')
    go = layout.our_offsets(pdb, 'CGameObject')
    ig = layout.our_offsets(pdb, 'CInfGame')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    # post-task-107 ours' CProjectileExplodingFlame sits AT the exe
    # offsets - the old ours-vs-exe drift (pArea/deltas/sparkle/sound/
    # strikes/linger/trail) is gone, so the live reads assert against
    # the exe listing literals
    assert tr['m_pos'][0] == EXE_POS
    assert tr['m_posZ'][0] == EXE_POSZ
    assert tr['m_id'][0] == EXE_MID
    assert tr['m_pArea'][0] == EXE_AREA
    assert tr['m_deltaX'][0] == EXE_DX
    assert tr['m_deltaY'][0] == EXE_DY
    assert tr['m_nSparkleColour'][0] == EXE_COL
    assert tr['m_bSparkle'][0] == EXE_SPARK
    assert tr['m_sound'][0] == EXE_SND
    assert tr['m_strikesLeft'][0] == EXE_STRIKES
    assert tr['m_lingerPeriod'][0] == EXE_LPER
    assert tr['m_lingerCountdown'][0] == EXE_LCNT
    assert tr['m_trailColorRanges'][0] == EXE_RANGES
    assert tr['m_trailTick'][0] == EXE_TICK
    assert ig['m_cObjectArray'][0] == EXE_ARR
    assert ch['m_pObjectGame'][0] == EXE_POG
    return {'pos': tr['m_pos'][0], 'posz': tr['m_posZ'][0],
            'speed': tr['m_speed'][0], 'tid': tr['m_targetId'][0],
            'tpos': tr['m_targetPos'][0], 'state': tr['m_nState'][0],
            'anim': tr['m_animation'][0], 'dx': tr['m_deltaX'][0],
            'dy': tr['m_deltaY'][0], 'col': tr['m_nSparkleColour'][0],
            'spark': tr['m_bSparkle'][0], 'snd': tr['m_sound'][0],
            'strikes': tr['m_strikesLeft'][0],
            'lper': tr['m_lingerPeriod'][0],
            'lcnt': tr['m_lingerCountdown'][0],
            'ranges': tr['m_trailColorRanges'][0],
            'tick': tr['m_trailTick'][0], 'mid': tr['m_id'][0],
            'area': tr['m_pArea'][0], 'sarea': go['m_pArea'][0],
            'ts': ig['m_nTimeStop'][0], 'caster': ig['m_nTimeStopCaster'][0],
            'arr': ig['m_cObjectArray'][0], 'pog': ch['m_pObjectGame'][0]}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    geo = _geo(side, pe)

    # this-object state (survivors land in the compared snapshot)
    m.uc.mem_write(this, struct.pack('<I', VT_THIS))
    m.uc.mem_write(this + geo['anim'], struct.pack('<I', VT_ANIM))
    m.uc.mem_write(this + geo['area'], struct.pack('<I', A_OBJ))
    m.uc.mem_write(this + geo['mid'], struct.pack('<I', MID_V))
    m.uc.mem_write(this + geo['tick'], struct.pack('<B', inp.get('tick', 0)))
    m.uc.mem_write(this + geo['spark'], struct.pack('<I',
                                                    inp.get('spark', 0)))
    m.uc.mem_write(this + geo['col'], struct.pack('<H', 7))
    m.uc.mem_write(this + geo['state'], struct.pack('<I',
                                                    inp.get('state', 0)))
    m.uc.mem_write(this + geo['speed'], struct.pack('<h', 0x10))
    m.uc.mem_write(this + geo['dx'], struct.pack('<I', 0x30))
    m.uc.mem_write(this + geo['dy'], struct.pack('<I', 0x40))
    m.uc.mem_write(this + geo['ranges'], struct.pack('<I', 0x60))
    m.uc.mem_write(this + geo['strikes'],
                   struct.pack('<H', inp.get('strikes', 2)))
    m.uc.mem_write(this + geo['lper'], struct.pack('<H',
                                                   inp.get('lper', 6)))
    m.uc.mem_write(this + geo['lcnt'], struct.pack('<H',
                                                   inp.get('lcnt', 3)))
    px, py = inp.get('posxy', (0x1000, 0x2000))
    m.uc.mem_write(this + geo['pos'], struct.pack('<II', px, py))
    m.uc.mem_write(this + geo['posz'], struct.pack('<I', 0x30))
    if inp.get('arrival'):
        m.uc.mem_write(this + geo['tpos'], struct.pack('<II', px, py))
    else:
        m.uc.mem_write(this + geo['tpos'],
                       struct.pack('<II', *inp.get('tposxy',
                                                   (0x40000, 0x50000))))
    m.uc.mem_write(this + geo['tid'], struct.pack('<I',
                                                  inp.get('tid', 0x2222)))

    # shared object + GetPos result
    m.uc.mem_write(SHARED, struct.pack('<I', VT_SHARED))
    m.uc.mem_write(SHARED + geo['sarea'],
                   struct.pack('<I', A_OBJ + (0x100 if inp.get('mismatch')
                                              else 0)))
    m.uc.mem_write(POS, struct.pack('<II', 0x7000, 0x8000))
    m.uc.mem_write(SPK, struct.pack('<I', VT_SPK))

    # fake vtables -> fixed STUB_PAGE pockets (waiver 8).  m_animation is an
    # object pointer, not a vtable: exe 0x52ece8 mov ecx,[esi+0x192] loads the
    # object, 0x52ecee mov edx,[ecx] ITS vptr, 0x52ecf0 call [edx] slot 0 --
    # so the fixture seeds two levels (VT_ANIM the object, VT_ANIMVT its
    # vtable, slot 0 -> P_FRAME).  Every other pocket is the one-level
    # `mov edx,[esi] / call [edx+slot]` shape (exe 0x52ed3c/0x52ed88/
    # 0x52edaa/0x52edd9/0x52ee0c/0x52ee26/0x52f0fe/0x52f150/0x52f18c).
    m.uc.mem_write(VT_ANIM, struct.pack('<I', VT_ANIMVT))
    m.uc.mem_write(VT_ANIMVT, struct.pack('<I', P_FRAME))
    for off, pocket in ((0x00, P_DEL), (0x48, P_RFA), (0x70, P_OA),
                        (0x74, P_RS), (0x84, P_UBOTP)):
        m.uc.mem_write(VT_THIS + off, struct.pack('<I', pocket))
    m.uc.mem_write(VT_SPK + 8, struct.pack('<I', P_ADD))
    m.uc.mem_write(VT_SHARED + 0x1C, struct.pack('<I', P_GETPOS))

    # chitin -> game -> object-array alignment (waiver 3)
    game = A_OBJ - geo['arr']
    chitin = game - geo['pog']
    assert BLK_LO <= chitin < A_OBJ, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['pog'], struct.pack('<I', game))
    m.uc.mem_write(chitin + 0x1C, struct.pack('<I', game))
    m.uc.mem_write(game + geo['ts'], struct.pack('<I', inp.get('ts', 5)))
    m.uc.mem_write(game + geo['caster'],
                   struct.pack('<I', inp.get('caster', MID_V)))

    # virtual pockets (waiver 8)
    m.add_stub({'name': 'FrameAdvance(m_animation)', 'kind': 'code',
                'addr': P_FRAME, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0, 'arg_masks': [None]})
    m.add_stub({'name': 'delete this', 'kind': 'code',
                'addr': P_DEL, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'plain', 'ret': 0, 'arg_masks': [None, None]})
    m.add_stub({'name': 'RemoveFromArea', 'kind': 'code',
                'addr': P_RFA, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0, 'arg_masks': [None]})
    m.add_stub({'name': 'OnArrival', 'kind': 'code',
                'addr': P_OA, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0, 'arg_masks': [None]})
    m.add_stub({'name': 'RemoveSelf', 'kind': 'code',
                'addr': P_RS, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0, 'arg_masks': [None]})
    m.add_stub({'name': 'UpdateBasedOnTargetPoint', 'kind': 'code',
                'addr': P_UBOTP, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': 'plain', 'ret': 0, 'arg_masks': [None, None,
                                                           None]})
    m.add_stub({'name': 'AddToArea(spk)', 'kind': 'code',
                'addr': P_ADD, 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, 0xFFFF0000, None, None]})
    m.add_stub({'name': 'GetPos(shared)', 'kind': 'code',
                'addr': P_GETPOS, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': POS, 'arg_masks': [None]})

    # CString local: exe literal-arg ctor vs ours default ctor.  Recorded
    # shape-normalized (waiver 6): _rec_args masks VALUES but cannot drop a
    # slot, so both sides declare one stack slot and mask it to 0 -- the exe
    # pushes its image's empty-literal LPCTSTR (0x8c5cf8), ours' default ctor
    # slot reads stale stack above the retaddr -- and the ctor/dtor bodies
    # (image-specific string setups) stay out of the case by construction.
    m.add_stub({'name': 'CString ctor', 'kind': 'code',
                'addr': addrs['cstrc_' + side], 'conv': 'thiscall',
                'nargs': 1,
                'pop': 4 if side == 'orig' else 0,
                'action': 'plain', 'ret': 0,
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CString dtor', 'kind': 'code',
                'addr': addrs['cstrd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'arg_masks': [None]})

    # allocator + RNG (waivers 5/7)
    new = {'name': 'operator new', 'kind': 'code',
           'addr': addrs['new_' + side], 'conv': 'cdecl', 'nargs': 1,
           'pop': 0, 'action': 'plain', 'ret': 0,
           'arg_masks': [None, 0xFFFFFF00]}
    if inp.get('spark'):
        new['rets'] = [SPK]
    else:
        new['rets'] = list(inp.get('newrets', [NT1, NT2, NT3]))
    m.add_stub(new)
    rand = {'name': 'rand', 'kind': 'code',
            'addr': addrs['rand_' + side], 'conv': 'cdecl', 'nargs': 0,
            'pop': 0, 'action': 'plain', 'ret': 0}
    if inp.get('randrets'):
        rand['rets'] = list(inp['randrets'])
    m.add_stub(rand)

    # spawn plumbing (waivers 2/6)
    m.add_stub({'name': 'trail chunk ctor', 'kind': 'code',
                'addr': addrs['tc_' + side], 'conv': 'thiscall',
                'nargs': 10, 'pop': 40, 'action': 'plain', 'ret': 'ecx',
                'arg_masks': [None, None, 0xFFFF0000, None, None, None,
                              None, None, None, None, None]})
    m.add_stub({'name': 'sparkle ctor', 'kind': 'code',
                'addr': addrs['sc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 'ecx',
                'arg_masks': [None, 0xFFFF, 0xFFFF, 0xFFFF]})
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['setc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0,
                'arg_masks': [0xFFFF0000, None, None, None]})

    # object-array walk (waiver 3)
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
          'arg_masks': [None, None, 0xFF, None, None]}
    if not inp.get('sharefail'):
        gs['rets'] = [0]
        gs['rets_writes'] = [[(2, [SHARED])]]
    else:
        gs['rets'] = [1]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, 0xFF, None]})
    dele = {'name': 'CGameObjectArray::Delete', 'kind': 'code',
            'addr': addrs['del_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
            # arg2 is the BYTE THREAD_ASYNCH parameter: exe xor edx,edx /
            # mov dl,[static] (0x52f162..0x52f164) reads clean upper bits,
            # ours' codegen mov dl,[flag] keeps a pointer in edx[31:8]
            # (blk+0x4900) -- the documented _rec_args BYTE-width case.
            'arg_masks': [None, None, 0xFF, None, None]}
    dele['rets'] = [inp.get('delret', 0)]
    m.add_stub(dele)

    # exploding reload (the 0x52D430 sibling function, stubbed here)
    ae = {'name': 'CProjectileExploding::AreaEffect', 'kind': 'code',
          'addr': addrs['ae_' + side], 'conv': 'thiscall',
          'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0,
          'arg_masks': [None, None]}
    ae['rets'] = [inp.get('aeret', 1)]
    m.add_stub(ae)
    return m


SETS = {
    # time-stop active, other caster -> straight exit (ctor + dtor only)
    'timestop-blocked': dict(caster=99),
    # ts == 0 -> no block even for a foreign caster -> full flying
    'timestop-off': dict(ts=0, caster=99),
    # canonical flying frame: share ok, area match, trail tick 0 -> 1
    'flying-canonical': dict(),
    # mid trail tick: no trail, tick 5 -> 6 survivor
    'trail-tick-mid': dict(tick=5),
    # chunk-2 allocation failure: exe skips the whole chunk (no rand
    # draws) -- drives the placement-new ordering fix (waiver 7)
    'trail-new-null': dict(newrets=[NT1, NT2, 0], randrets=[1, 2, 3, 4]),
    # arrival: ellipse sum 0 -> OnArrival, exit before the trail
    'arrival': dict(arrival=1),
    # target id INVALID_INDEX -> direct UBOTP(targetPos), no share walk
    'target-invalid': dict(tid=0xFFFFFFFF),
    # GetShare fails -> RemoveSelf, no release
    'share-fail': dict(sharefail=1),
    # shared area != m_pArea -> RemoveSelf then ReleaseShare, no GetPos
    'area-mismatch': dict(mismatch=1),
    # sparkle on (tick 5 keeps the trail off): new + ctor + AddToArea
    'sparkle-on': dict(tick=5, spark=1),
    # exploding: countdown 3 -> 2 survivor, no AreaEffect call
    'exploding-countdown': dict(state=1, lcnt=3),
    # reload + strike: AreaEffect TRUE -> strikes 2 -> 1, countdown
    # 0 -> 6 -> 5
    'exploding-reload-strike': dict(state=1, lcnt=0, aeret=1),
    # reload without strike: AreaEffect FALSE -> strikes kept
    'exploding-reload-nostrike': dict(state=1, lcnt=0, aeret=0),
    # zero period: reload 0 -> dec wraps to 0xffff
    'exploding-reload-zero-period': dict(state=1, lcnt=0, lper=0,
                                         aeret=1),
    # strikes out: RemoveFromArea + Delete SUCCESS + delete this
    'exploding-strikes-out': dict(state=1, lcnt=0, strikes=1, aeret=1,
                                  delret=0),
    # Delete fails -> no delete-this
    'exploding-delete-fail': dict(state=1, lcnt=0, strikes=1, aeret=1,
                                  delret=1),
}
