"""0x52E4D0 CProjectileExplodingWeapon::AIUpdate() -- the exploding-
weapon projectile tick: flight walk with trail chunks + sparkle +
impact sound, and the linger countdown that fires AreaEffect, then
removes/deletes the projectile (evidence docs/evidence/52E4D0.md;
decoder shapes c578ab0, G2 seam via tools/emu/g2.plant_g2).

Vanilla (exe disasm /tmp/task97/52e4d0.asm): SEH frame; a local empty
CString is constructed at entry (0x7FCC88 = MFC CString::CString(LPCTSTR)
on the empty .data literal 0x8C5CF8) and destructed at the single shared
epilogue 0x52E917 (0x7FCC1A = CString::~CString) -- both run NATIVE on
the exe side, their only visible effect is stack writes (dropped by the
default compare), so no strings lane.  The ctor's length probe calls
KERNEL32!lstrlenA through IAT slot 0x84713C, which the raw-file image
leaves UNBOUND (its file value 0x4A373C is the IMAGE_IMPORT_BY_NAME
descriptor RVA that a real loader rewrites to the thunk) -- a 'iat'
stub binds it as the loader would; the fixture literal is empty, so
ret 0 IS lstrlenA's true answer, and the exe's REAL ctor/dtor still
run (c4637b0 binds the same slot).  ours' CString builds empty without
any import, so the stub is orig-side only and inline_ok.
Time-stop gate: [g_pBaldurChitin(0x8CF6DC) -> chitin+0x1C54 -> game]
[game+0x4B40] != 0 and [game+0x4B44] != m_id(0x5C) -> bare epilogue
(empty stub log is the detector).  m_nState(0x2A8) != 0 -> linger
countdown; else the flight walk:

  FrameAdvance vcall [m_animation(0x192) vt slot 0].  Distance
  dist = ((ty-py)^2 << 4)/9 (0x38E38E39, signed sar-fix) + (tx-px)^2
  over m_targetPos(0xC8)/m_pos(6), step = (short)m_speed(0x70)+1;
  dist > step^2 -> UpdateBeamTargetPoint vcall [vt+0x84](x, y)
  (pushes y then x -> arg0 = x) and FALL THROUGH to the trail tick;
  else OnArrival vcall [vt+0x70] and straight to the epilogue (no
  tick/sparkle/sound/countdown).  Trail tick [esi+0x4B9]: ++ tick,
  store ALWAYS, compare the NEW byte to 1 -- 0xFF wraps to 0x00 and
  skips the chunks; tick==1 also re-stores 0 then spawns THREE trail
  chunks (fully unrolled).  Per chunk: op-new 0x7FC95B(0x104) --
  null skips that chunk's body (arm undriven: op-new null is UB,
  never copied, like c578ab0) -- then rand() 0x7E8160 TWICE (first
  call -> the Y jitter %5, second -> the X jitter %5), and
  CGameObject85BF7C ctor 0x70FD50(position = ((pos +- jitter - 2)
  << word[0x85BB74]) - delta*k, k/delta-shape per chunk: 4*delta/3
  (0x55555556), 1*delta, 2*delta/3) with args (0x300,
  &m_trailColorRanges(0x4B2), &sEmpty, m_pArea(0xEA), &CPoint(X),
  -m_posZ(0xE), &CPoint(Y), 0, 0, byte[0x85BD6D](=1)).  The chunk
  position temps live on the STACK, so the coordinate MATH is not
  observable -- the case verifies rand call COUNT/ORDER and the ctor
  arg STRUCTURE instead; the op-new rows themselves are inline_ok on
  both sides (evaluation-order divergence, see Kept divergences) with
  the chunk ctor's ECX pin proving the one-block-per-chunk structure.
  Sparkle if
  m_bSparkle(0xE2): op-new(0xCA), ctor 0x51AE40(m_nSparkleColour
  (0x9A), type word[0x84D600](=1) = TYPE_SPARKLE, puffs
  word[0x84D5F0](=25)), AddToArea vcall [SP vt+8](m_pArea, &m_pos,
  m_posZ, listType byte[0x84C50C](=0)).  Then CSound::SetCoordinates
  0x7AA5E0(&m_sound(0xEE), x=[ebx]=m_pos.x, y=[esi+0xA], z=[esi+0xE])
  and the flight arm ENDS (jmp epilogue).

  Linger countdown (entered only when m_nState != 0): countdown
  word 0x2AE non-zero -> bare dec; zero -> countdown = m_lingerPeriod
  (0x2AC), AreaEffect 0x52D430(FALSE); non-zero return decs
  m_strikesLeft word 0x2A6; strikes SIGNED > 0 -> bare dec of the
  (freshly reset) countdown; else RemoveFromArea vcall [vt+0x48],
  CGameObjectArray::Delete 0x59A530(m_id, byte[0x851873](=0) =
  THREAD_ASYNCH, NULL, -1 = INFINITE) on game+0x372C; return !=
  byte[0x85186C](=0) = SUCCESS -> epilogue (no delete-this); else
  `push 1; call [vt slot 0]` -- the deleting dtor, with the null-this
  guard arm undriven (this is never null in the fixture).

Every image constant matches our port's literals (word[0x85BB74]=10
vs ours' `*0x400`, byte[0x85BD6D]=1, word[0x84D5F0]=25, word[0x84D600]
=1 = TYPE_SPARKLE, byte[0x84C50C]=0, byte[0x851873]=0 =
THREAD_ASYNCH, byte[0x85186C]=0 = SUCCESS), so all unmasked stub args
compare unmasked.

Interception: fake vtables for the five vcalls ([this]=vt_this with
+0x00 deleting dtor / +0x48 RemoveFromArea / +0x70 OnArrival / +0x84
UBTP; [m_animation]=vidvt slot 0 FrameAdvance; [SP]=spvt with +0x08
AddToArea -- note the exe loads edx=[SP] FIRST (0x52E860), so spvt
self-points to keep [edx+8] mapped).  Direct calls are stubbed as
real-address pairs (exe literal vs ('map', mangled)): SetCoordinates,
AreaEffect (stubbed because the real burst scan walks a live area),
the chunk ctor, the sparkle ctor, operator new, rand, Delete; the
op-new null arm stays undriven, the dtor null-this arm likewise.
rand uses a scripted 6-call 'rets' sequence (max possible = 2/chunk
* 3 chunks); per-set build() rebuilds the stub, so unused rets never
bleed across sets.

Seams: G2 chitin->game->array chain planted via g2.plant_g2 (first
consumer of the shared helper; ours' offsets resolved live through
layout.our_offsets on the build PDB -- the CGameObjectArray `this`
for Delete lands at game+0x372C on BOTH sides, compared unmasked),
time-stop dual-planted per side.  game/chitin exceed machine.py's
32 KB bump area and live in the per-case aux region 0x13000000
('other' -- never replayed or compared; g2.aux_alloc).  All small
blobs stay in the bump area, inp-independent order -> identical
addresses on both sides.

Kept divergences (documented, masked): op-new sizes (exe 0x104
chunks / 0xCA sparkle vs ours' own class sizes -- arg0 of the cdecl
op-new masked) and op-new itself inline_ok BOTH sides -- the exe
(VC6-era) allocates each chunk before evaluating its ctor args,
ours (C++17) evaluates args first; same calls, same result, ctor
rows still compared (c43a7c0 evaluation-order precedent);
&m_trailColorRanges (this+0x4B2 per-side offsets) and &m_pos in
AddToArea masked for the same field-mapped reason; &sEmpty and the
two chunk CPoint& stack temps normalize as STACK*; Delete's
threadNum compared at BYTE width only -- exe pushes an immediate-0
dword, ours' compiler does `mov cl,[static]; push ecx` (0x6DD896)
so the upper 24 bits are frame garbage (ECX held pGame from the
inline GetObjectArray evaluation); the declared arg type is BYTE
(c43a7c0 declared-width precedent, behavior identical).

SETS cover: full flight with chunks+sparkle; tick already advanced
(no chunks, no rand); tick 0xFF wrap; sparkle off; negative flight
coords through the signed magic division; distance arrival; same-cell
arrival (positive and negative); time-stop other-caster (empty log);
time-stop own-caster; linger reset+strike (AE hit); linger final
strike (remove+delete+dtor); AE miss keeps strikes (no delete);
strikes already 0 with AE miss (delete); strikes negative (delete);
mid-countdown plain dec; delete FAILURE (no dtor); linger period 0
(countdown wraps to 0xFFFF in the member); negative countdown bare
dec (the 0x52E899 jne fires on ANY nonzero, not just positives); and
dist == step^2 exactly (the 0x52E584 jg edge: equality is arrival).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 52E4D0.md)
EXE_THIS_M_PAREA = 0xEA           # `mov edx, [esi + 0xea]` @0x52E870 et al.
EXE_TRAIL_RANGES = 0x4B2          # `lea ecx, [esi + 0x4b2]` @0x52E678
EXE_TRAIL_TICK = 0x4B9            # `mov dl, byte ptr [esi + 0x4b9]` @0x52E5AC

# fake-vtable slot targets (STUB_PAGE + 0x10 spacing)
V_DTOR = 0x100                    # deleting dtor, [this]+0x00
V_REMOVE = 0x110                  # RemoveFromArea, [this]+0x48
V_ONARRIVAL = 0x120               # OnArrival, [this]+0x70
V_UBTP = 0x130                    # UpdateBeamTargetPoint, [this]+0x84
V_FRAMEADV = 0x140                # FrameAdvance, [m_animation]+0x00
V_ADDTOAREA = 0x150               # AddToArea, [SP]+0x08

CASE = {
    'name': 'CProjectileExplodingWeapon::AIUpdate',
    'short': 'CProjectileExplodingWeapon::AIUpdate',
    'exe': 0x52E4D0,
    'ours': ('map', 'CProjectileExplodingWeapon::AIUpdate'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingWeapon',
    'this_size': 0x4C0,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_speed', 'm_nSparkleColour',
                'm_targetPos', 'm_deltaX', 'm_deltaY', 'm_bSparkle',
                'm_pArea', 'm_sound', 'm_animation', 'm_strikesLeft',
                'm_nState', 'm_lingerPeriod', 'm_lingerCountdown',
                'm_trailColorRanges', 'm_trailTick'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'ctor84_orig': 0x51AE40,
        'ctor84_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'chunkctor_orig': 0x70FD50,
        'chunkctor_ours': ('map',
                           '??0CGameObject85BF7C@@QAE@GPAEABVCString@@'
                           'PAVCGameArea@@ABVCPoint@@H3GEE@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'areaeffect_orig': 0x52D430,
        'areaeffect_ours': ('map', '?AreaEffect@CProjectileExploding@@QAEHE@Z'),
        'delete_orig': 0x59A530,
        'delete_ours': ('map',
                        '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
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
        # CString(LPCTSTR) 0x7FCC88 probes the entry literal's length via
        # KERNEL32!lstrlenA through IAT slot 0x84713C -- unbound in the
        # raw-file image (file value 0x4A373C = IByName descriptor RVA a
        # real loader rewrites).  Bind it as the loader would: the fixture
        # literal 0x8C5CF8 is empty, so ret 0 IS lstrlenA's answer for
        # every call here, and the exe's REAL ctor + dtor 0x7FCC1A still
        # run natively (c4637b0 binds the same slot).  stdcall callee
        # pops 4; ours' CString never imports, so orig-side only and
        # inline_ok (one-sided, ignored by calls_eq).
        m.add_stub({'name': 'IAT lstrlenA 0x84713c', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
        # m_pArea is shadowed (CGameObject vs CProjectile tables); the
        # exe listing literals pin the CProjectile resolution + trail tail
        assert off['m_pArea'] == EXE_THIS_M_PAREA, hex(off['m_pArea'])
        assert off['m_trailColorRanges'] == EXE_TRAIL_RANGES, \
            hex(off['m_trailColorRanges'])
        assert off['m_trailTick'] == EXE_TRAIL_TICK, hex(off['m_trailTick'])

    # --- blobs (inp-independent order -> identical addresses both sides) ---
    vt_this = blk_alloc(0x100)
    area = blk_alloc(0x40)
    vidcell = blk_alloc(0x40)
    vidvt = blk_alloc(0x40)
    game = g2.aux_alloc(g2.GAME_SZ)     # exe time-stop reads up to +0x4B44
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    sp = blk_alloc(0xD8)                # shared op-new return, all 4 news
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
    m.set_this(off['m_deltaX'], struct.pack('<i', inp['dx']))
    m.set_this(off['m_deltaY'], struct.pack('<i', inp['dy']))
    m.set_this(off['m_bSparkle'], struct.pack('<I', inp['sparkle']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_animation'], struct.pack('<I', vidcell))
    m.set_this(off['m_strikesLeft'], struct.pack('<h', inp['strikes']))
    m.set_this(off['m_nState'], struct.pack('<i', inp['state']))
    m.set_this(off['m_lingerPeriod'], struct.pack('<h', inp['period']))
    m.set_this(off['m_lingerCountdown'], struct.pack('<h', inp['countdown']))
    m.set_this(off['m_trailColorRanges'],
               b'\x11\x22\x33\x44\x55\x66\x77')
    m.set_this(off['m_trailTick'], struct.pack('<B', inp['tick']))
    m.uc.mem_write(vidvt + 0x00, struct.pack('<I', STUB_PAGE + V_FRAMEADV))
    m.uc.mem_write(vidcell, struct.pack('<I', vidvt))
    # the exe loads [SP] before the AddToArea vcall (0x52E860) -- self-point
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
    m.add_stub({'name': 'CProjectileExplodingWeapon::OnArrival',
                'kind': 'code', 'addr': STUB_PAGE + V_ONARRIVAL,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'default': {}})
    m.add_stub({'name': 'CProjectileExplodingWeapon::RemoveFromArea',
                'kind': 'code', 'addr': STUB_PAGE + V_REMOVE,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'default': {}})
    # UBTP(x, y): exe pushes y then x -> arg0 = x; all compare
    m.add_stub({'name': 'CProjectileExploding::UpdateBeamTargetPoint',
                'kind': 'code', 'addr': STUB_PAGE + V_UBTP,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'default': {}})
    # deleting dtor(1): `push 1; call [vt slot 0]`; arg compares
    m.add_stub({'name': 'CProjectileExplodingWeapon::~CProjectileExploding',
                'kind': 'code', 'addr': STUB_PAGE + V_DTOR,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {}})
    # AddToArea(pArea, &m_pos, posZ, listType): ECX = SP compared; &m_pos
    # per-side (this+6 vs ours' offset) masked; listType low byte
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
    # chunk ctor: ECX = op-new result (shared sp, compared); args in call
    # order (0x300, &ranges, &sEmpty, m_pArea, &CPoint, -posZ, &CPoint,
    # 0, 0, 1): &ranges per-side masked; &sEmpty/&CPoint stack temps
    # normalize STACK*; everything else compares
    m.add_stub({'name': 'CGameObject85BF7C::CGameObject85BF7C', 'kind': 'code',
                'addr': addrs['chunkctor_' + side], 'conv': 'thiscall',
                'nargs': 10, 'pop': 40, 'ret': 'ecx',
                'arg_masks': [None, None, 0] + [None] * 8})
    # sparkle ctor(colour, type, puffs): ECX = SP compared, all args compare
    m.add_stub({'name': 'CGameObject84D624::CGameObject84D624', 'kind': 'code',
                'addr': addrs['ctor84_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'ret': 'ecx'})
    # operator new(size) -- cdecl, CALLER-cleaned (exe `add esp,4` at
    # 0x52E5D5).  arg_masks index 0 IS the size arg for non-thiscall;
    # exe 0x104 chunks / 0xCA sparkle vs ours' own sizes = documented
    # kept divergence -> masked.  All four news share `sp`; the null
    # return arm stays undriven.  inline_ok on BOTH sides: the exe
    # (VC6-era) allocates each chunk BEFORE evaluating its ctor args
    # (listing 0x52E5D0 op-new -> 0x52E5E9/F8 rand rand -> 0x52E690
    # ctor), ours (C++17) evaluates args first (rand rand -> op-new ->
    # ctor) -- C++-unspecified/changed evaluation order, same calls,
    # same result; the ctor rows stay compared and the chunk ctor's
    # ret 'ecx' (= op-new result, shared sp) still pins the one-block
    # allocation structure (c43a7c0 evaluation-order precedent).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': sp}, 'inline_ok': True})
    # rand(): cdecl, max 2/chunk * 3 chunks = 6 calls; first -> Y jitter,
    # second -> X jitter, repeating; scripted rets, deterministic
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'rets': [0x2A, 0x41, 0x9C, 0x113, 0x1F, 0x66],
                'default': {'ret': 0}})
    # AreaEffect(FALSE): ECX = this compared; arg compares (0 both sides);
    # ret drives the strike decrement
    m.add_stub({'name': 'CProjectileExploding::AreaEffect', 'kind': 'code',
                'addr': addrs['areaeffect_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 1 if inp.get('ae_hit', True) else 0}})
    # Delete(m_id, THREAD_ASYNCH, NULL, INFINITE): all compare except
    # threadNum at BYTE width -- exe pushes an immediate-0 dword, ours'
    # compiler does `mov cl,[static]; push ecx` (6DD896) so the upper 24
    # bits are frame garbage (ECX still held pGame from the GetObjectArray
    # evaluation); the declared arg type is BYTE -> compare one byte
    # (c43a7c0 declared-width precedent)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'default': {'ret': 0 if inp.get('del_ok', True) else 2}})
    return m


W = dict(mid=0xBEEF, px=0, py=0, posZ=50, tx=0, ty=97, speed=6,
         dx=300, dy=-200, colour=3, sparkle=1, tick=0, strikes=3,
         state=0, period=7, countdown=0, tstop=0, tcast=0,
         ae_hit=True, del_ok=True)

SETS = {
    # dist (97^2*16)/9 = 16732 > (6+1)^2 -> UBTP(0, 97); tick 0 -> 1:
    # 3 chunks (4 op-new total, 6 rand, 3 ctors), sparkle, SetCoordinates
    'flight-full': dict(W),
    # tick 5 -> 6 != 1: chunks skipped, sparkle + sound still run
    'flight-tick-already': dict(W, tick=5),
    # tick 0xFF wraps to 0x00 (stored), still != 1: chunks skipped
    'flight-tick-wrap': dict(W, tick=0xFF),
    # sparkle off: no new/ctor84/AddToArea; chunks + SetCoordinates run
    'flight-sparkle-off': dict(W, sparkle=0),
    # negative coords through the signed magic division: still > 1^2
    # (speed 0 -> step^2 = 1) -> UBTP(-2000, -3000)
    'flight-neg-coords': dict(W, px=-5, py=-9, tx=-2000, ty=-3000, speed=0),
    # dist 73 <= 21^2 -> OnArrival ONLY (no tick/chunks/sound)
    'arrival-dist': dict(W, tx=3, ty=6, speed=20),
    # same cell: dist 0 -> OnArrival
    'arrival-same-cell': dict(W, px=36, py=7, tx=36, ty=7),
    # negative same-area: (1*16)/9 + 9 = 10 <= 49 -> OnArrival
    'arrival-neg': dict(W, px=-17, py=-3, tx=-20, ty=-4),
    # dist == step^2 BOUNDARY: dx=2 -> dist 4 == (1+1)^2 = 4; the
    # 0x52E584 jg is not taken on equality -> OnArrival (a >= in ours
    # would flip this to UBTP)
    'arrival-boundary': dict(W, tx=2, ty=0, speed=1),
    # time-stop held by another caster: NOTHING runs (empty call log)
    'tstop-other-caster': dict(W, tstop=1, tcast=0x999),
    # time-stop held by THIS projectile: normal flight
    'tstop-own-caster': dict(W, tstop=1, tcast=0xBEEF),
    # linger: countdown 0 -> period 7, AE hit decs strikes 3->2 (> 0):
    # countdown 7 -> 6, no remove
    'linger-reset-strike': dict(W, state=1),
    # linger: strikes 1 -> 0, not > 0: RemoveFromArea + Delete(SUCCESS)
    # + deleting dtor(1)
    'linger-final-strike': dict(W, state=1, strikes=1),
    # linger: AE MISS (ret 0) skips the strike dec, strikes 1 > 0:
    # countdown 7 -> 6, NO remove/delete
    'linger-miss-strike': dict(W, state=1, strikes=1, ae_hit=False),
    # linger: strikes already 0, AE miss: not > 0 -> remove+delete+dtor
    'linger-strikes-zero': dict(W, state=1, strikes=0, ae_hit=False),
    # linger: strikes -2 -> -3, signed jg not taken -> remove+delete+dtor
    'linger-strikes-negative': dict(W, state=1, strikes=-2),
    # linger with countdown 4 mid-period: bare dec 4 -> 3, no calls
    'linger-mid-countdown': dict(W, state=1, countdown=4),
    # linger with NEGATIVE countdown -1: the 0x52E899 jne fires on any
    # nonzero -> bare dec -1 -> -2, no reset/AreaEffect (an ours-side
    # `<= 0` reset test would flip this to the strike arm)
    'linger-neg-countdown': dict(W, state=1, countdown=-1),
    # Delete returns != SUCCESS: remove + delete, NO deleting dtor
    'linger-delete-fail': dict(W, state=1, strikes=0, del_ok=False),
    # linger period 0: countdown stores 0, AE hit, strikes 3 -> 2:
    # bare dec wraps countdown 0 -> 0xFFFF (visible in the member)
    'linger-period-0': dict(W, state=1, period=0),
}
