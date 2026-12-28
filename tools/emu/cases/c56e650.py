"""Differential emu case: CGameObject84F14C::AIUpdate (orig 0x56E650).

The explosion-piece wander/cloud tick (survey FUN_0056e650, ported as
CGameObject84F14C::AIUpdate, slot 0xC): the time-stop gate (caster vs
m_id), the unconditional m_nTicks++, the m_nLife word arm (life == 0:
IsEndOfSequence -> RemoveFromArea, else fall through; life > 0: dec,
RemoveFromArea at 0), the fixed-point movement (ptExact += velocity,
m_pos = ptExact >> 10) with the grid-change LOS probe (GetLOSCost on
the area's search bitmap; 0xFF = blocked -> m_nWallMode 1 removes the
piece, 0 bounces every axis whose grid cell changed (-2*vel, GetDirection
+ ChangeDirection on the animation), >= 2 hides (m_bVisible = 0);
passable -> m_bVisible = 1), the incendiary arm (bIncendiary &&
IsEndOfSequence && m_sAnimation == "ICloudB" -> SetAnimation("ICloudA");
the tick arm m_nTicks % 100 == 0 -> SetAnimation("ICloudB")), the wander
arm (bWander && IsEndOfSequence -> draw a free point out of m_pPoints
with two rands, idx = count - rand2 - 1, redraw while taken, commit
taken[idx] = 1 / taken[m_nPoint] = 0 / m_nPoint = idx / m_ptExact =
points[idx], m_pos = ptExact >> 10) and the common IncrementFrame tail.

Kept divergences / fixture notes (all verified against the exe listing
0x56E650 and ours' AIUpdate listing 0x59B700):
- The animation wrapper: exe vcalls through the ANIM object's vtable
  (receiver = ANIM at [this+0x7E+4]), ours calls its real
  CGameAnimation methods through ILT thunks with receiver =
  this+m_animation (+0x88 live).  IsEndOfSequence / ChangeDirection /
  IncrementFrame receivers therefore drift -- masked; SetAnimation's
  receiver is the ANIM object itself on BOTH sides (exe 0x55DBD0 direct
  call with ecx = ANIM, ours the same-class method with ebx = ANIM) --
  unmasked.
- The compare/tick branch: the exe inlines TString::Compare over its
  CString (m_nLen dword at ANIM+0x5FE read at 0x56e901) and calls the
  0x4C5ED0 stub with a `ret $0x10` epilogue; ours fully inlines the
  compare over its std::string (SSO buffer at ANIM+0x5F0 live,
  _Mysize +0x600, _Myres +0x604, 7-byte memcmp).  The exe's Compare is
  stubbed inline_ok (excluded from the call log) with a scripted ret
  derived from the same sAnimation input; ours' real inlined compare
  reads the planted SSO bytes.  Literal mapping verified: exe
  0x8ACBE4 = "ICloudB" (compare needle), 0x8ACBDC = "ICloudA"
  (SetAnimation arg); ours 0xC52880 = "ICloudB", 0xC5288C = "ICloudA".
- ours INCENDIARY_INTERVAL: the exe idivs memory dword [0x84F260]
  (= 100), ours inlines the literal 0x64 -- values equal in both live
  images, kept divergence.
- Point stride: 10 bytes on BOTH sides (exe VC6 pack(1); ours got
  #pragma pack(2) in the task-107 CProjectileArea relayout, a18e52419,
  so ours' Point is x@0/y@4/m_bTaken@8 sizeof 10, and the compiled
  draw loop strides idx*10 -- live-verified).  m_pPoints -> per-side
  ptsobj shapes (exe VC6
  {vptr, first, last}, ours {first, last}) over a shared logical
  points buffer planted at the TOP of the stack region
  (STACK_LO+STACK_SZ-0x400), identical stride, identical logical
  points; the taken-flag flips land in the dropped 'stack' lane, so
  the draw's correctness is pinned by m_nPoint / m_ptExact / m_pos
  values plus the rand call log.
- ours-only wander prescan (0x59ba04..0x59ba6b): ours walks the points
  once for a free-point entry gate and early-outs with IncrementFrame
  when all are taken; the exe has NO prescan -- with all points taken
  it loops forever redrawing, and with first == 0 it reads/writes
  [first-2] (UB).  Fixtures always present >= 1 free point, so the
  prescan is behaviour-neutral and the exe UB arms stay unreachable.
  The DRAW itself (0x59ba6c..0x59bac2 ours / 0x56e996..0x56e9ff exe)
  is instruction-for-instruction equivalent: idx = count - rand2 - 1,
  redraw re-rands both rands without re-prescan.
- ours-only negative-grid guard (imul/js at 0x59b849): the exe would
  index its terrain table with a negative grid index (UB); all fixture
  coordinates are positive so the guard never fires on either side.
- ours has no UtilAssert arms (exe literals 0x837 at 0x56e6b9/0x56e8c3/
  0x56e966, 0x838 at 0x56ea5e, 0x81A at 0x56e876): unreachable here --
  m_animation (the wrapper) and the ANIM pointer are always planted
  non-zero.
- GetLOSCost: receiver = [m_pArea]+0x76C exe / +0x774 ours (masked);
  &newGridPt / &cost stack both sides (unmasked, 'STACK*');
  &terrainTable = this+0x6E exe / this+0x78 ours (masked); the flag
  arg 0 raw.  GetDirection (static cdecl): &preBounce stack unmasked,
  &m_ptExact masked (exe this+0x8C vs ours this+0x98).  SetAnimation's
  literal resref arg masked.
- Time-stop offsets: exe CInfGame m_nTimeStop/m_nTimeStopCaster
  0x4B40/0x4B44 (listing literals), ours from the live build PDB
  (caster == ts + 4 asserted).  The gate compares the caster against
  this->m_id: mismatch -> silent exit with zero writes and no calls.
- ours' game seam: exe reads [g_pBaldurChitin+0x1C54] directly; ours
  reads its own global and calls its real CBaldurChitin::GetObjectGame
  getter (unstubbed, unrecorded -- no call asymmetry) over
  [chitin + m_pObjectGame] = game.
- ANIM fake vtable at ANIM+0x300 both sides: +0x0C ChangeDirection,
  +0x84 IsEndOfSequence, +0x88 IncrementFrame (exe page stubs, ours'
  real method addresses); [ANIM] = ANIM+0x300.  The THIS fake vtable
  at this+0x700 needs only +0x48 RemoveFromArea -- BOTH sides vcall
  [this]+0x48 through the same planted slot (same STUB_PAGE address
  both sides).
- The exe reads its scale/LOS constants from .data
  ([0x84D6A0]=16 x-grid, [0x84D6A1]=12 y-grid, [0x84D6A3]=0xFF LOS
  block sentinel, [0x85BB74]=0x0A pos scale, [0x84F260]=100 tick
  interval); ours reads its own [0xC5D74C]/[0xC5D74D]/[0xC5D74E]/
  [0xC532E8] -- all values verified equal, nothing planted.

Fixture: this_size 0x800 with the fake vtable at this+0x700 (asserted
against ours' live extent); blks in identical alloc order both sides:
this, chitin 0x1C60, game 0x4B50 (covers game+0x4B44), area 0x780
(covers area+0x774), ANIM 0x620 (covers the string and the fake
vtable), ptsobj 0x10.
"""

