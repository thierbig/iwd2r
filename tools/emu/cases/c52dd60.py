"""0x52DD60 CProjectileExploding::AIUpdate() -- the exploding-burst
projectile tick: flight walk with sparkle + impact sound, and the
linger countdown that advances the two explosion cells, fires
AreaEffect, then either spawns the burst projectile (CGameObject85BFE8)
or removes/deletes the projectile (evidence docs/evidence/52DD60.md;
G2 seam via tools/emu/g2.plant_g2; base-class twin of the weapon
subclass case c52e4d0, minus that row's trail chunks and CString).

Vanilla (exe disasm /tmp/t106e/52dd60.asm): SEH frame, one shared
epilogue 0x52E12E plus per-path epilogues (0x52DEC3 flight-arrival,
0x52E07A burst-0xFF, 0x52E114 burst-tail).  Time-stop gate:
[g_pBaldurChitin(0x8CF6DC) -> chitin+0x1C54 -> game][game+0x4B40] != 0
and [game+0x4B44] != m_id(0x5C) -> bare epilogue (empty stub log is
the detector).  m_nState(0x2A8 dword) != 0 -> linger countdown; else
the flight walk:

  FrameAdvance vcall [m_animation(0x192) vt slot 0].  Distance
  dist = ((ty-py)^2 << 4)/9 (0x38E38E39, signed sar-fix) + (tx-px)^2
  over m_targetPos(0xC8)/m_pos(6), step = (short)m_speed(0x70)+1;
  dist > step^2 -> UpdateBeamTargetPoint vcall [vt+0x84](tx, ty)
  (pushes m_targetPos.y 0xCC then x 0xC8 -> arg0 = x) and FALL THROUGH
  to the sparkle block; else OnArrival vcall [vt+0x70] and straight to
  an epilogue (no sparkle/sound).  Sparkle if m_bSparkle(0xE2 dword):
  op-new(0xCA) -- null arm undriven (the exe's null path 0x52DE80
  FALLS THROUGH into `mov edx,[eax]` 0x52DE82 and derefs NULL; UB,
  never copied, like c578ab0) -- then CGameObject84D624 ctor 0x51AE40
  (m_nSparkleColour(0x9A), type word[0x84D600](=1) = TYPE_SPARKLE,
  puffs word[0x84D5F0](=25)), AddToArea vcall [SP vt+8](m_pArea,
  &m_pos, m_posZ, listType byte[0x84C50C](=0); the exe loads edx=[SP]
  FIRST so spvt self-points).  Then CSound::SetCoordinates 0x7AA5E0
  (ECX = &m_sound(0xEE), x = [ebx] = m_pos.x, y = [esi+0xA],
  z = [esi+0xE]) and the flight arm ENDS (jmp epilogue).

  Linger countdown (entered only when m_nState != 0), 0x52DECE:
  m_bExplodeCell1Active(0x2F6 dword) -> FrameAdvance vcall on the
  EMBEDDED CVidCell at this+0x2FA ([edx] = its vptr, slot 0,
  ECX = &cell); then the same for cell 2 (0x3D4 / this+0x3D8).
  countdown word 0x2AE non-zero -> bare dec (0x52E126), shared
  epilogue; zero -> countdown = m_lingerPeriod(0x2AC), AreaEffect
  0x52D430(FALSE); non-zero return decs m_strikesLeft word 0x2A6;
  strikes SIGNED > 0 -> the burst block 0x52DF98; else RemoveFromArea
  vcall [vt+0x48], CGameObjectArray::Delete 0x59A530(m_id,
  byte[0x851873](=0) = THREAD_ASYNCH, NULL, -1 = INFINITE) on
  game+0x372C; return != byte[0x85186C](=0) = SUCCESS -> epilogue (no
  delete-this); else `push 1; call [vt slot 0]` -- the deleting dtor,
  with the null-this guard arm undriven (this is never null in the
  fixture).  NOTE: unlike the weapon subclass c52e4d0, the burst path
  does NOT bare-dec the freshly reset countdown -- the burst tail has
  its own epilogue (0x52E114) and pending==0 jumps straight to the
  shared epilogue (0x52DFA0 -> 0x52E12E).

  Burst block 0x52DF98: m_bBurstPending(0x2F0 byte) == 0 -> straight
  shared epilogue; burstType = zero-extended byte 0x2F1; == 0xFF ->
  clear pending, pop-and-ret epilogue 0x52E07A (NO burst projectile);
  6..254 (`cmp 5; ja`) -> assert arm 0x52E093 -- UNDRIVEN: after
  CUtil::UtilAssert 0x780C00 the exe reloads `mov edi,[esp+0x1c]`
  0x52E0A9 from a frame slot never written on this path (the
  op-new-result slot at body_esp+0xc is stored only AFTER, at
  0x52E0BD), so the exe's lingerProduct ctor argument is
  uninitialized frame garbage where ours recomputes
  (u16)(m_lingerPeriod * m_strikesLeft) -- a register-allocation
  artifact of the debug-fatal path, not ported behaviour; 0..5 ->
  jump table 0x52E140, six case bodies differing only in the 7-byte
  stack buffer fill (0x43434343/0x35353535/0x31313131/0x47474747/
  0x42424242/0x41414141 as dword+word+byte at [esp+0x10..0x16]), all
  clearing m_burstPending and jumping to the burst tail 0x52E0B0:
  op-new(0x210) -- null -> `je 0x52E12E` skips the ctor (DRIVABLE in
  linger sets, where no sparkle news precede it) -- then
  CGameObject85BFE8 ctor 0x7105B0 (ECX = the new block, callee pops
  32): (BYTE burstType = byte[esi+0x2F1], BYTE* colorRangeValues =
  &stack buf, CGameArea* = m_pArea(0xEA), const CPoint& = this+0x6
  (m_pos), SHORT strikeRange = zero-ext word[esi+0x2A0], BYTE speed =
  byte[esi+0x70] -- NOT halved here, unlike the weapon's Explode
  0x52E940 which does >>1, BYTE wallMode = byte[0x85BD6D](=1),
  WORD lingerProduct = (u16) imul cx,di of lingerPeriod x
  strikesLeft).

Every image constant matches our port's literals (byte[0x85BD6D]=1,
word[0x84D5F0]=25, word[0x84D600]=1 = TYPE_SPARKLE, byte[0x84C50C]=0,
byte[0x851873]=0 = THREAD_ASYNCH, byte[0x85186C]=0 = SUCCESS), so all
unmasked stub args compare unmasked.

Interception: fake vtables for the five `this` vcalls ([this]=vt_this
with +0x00 deleting dtor / +0x48 RemoveFromArea / +0x70 OnArrival /
+0x84 UBTP; [m_animation]=vidvt slot 0 FrameAdvance; [SP]=spvt with
+0x08 AddToArea) plus two embedded-cell vtables ec1vt/ec2vt stored AT
this+off(m_explodeCell1/2) (the exe reads the cells' vptrs from the
embedded objects).  Direct calls are stubbed as real-address pairs
(exe literal vs ('map', symbol)): SetCoordinates, AreaEffect (the
real burst scan walks a live area), the sparkle ctor, the burst ctor
(too heavy: master bitmap, CVidCell, sounds -- c52e940 precedent),
operator new, Delete.  Per-set build() rebuilds every stub, so
scripted rets never bleed across sets.

Seams: G2 chitin->game->array chain planted via g2.plant_g2 (ours'
offsets resolved live through layout.our_offsets on the build PDB --
the CGameObjectArray `this` for Delete lands at game+0x372C on BOTH
sides, compared unmasked), time-stop dual-planted per side.
game/chitin live in the per-case aux region 0x13000000 ('other' --
never replayed or compared; g2.aux_alloc).  All small blobs stay in
the bump area, inp-independent order -> identical addresses on both
sides; the shared op-new return `sp` pins the sparkle block AND the
burst block to the same allocation on both sides.

Kept divergences (documented, masked): op-new sizes (exe 0xCA
sparkle / 0x210 burst vs ours' own class sizes -- arg0 of the cdecl
op-new masked) and op-new itself inline_ok BOTH sides -- the exe
(VC6-era) allocates before evaluating ctor args, ours (C++17) after;
same calls, same result, ctor rows still compared (c43a7c0 /
c52e4d0 evaluation-order precedent); &m_pos in AddToArea and the
burst ctor's const CPoint& masked at block-base width 0xFFFF0000
(packing divergence field_map reconciles for this-region writes but
not for call arguments -- c52e940 precedent); the embedded cells'
FrameAdvance receivers masked the same way (ours' tail packs the
cells at 0x31C/0x3FC vs the exe's 0x2FA/0x3D8, a +0x22 re-home);
Delete's threadNum
compared at BYTE width only -- exe pushes an immediate-0 dword,
ours' compiler does `mov cl,[static]; push ecx` so the upper 24 bits
are frame garbage (c43a7c0 declared-width precedent, behaviour
identical).

SETS cover: full flight with sparkle; distance arrival; same-cell
arrival (positive and negative); negative flight coords through the
signed magic division; sparkle off; time-stop other-caster (empty
log); time-stop own-caster; linger mid-countdown with both cells
advancing (and EC1 alone); linger reset+AE hit spawning the type-0
burst (product 14); AE miss keeping strikes (burst still spawns,
product 7); burst type 5 (last case body, 0x41414141 fill); burst
type 0xFF early return (no op-new/ctor); final strike
(remove+delete+dtor); strikes already 0 with AE miss; strikes
negative; delete FAILURE (no dtor); burst-tail op-new NULL (ctor
skipped); linger period 0; burst pending already 0 between strikes
(0x52DFA0 je 0x52E12E bare epilogue); burst product 16-bit wrap +
speed high-byte discard (type-2 fill 0x31).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 52DD60.md)
EXE_THIS_M_PAREA = 0xEA           # `mov edx, [esi + 0xea]` @0x52E0F7 et al.
EXE_STRIKE_RANGE = 0x2A0          # `mov dx, [esi + 0x2a0]` @0x52E0EB
EXE_BURST_PENDING = 0x2F0         # `mov al, [esi + 0x2f0]` @0x52DF98
EXE_BURST_TYPE = 0x2F1            # `mov al, [esi + 0x2f1]` @0x52DFA8
EXE_EC1_ACTIVE = 0x2F6            # `mov eax, [esi + 0x2f6]` @0x52DECE
EXE_EC1_CELL = 0x2FA              # `mov edx, [esi + 0x2fa]` @0x52DED8
EXE_EC2_ACTIVE = 0x3D4            # `mov eax, [esi + 0x3d4]` @0x52DEE6
EXE_EC2_CELL = 0x3D8              # `mov eax, [esi + 0x3d8]` @0x52DEF0

# fake-vtable slot targets (STUB_PAGE + 0x10 spacing)
V_DTOR = 0x100                    # deleting dtor, [this]+0x00
V_REMOVE = 0x110                  # RemoveFromArea, [this]+0x48
V_ONARRIVAL = 0x120               # OnArrival, [this]+0x70
V_UBTP = 0x130                    # UpdateBeamTargetPoint, [this]+0x84
V_FRAMEADV = 0x140                # FrameAdvance, [m_animation]+0x00
V_ADDTOAREA = 0x150               # AddToArea, [SP]+0x08
V_EC1FRAME = 0x160                # FrameAdvance, [embedded cell 1]+0x00
V_EC2FRAME = 0x170                # FrameAdvance, [embedded cell 2]+0x00

CASE = {
    'name': 'CProjectileExploding::AIUpdate',
    'short': 'CProjectileExploding::AIUpdate',
    'exe': 0x52DD60,
    'size': 0x400,                    # 0x52DD60..0x52E160, 1024 bytes
    'ours': ('map', 'CProjectileExploding::AIUpdate'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    'this_size': 0x4B2,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_speed', 'm_nSparkleColour',
                'm_targetPos', 'm_bSparkle', 'm_pArea', 'm_sound',
                'm_animation', 'm_strikesLeft', 'm_nState',
                'm_lingerPeriod', 'm_lingerCountdown', 'm_strikeRange',
                'm_bBurstPending', 'm_burstType', 'm_bExplodeCell1Active',
                'm_explodeCell1', 'm_bExplodeCell2Active', 'm_explodeCell2'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'ctor84_orig': 0x51AE40,
        'ctor84_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'burstctor_orig': 0x7105B0,
        'burstctor_ours': ('map', 'CGameObject85BFE8::CGameObject85BFE8'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'areaeffect_orig': 0x52D430,
        'areaeffect_ours': ('map', '?AreaEffect@CProjectileExploding@@QAEHE@Z'),
        'delete_orig': 0x59A530,
        'delete_ours': ('map',
                        '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        # world.py search() requires both chitin_ours and base_ours in
        # extra (it replaces hand-written tables that lack either with a
        # generated default, which needs a sizes.tsv row this address has
        # no entry for); base_* mirrors the g_pChitin pair world.py's own
        # preset uses and is inert on the oracle.py emu path
        'base_orig': 0x8CF6D8,
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import g2
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    off = ctx['off'][side]
    if side == 'orig':
        # m_pArea is shadowed (CGameObject vs CProjectile tables) and the
        # burst/cell tail sits behind ours' CProjectileBAM -- the exe
        # listing literals pin the CProjectile resolutions
        assert off['m_pArea'] == EXE_THIS_M_PAREA, hex(off['m_pArea'])
        assert off['m_strikeRange'] == EXE_STRIKE_RANGE, \
            hex(off['m_strikeRange'])
        assert off['m_bBurstPending'] == EXE_BURST_PENDING, \
            hex(off['m_bBurstPending'])
        assert off['m_burstType'] == EXE_BURST_TYPE, hex(off['m_burstType'])
        assert off['m_bExplodeCell1Active'] == EXE_EC1_ACTIVE, \
            hex(off['m_bExplodeCell1Active'])
        assert off['m_explodeCell1'] == EXE_EC1_CELL, \
            hex(off['m_explodeCell1'])
        assert off['m_bExplodeCell2Active'] == EXE_EC2_ACTIVE, \
            hex(off['m_bExplodeCell2Active'])
        assert off['m_explodeCell2'] == EXE_EC2_CELL, \
            hex(off['m_explodeCell2'])

    # --- blobs (inp-independent order -> identical addresses both sides) ---
    vt_this = blk_alloc(0x100)
    area = blk_alloc(0x40)
    vidcell = blk_alloc(0x40)
    vidvt = blk_alloc(0x40)
    ec1vt = blk_alloc(0x40)
    ec2vt = blk_alloc(0x40)
    game = g2.aux_alloc(g2.GAME_SZ)     # exe time-stop reads up to +0x4B44
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    sp = blk_alloc(0x210)               # shared op-new return: sparkle + burst
    spvt = blk_alloc(0x40)

    # this blob: fake vtable + member seeds (per-side offsets via field map)
    m.uc.mem_write(vt_this + 0x00, struct.pack('<I', STUB_PAGE + V_DTOR))
    m.uc.mem_write(vt_this + 0x48, struct.pack('<I', STUB_PAGE + V_REMOVE))
    m.uc.mem_write(vt_this + 0x70, struct.pack('<I', STUB_PAGE + V_ONARRIVAL))
    m.uc.mem_write(vt_this + 0x84, struct.pack('<I', STUB_PAGE + V_UBTP))
    m.uc.mem_write(this, struct.pack('<I', vt_this))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posZ']))
    m.set_this(off['m_id'], struct.pack('<I', inp['mid'] & 0xFFFFFFFF))
    m.set_this(off['m_speed'], struct.pack('<h', inp['speed']))
    m.set_this(off['m_nSparkleColour'], struct.pack('<H', inp['colour']))
    m.set_this(off['m_targetPos'], struct.pack('<ii', inp['tx'], inp['ty']))
    m.set_this(off['m_bSparkle'], struct.pack('<I', inp['sparkle']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_animation'], struct.pack('<I', vidcell))
    m.set_this(off['m_strikesLeft'], struct.pack('<h', inp['strikes']))
    m.set_this(off['m_nState'], struct.pack('<i', inp['state']))
    m.set_this(off['m_lingerPeriod'], struct.pack('<h', inp['period']))
    m.set_this(off['m_lingerCountdown'], struct.pack('<h', inp['countdown']))
    m.set_this(off['m_strikeRange'], struct.pack('<h', inp['range']))
    m.set_this(off['m_bBurstPending'], struct.pack('<B', inp['burst']))
    m.set_this(off['m_burstType'], struct.pack('<B', inp['btype']))
    m.set_this(off['m_bExplodeCell1Active'],
               struct.pack('<I', inp['ec1']))
    m.set_this(off['m_bExplodeCell2Active'],
               struct.pack('<I', inp['ec2']))
    # the two explosion cells are EMBEDDED CVidCells: their first dword is
    # the vptr the exe loads (`mov edx,[esi+0x2fa]` 0x52DED8), so the fake
    # vtables are stored AT this+offset, not behind a pointer member
    m.set_this(off['m_explodeCell1'], struct.pack('<I', ec1vt))
    m.set_this(off['m_explodeCell2'], struct.pack('<I', ec2vt))
    m.uc.mem_write(vidvt + 0x00, struct.pack('<I', STUB_PAGE + V_FRAMEADV))
    m.uc.mem_write(vidcell, struct.pack('<I', vidvt))
    m.uc.mem_write(ec1vt + 0x00, struct.pack('<I', STUB_PAGE + V_EC1FRAME))
    m.uc.mem_write(ec2vt + 0x00, struct.pack('<I', STUB_PAGE + V_EC2FRAME))
    # the exe loads [SP] before the AddToArea vcall (0x52DE9D) -- self-point
    m.uc.mem_write(spvt + 0x00, struct.pack('<I', spvt))
    m.uc.mem_write(spvt + 0x08, struct.pack('<I', STUB_PAGE + V_ADDTOAREA))
    m.uc.mem_write(sp, struct.pack('<I', spvt))

    # G2 seam: chitin -> game -> CGameObjectArray (g2.plant_g2, dual-plants
    # time-stop; ours' offsets resolved live from the build PDB)
    if side == 'ours':
        offs = g2.ours_g2_offsets(Path(pe.path).with_suffix('.pdb'))
    else:
        offs = None
    g2.plant_g2(m, side, addrs, game, chitin, inp, offs)

    # --- stubs ---
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': STUB_PAGE + V_FRAMEADV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    # the embedded cells' receivers are &this->m_explodeCell1/2 -- ours'
    # tail packs +0x22 vs the exe's 0x2FA/0x3D8 (field_map reconciles the
    # writes but a call ARGUMENT is a raw address) -> block-base width,
    # same packing-divergence rule as &m_pos above
    m.add_stub({'name': 'CVidCell::FrameAdvance cell1', 'kind': 'code',
                'addr': STUB_PAGE + V_EC1FRAME, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0xFFFF0000], 'default': {}})
    m.add_stub({'name': 'CVidCell::FrameAdvance cell2', 'kind': 'code',
                'addr': STUB_PAGE + V_EC2FRAME, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [0xFFFF0000], 'default': {}})
    m.add_stub({'name': 'CProjectileExploding::OnArrival',
                'kind': 'code', 'addr': STUB_PAGE + V_ONARRIVAL,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CProjectileExploding::RemoveFromArea',
                'kind': 'code', 'addr': STUB_PAGE + V_REMOVE,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'default': {}})
    # UBTP(x, y): exe pushes y then x -> arg0 = x; all compare
    m.add_stub({'name': 'CProjectileExploding::UpdateBeamTargetPoint',
                'kind': 'code', 'addr': STUB_PAGE + V_UBTP,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {}})
    # deleting dtor(1): `push 1; call [vt slot 0]`; arg compares
    m.add_stub({'name': 'CProjectileExploding::~CProjectileExploding',
                'kind': 'code', 'addr': STUB_PAGE + V_DTOR,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {}})
    # AddToArea(pArea, &m_pos, posZ, listType): ECX = SP compared; &m_pos
    # per-side (this+6 vs ours' offset) masked at block-base; listType
    # low byte
    m.add_stub({'name': 'CGameObject84D624::AddToArea', 'kind': 'code',
                'addr': STUB_PAGE + V_ADDTOAREA, 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, 0xFF],
                'default': {'ret': 1}})
    # ECX = &m_sound (per-side offset, masked); x/y/z compare
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['setcoords_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # sparkle ctor(colour, type, puffs): ECX = SP compared, all args compare
    m.add_stub({'name': 'CGameObject84D624::CGameObject84D624', 'kind': 'code',
                'addr': addrs['ctor84_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    # burst ctor(burstType, &buf, m_pArea, &m_pos, strikeRange, speed,
    # wall, lingerProduct): ECX = op-new result (shared sp) compared via
    # ret 'ecx'; &buf stack temp compares (STACK* normalization);
    # &m_pos block-base masked (packing divergence, c52e940 precedent);
    # width masks on the BYTE/WORD args (declared-width precedents)
    m.add_stub({'name': 'CGameObject85BFE8::CGameObject85BFE8', 'kind': 'code',
                'addr': addrs['burstctor_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32, 'ret': 'ecx',
                'arg_masks': [None, 0xFF, None, None, 0xFFFF0000,
                              0xFFFF, 0xFF, 0xFF, 0xFFFF]})
    # operator new(size) -- cdecl, CALLER-cleaned (exe `add esp,4` at
    # 0x52E0BA).  arg_masks index 0 IS the size arg for non-thiscall;
    # exe 0xCA sparkle / 0x210 burst vs ours' own sizes = documented
    # kept divergence -> masked.  inline_ok on BOTH sides: evaluation-
    # order divergence, same calls, same result, ctor rows still
    # compared (c43a7c0 / c52e4d0 precedent).  The sparkle news' null
    # arm stays undriven (exe derefs NULL at 0x52DE82); the burst
    # tail's null arm (je 0x52E12E, ctor skipped) IS driven in
    # linger-burst-newnull, where no sparkle news precede it.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0 if inp.get('new_null') else sp},
                'inline_ok': True})
    # AreaEffect(FALSE): ECX = this compared; arg compares (0 both sides);
    # ret drives the strike decrement
    m.add_stub({'name': 'CProjectileExploding::AreaEffect', 'kind': 'code',
                'addr': addrs['areaeffect_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 1 if inp.get('ae_hit', True) else 0}})
    # Delete(m_id, THREAD_ASYNCH, NULL, INFINITE): all compare except
    # threadNum at BYTE width -- exe pushes an immediate-0 dword, ours'
    # compiler does `mov cl,[static]; push ecx` so the upper 24 bits are
    # frame garbage; the declared arg type is BYTE -> compare one byte
    # (c43a7c0 declared-width precedent)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0 if inp.get('del_ok', True) else 2}})
    return m


W = dict(mid=0xBEEF, px=0, py=0, posZ=50, tx=0, ty=97, speed=6,
         colour=3, sparkle=1, strikes=3, state=0, period=7,
         countdown=0, range=0x100, burst=1, btype=0, ec1=0, ec2=0,
         tstop=0, tcast=0, ae_hit=True, del_ok=True, new_null=False)

SETS = {
    # dist (97^2*16)/9 = 16732 > (6+1)^2 -> UBTP(0, 97); sparkle
    # (op-new + ctor84 + AddToArea) + SetCoordinates
    'flight-full': dict(W),
    # dist 73 <= 21^2 -> OnArrival ONLY (no sparkle/sound/UBTP)
    'arrival-dist': dict(W, tx=3, ty=6, speed=20),
    # same cell: dist 0 -> OnArrival
    'arrival-same-cell': dict(W, px=36, py=7, tx=36, ty=7),
    # negative same-area: (1*16)/9 + 9 = 10 <= 49 -> OnArrival
    'arrival-neg': dict(W, px=-17, py=-3, tx=-20, ty=-4),
    # negative coords, speed 0 (step^2 = 1): UBTP(-2000, -3000)
    'flight-neg-coords': dict(W, px=-5, py=-9, tx=-2000, ty=-3000, speed=0),
    # sparkle off: no new/ctor84/AddToArea; UBTP + SetCoordinates run
    'flight-sparkle-off': dict(W, sparkle=0),
    # time-stop held by another caster: NOTHING runs (empty call log)
    'tstop-other-caster': dict(W, tstop=1, tcast=0x999),
    # time-stop held by THIS projectile: normal flight
    'tstop-own-caster': dict(W, tstop=1, tcast=0xBEEF),
    # linger mid-countdown: cell1 + cell2 FrameAdvance, bare dec 3 -> 2,
    # no AreaEffect/burst
    'linger-cells-countdown': dict(W, state=1, countdown=3, ec1=1, ec2=1),
    # only cell 1 active (cell 2 idle skip arm)
    'linger-ec1-only': dict(W, state=1, countdown=3, ec1=1),
    # linger reset + AE hit: countdown = 7, strikes 3 -> 2 > 0, burst
    # pending type 0 -> case body fills 0x43, clears pending, op-new
    # 0x210, ctor85BFE8(0, &buf, area, &m_pos, 0x100, 6, 1, 14)
    'linger-strike-burst0': dict(W, state=1),
    # AE MISS: no strike dec, strikes 1 > 0, burst still spawns
    # (product 7*1 = 7, countdown stays 7)
    'linger-miss-burst0': dict(W, state=1, strikes=1, ae_hit=False),
    # burst type 5 = last case body (0x41414141 fill), product 14
    'linger-burst-type5': dict(W, state=1, btype=5),
    # burst type 0xFF: pending cleared, pop-and-ret epilogue -- NO
    # op-new, NO ctor (0x52E07A)
    'linger-burst-ff': dict(W, state=1, btype=0xFF),
    # final strike: strikes 1 -> 0, not > 0: RemoveFromArea + Delete
    # (SUCCESS) + deleting dtor(1); no burst
    'linger-final-strike': dict(W, state=1, strikes=1),
    # strikes already 0, AE miss: not > 0 -> remove+delete+dtor
    'linger-strikes-zero': dict(W, state=1, strikes=0, ae_hit=False),
    # strikes -2 -> -3, signed jg not taken -> remove+delete+dtor
    'linger-strikes-negative': dict(W, state=1, strikes=-2),
    # Delete returns != SUCCESS: remove + delete, NO deleting dtor
    'linger-delete-fail': dict(W, state=1, strikes=0, del_ok=False),
    # burst-tail op-new returns NULL: je 0x52E12E skips the ctor
    'linger-burst-newnull': dict(W, state=1, new_null=True),
    # linger period 0: countdown stores 0; AE miss keeps strikes
    'linger-period-0': dict(W, state=1, period=0, ae_hit=False),
    # burst pending ALREADY 0 with strikes left: AE hit, strikes 3 -> 2
    # > 0, then 0x52DFA0 je 0x52E12E -- bare epilogue, NO burst (the
    # between-strikes tick of a multi-strike lingering explosion)
    'linger-pending-zero': dict(W, state=1, burst=0),
    # burst product wraps the ctor's WORD arg (imul cx,di at 0x52E0D6:
    # 2000 * 999 = 0x1E7CB0 -> 0x7CB0) and speed 0x1FF passes only the
    # low byte (0x52E0E5); also drives the middle type-2 fill 0x31313131
    'linger-burst-wrap-speed': dict(W, state=1, period=2000,
                                    strikes=1000, btype=2, speed=0x1FF),
}