import struct
from pathlib import Path

EXE_GETLOS = 0x547A00            # CSearchBitmap::GetLOSCost (orig)
EXE_GETDIR = 0x706DD0            # CGameSprite::GetDirection (orig)
EXE_SETANIM = 0x55DBD0           # CGameAnimationType84EEB8::SetAnimation (orig)
EXE_RAND = 0x7E8160              # rand (orig)
EXE_COMPARE = 0x4C5ED0           # TString::Compare (orig, inline_ok)
EXE_CHITIN = 0x8CF6DC            # g_pBaldurChitin (orig)
EXE_CHITIN_GAME = 0x1C54         # exe CBaldurChitin::m_pObjectGame
EXE_TS = 0x4B40                  # exe CInfGame::m_nTimeStop
EXE_CASTER = 0x4B44              # exe CInfGame::m_nTimeStopCaster
EXE_SANIM_NLEN = 0x5FE           # exe CString m_nLen inside the ANIM object
V_CD = 0x0C                      # ANIM vtable slot +0x0C ChangeDirection
V_EOS = 0x84                     # ANIM vtable slot +0x84 IsEndOfSequence
V_IF = 0x88                      # ANIM vtable slot +0x88 IncrementFrame
V_REMOVE = 0x48                  # THIS vtable slot +0x48 RemoveFromArea
FAKE_VT = 0x700                  # fake this-vtable at this+0x700
FAKE_ANIM_VT = 0x300             # fake ANIM vtable inside the ANIM blk
OUR_SANIM_SSO = 0x5F8            # ours' live std::string offset (asserted)
CHITIN_SZ = 0x1C60
GAME_SZ = 0x4B50                 # covers game+0x4B44
AREA_SZ = 0x7A0                  # covers area+0x780 (CGameArea::m_search)
ANIM_SZ = 0x620                  # covers ANIM+0x608 and the fake vtable
PTS_SZ = 0x10                    # exe {vptr, first, last} / ours {first, last}
POINTS = ((110, 50), (220, 60), (330, 70))
TAKEN = (1, 1, 0)                # m_nPoint starts at 0 -> points[0] taken


CASE = {
    'name': 'CGameObject84F14C::AIUpdate',
    'short': 'explosion-piece tick: time-stop gate (caster vs m_id), '
             'm_nTicks++, life word expiry / IsEndOfSequence RemoveFromArea, '
             'fixed-point movement with the grid-change LOS probe '
             '(passable -> visible; blocked -> wallMode remove/bounce/hide '
             'with GetDirection + ChangeDirection), incendiary ICloudB/'
             'ICloudA swap + the %100 ICloudB tick, wander point draw '
             '(idx = count - rand2 - 1, redraw while taken), IncrementFrame '
             'tail',
    'exe': 0x56E650,
    'ours': ('map', '?AIUpdate@CGameObject84F14C@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84F14C',
    'this_size': 0x800,
    'members': ('m_pos', 'm_id', 'm_pArea', 'm_terrainTable', 'm_animation',
                'm_bVisible', 'm_ptExact', 'm_velocity', 'm_nLife', 'm_nFade',
                'm_nWallMode', 'm_sound', 'm_pPoints', 'm_nPoint',
                'm_bWander', 'm_bIncendiary', 'm_nTicks'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'eos_ours': ('map', '?IsEndOfSequence@CGameAnimation@@QAEHXZ'),
        'cd_ours': ('map', '?ChangeDirection@CGameAnimation@@QAEXF@Z'),
        'if_ours': ('map', '?IncrementFrame@CGameAnimation@@QAEXXZ'),
        'sa_ours': ('map', '?SetAnimation@CGameAnimationType84EEB8@@QAEXPBD'
                    '@Z'),
        'gd_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@0@Z'),
        'gl_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAA'
                    'FE@Z'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# W: pos (104,60) -> grid (0,0); ptExact (100,50); vel (3,2) keeps the
# grid (ptExact -> (103,52), m_pos (0,0)); life 5 -> 4; ticks 5 -> 6
# (6 % 100 != 0); wander/incendiary off; LOS 0 (passable) unused (no
# grid change); sAnimation "ICloudZ" (compare miss)
W = dict(pos=(104, 60), ptex=(100, 50), vel=(3, 2), life=5, fade=0,
         wall=0, bvis=1, npoint=0, bwander=0, binc=0, ticks=5, eos=0,
         sanim='ICloudZ', ts=0, caster=0x1234, mid=0x1234, los=0, dir=4,
         rand=(2, 0))

SETS = {
    # foreign caster during time stop -> silent exit, zero writes,
    # m_nTicks NOT incremented
    'ts-mismatch': dict(W, ts=1, caster=0x9999),
    # time stop with the owner: normal tick (life 5->4, movement, tail)
    'ts-owner': dict(W, ts=1),
    # life 0, sequence ended -> RemoveFromArea, no IncrementFrame
    'life-eos-remove': dict(W, life=0, eos=1),
    # life 0, sequence not ended -> fall through, movement + tail
    'life-eos-continue': dict(W, life=0, eos=0),
    # the plain walk: life 5->4, ptExact += vel, m_pos (0,0), tail
    'life-dec-continue': dict(W),
    # life 1 -> 0 -> RemoveFromArea, no IncrementFrame
    'life-expiry-remove': dict(W, life=1),
    # grid change (1,1) -> (0,0), LOS passable -> m_bVisible 0 -> 1
    'grid-change-passable': dict(W, pos=(70000, 5000), ptex=(70000, 5000),
                                 vel=(300, 300), bvis=0),
    # grid change blocked, wallMode 1 -> RemoveFromArea, no IncrementFrame
    'wallmode1-remove': dict(W, pos=(70000, 5000), ptex=(70000, 5000),
                             vel=(300, 300), wall=1, los=0xFF),
    # grid change blocked, wallMode 0 -> BOTH axes bounce: ptExact
    # (70300,5300) -> (69700,4700), vel -> (-300,-300), m_pos (68,4)
    'wallmode0-bounce': dict(W, pos=(70000, 5000), ptex=(70000, 5000),
                             vel=(300, 300), wall=0, los=0xFF),
    # blocked, only the x grid cell changes: pos (70000,100) grid (1,0)
    # -> ptExact (70300,110), m_pos (68,0) grid (0,0); x bounces
    # (69700, vel -300), y untouched
    'bounce-x-only': dict(W, pos=(70000, 100), ptex=(70000, 100),
                          vel=(300, 10), wall=0, los=0xFF),
    # blocked, wallMode 2 -> m_bVisible 1 -> 0, then the tail
    'wallmode2-hide': dict(W, pos=(70000, 5000), ptex=(70000, 5000),
                           vel=(300, 300), wall=2, los=0xFF),
    # incendiary, EOS, animation == "ICloudB" -> SetAnimation("ICloudA")
    'incendiary-clouda': dict(W, binc=1, eos=1, sanim='ICloudB'),
    # incendiary, EOS, animation != "ICloudB" -> nothing, tail only
    'incendiary-nomatch': dict(W, binc=1, eos=1),
    # incendiary, EOS, no match, ticks 99 -> 100: 100 % 100 == 0 ->
    # SetAnimation("ICloudB")
    'incendiary-tick': dict(W, binc=1, eos=1, ticks=99),
    # incendiary, sequence NOT ended -> the compare is skipped but the
    # tick arm still fires (100 % 100 == 0 -> SetAnimation("ICloudB"))
    'incendiary-eos0-tick': dict(W, binc=1, eos=0, ticks=99),
    # wander, EOS: count 3, r1 = 2 % 3 = 2, r2 = 0 % 2 = 0 -> idx 2
    # (free): taken[2] = 1, taken[0] = 0, m_nPoint 0 -> 2, ptExact
    # (330,70), m_pos (0,0)
    'wander-draw': dict(W, bwander=1, eos=1),
    # first draw idx 0 (taken) -> redraw: r1 = 2, r2 = 0 -> idx 2
    'wander-redraw': dict(W, bwander=1, eos=1, rand=(2, 1, 2, 0)),
    # wander, sequence NOT ended -> no draw, IncrementFrame tail only
    'wander-eos0': dict(W, bwander=1, eos=0),
    # r1 % count == 0 -> the exe takes NO second rand (its 0x56e9cf xor
    # edx,edx arm): idx = 3 - 0 - 1 = 2, free -> commit.  Proves ours'
    # `if (nRange != 0)` guard fires on the same one-rand call log.
    'wander-rand-mod-zero': dict(W, bwander=1, eos=1, rand=(3,)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, STACK_LO, STACK_SZ,
                         Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    cmp = 0 if inp['sanim'] == 'ICloudB' else 1

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(AREA_SZ)
    anim = blk_alloc(ANIM_SZ)
    ptsobj = blk_alloc(PTS_SZ)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # per-side offsets: members from the shared class layout (the exe
    # half matches the 0x56E650 listing member for member), the string /
    # time-stop / chitin seam fields per side as noted
    off = ctx['off'][side]
    if side == 'orig':
        ch = EXE_CHITIN_GAME
        ts = EXE_TS
        caster = EXE_CASTER
        anim_ptr = off['m_animation'] + 4          # exe 0x82
        sanim = EXE_SANIM_NLEN                     # CString m_nLen 0x5FE
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        ts = inf['m_nTimeStop'][0]
        caster = inf['m_nTimeStopCaster'][0]
        assert caster == ts + 4
        anim_ptr = layout.nested_offset(pdb, 'CGameObject84F14C',
                                        ('m_animation', 'm_animation'))
        assert anim_ptr == off['m_animation'] + 4
        sanim = layout.our_offsets(pdb,
                                   'CGameAnimationType84EEB8')['m_sAnimation'][0]
        assert sanim == OUR_SANIM_SSO
        assert ch + 4 <= CHITIN_SZ
        assert sanim + 0x18 <= ANIM_SZ
    assert max(ts, caster) + 4 <= GAME_SZ
    assert off['m_pArea'] + 4 <= size
    assert off['m_pPoints'] + 4 <= size
    assert off['m_nTicks'] + 4 <= size
    assert (ctx.get('our_end') or 0) <= FAKE_VT
    assert FAKE_VT + 0x4C <= size
    assert FAKE_ANIM_VT + 0x8C <= OUR_SANIM_SSO

    # chitin -> game seam: the exe dereferences [chitin+0x1C54] itself,
    # ours runs its real GetObjectGame getter over the same plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))

    # time-stop gate fields, at each side's live offsets
    m.uc.mem_write(game + ts, pack('<I', inp['ts']))
    m.uc.mem_write(game + caster, pack('<I', inp['caster']))

    # piece state, planted at each side's live member offsets
    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_id'], pack('<I', inp['mid']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_bVisible'], pack('<I', inp['bvis']))
    m.set_this(off['m_ptExact'], pack('<ii', *inp['ptex']))
    m.set_this(off['m_velocity'], pack('<ii', *inp['vel']))
    m.set_this(off['m_nLife'], pack('<H', inp['life']))
    m.set_this(off['m_nFade'], pack('<B', inp['fade']))
    m.set_this(off['m_nWallMode'], pack('<B', inp['wall']))
    m.set_this(off['m_pPoints'], pack('<I', ptsobj))
    m.set_this(off['m_nPoint'], pack('<i', inp['npoint']))
    m.set_this(off['m_bWander'], pack('<B', inp['bwander']))
    m.set_this(off['m_bIncendiary'], pack('<B', inp['binc']))
    m.set_this(off['m_nTicks'], pack('<I', inp['ticks']))

    # animation wrapper -> ANIM object with its fake vtable and string
    if side == 'orig':
        cd = STUB_PAGE + V_CD
        eos = STUB_PAGE + V_EOS
        inc = STUB_PAGE + V_IF
        rem = STUB_PAGE + V_REMOVE
    else:
        cd = addrs['cd_ours']
        eos = addrs['eos_ours']
        inc = addrs['if_ours']
        rem = STUB_PAGE + V_REMOVE     # both sides vcall [this]+0x48
    m.set_this(off['m_animation'], pack('<I', anim))
    m.set_this(anim_ptr, pack('<I', anim))
    m.uc.mem_write(anim, pack('<I', anim + FAKE_ANIM_VT))
    m.uc.mem_write(anim + FAKE_ANIM_VT + V_CD, pack('<I', cd))
    m.uc.mem_write(anim + FAKE_ANIM_VT + V_EOS, pack('<I', eos))
    m.uc.mem_write(anim + FAKE_ANIM_VT + V_IF, pack('<I', inc))
    if side == 'orig':
        # exe CString: only m_nLen is read (0x56e901); the compare is
        # stubbed so m_pData is never dereferenced
        m.uc.mem_write(anim + sanim, pack('<I', 7))
    else:
        # ours std::string SSO shape: buffer at +0 ("ICloudZ"/"ICloudB"
        # both fit), _Mysize 7 at +0x10, _Myres 15 at +0x14 -- the
        # inlined compare reads the real bytes
        buf = inp['sanim'].encode('ascii')
        assert len(buf) == 7
        m.uc.mem_write(anim + sanim, buf + b'\0')
        m.uc.mem_write(anim + sanim + 0x10, pack('<I', 7))
        m.uc.mem_write(anim + sanim + 0x14, pack('<I', 15))

    # THIS fake vtable: only RemoveFromArea (+0x48) is dispatched
    m.set_this(0, pack('<I', this + FAKE_VT))
    m.set_this(FAKE_VT + V_REMOVE, pack('<I', rem))

    # the wander points buffer: top of the stack region, per-side
    # stride, identical logical points; taken flips land in the dropped
    # 'stack' lane
    buf = STACK_LO + STACK_SZ - 0x400
    stride = 10   # BOTH sides: ours' Point packed to 2 by the task-107
                  # CProjectileArea relayout (a18e52419), so ours' compiled
                  # draw loop strides idx*10 too (live-verified at
                  # 0x59c063: lea edx,[esi+esi*4]; add edx,edx, taken at
                  # entry+8, x/y at +0/+4)
    n = len(POINTS)
    for i, (x, y) in enumerate(POINTS):
        m.uc.mem_write(buf + i * stride,
                       pack('<iiB', x, y, TAKEN[i]) + b'\0' * (stride - 9))
    first = buf
    last = buf + n * stride
    if side == 'orig':
        m.uc.mem_write(ptsobj, pack('<III', this + FAKE_VT, first, last))
    else:
        m.uc.mem_write(ptsobj, pack('<II', first, last))

    # IsEndOfSequence: exe through the ANIM fake vtable slot +0x84,
    # ours its real method (receiver drift, masked); scripted ret
    m.add_stub({'name': 'CGameAnimation::IsEndOfSequence', 'kind': 'code',
                'addr': STUB_PAGE + V_EOS if side == 'orig'
                else addrs['eos_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['eos']], 'default': {'ret': inp['eos']}})

    # RemoveFromArea: BOTH sides vcall [this]+0x48 through the same
    # planted slot (same STUB_PAGE address); receiver = this, unmasked
    m.add_stub({'name': 'CGameObject84F14C::RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + V_REMOVE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # GetLOSCost(&pt, &terrain, &cost, flag): receiver = the area's
    # search bitmap ([m_pArea]+0x76C exe / +0x774 ours, masked); the
    # point and cost pointers are per-side stack lanes (unmasked,
    # 'STACK*'); &terrainTable = this+0x6E exe / this+0x78 ours
    # (masked); flag raw (0)
    m.add_stub({'name': 'CSearchBitmap::GetLOSCost', 'kind': 'code',
                'addr': EXE_GETLOS if side == 'orig' else addrs['gl_ours'],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'rets': [inp['los']], 'default': {'ret': inp['los']}})

    # GetDirection(&pre, &post) static cdecl: the CALLER cleans
    # (exe `add esp, 8` at 0x56e85b) so the stub pops 0; &pre is a
    # per-side stack lane (unmasked); &m_ptExact drifts (masked);
    # scripted ret
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': EXE_GETDIR if side == 'orig' else addrs['gd_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, 0],
                'rets': [inp['dir']], 'default': {'ret': inp['dir']}})

    # ChangeDirection(dir): receiver drifts (exe ANIM, ours
    # this+m_animation), masked; the direction arg raw (both sides the
    # GetDirection ret value)
    m.add_stub({'name': 'CGameAnimation::ChangeDirection', 'kind': 'code',
                'addr': STUB_PAGE + V_CD if side == 'orig'
                else addrs['cd_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})

    # IncrementFrame: receiver drifts (masked), common tail (+ ours'
    # prescan all-taken early-out, unreachable here)
    m.add_stub({'name': 'CGameAnimation::IncrementFrame', 'kind': 'code',
                'addr': STUB_PAGE + V_IF if side == 'orig'
                else addrs['if_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    # SetAnimation(resref): receiver = the ANIM object itself on both
    # sides (unmasked -- the value-level proof of which resref arm
    # fired); the literal pointer arg masked
    m.add_stub({'name': 'CGameAnimationType84EEB8::SetAnimation',
                'kind': 'code',
                'addr': EXE_SETANIM if side == 'orig'
                else addrs['sa_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    # rand(): no args, scripted ret sequence (r1 then r2, redraw
    # re-rands both)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': EXE_RAND if side == 'orig' else addrs['rand_ours'],
                'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'rets': list(inp['rand']), 'default': {'ret': 0}})

    # TString::Compare EXE-ONLY: ours fully inlines the compare over
    # the planted SSO bytes; the exe's call is excluded from the call
    # log (inline_ok) with a scripted ret matching ours' real compare
    if side == 'orig':
        m.add_stub({'name': 'TString::Compare', 'kind': 'code',
                    'addr': EXE_COMPARE, 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'inline_ok': True,
                    'arg_masks': [0, 0, 0, 0, 0],
                    'rets': [cmp], 'default': {'ret': cmp}})

    return m
