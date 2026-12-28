"""0x578ED0 CProjectileSingleTarget::UpdateBasedOnTargetPoint(x, y).

Per-tick re-aim of a single-target projectile at the target point.
Exe: CProjectile::GetDirection (0x52A480, WORD -> [this+0x1dc]); then
dy = (y*4)/3magic - ([this+0xa]*4)/3magic, dx = x - [this+6],
dist = __ftol(CUtil_Hypotenuse(dx*dx+dy*dy) + 0.5) with x87
[0x848dd0]=0.5 (byte-checked) and __ftol truncation (NaN -> INT_MIN).
dist==0 (0x578f5e): m_deltaX/Y = 1 and a jump that SKIPS the
m_targetPos/rand block.  dist>0: m_deltaX/Y = ((dx<<10)*m_speed)/dist
and Y likewise (m_speed WORD, movsx — signed), m_targetPos = (x, y),
deltas += m_driftX/Y, then per-axis rand jitter while
m_randomMax - m_randomMin > 0 (`_rand` 0x7E8160; remainder += min).
Tail (runs on BOTH arms): m_posExactX/Y += deltas; four drift-decay
arms per axis vs the WORD m_driftDecay [this+0xe0]: v<0 ->
(v <= -decay ? v+decay : 0), v>0 -> (v >= decay ? v-decay : 0), v==0
no-op (decay 0 => drift never moves); m_pos.x = m_posExactX >> 10,
m_pos.y = signfix((3*m_posExactY)/4) >> 10 (RESOLUTION_INC byte
[0x85eb66]=10).  Deny block: [this+0x182] != INVALID_INDEX
([0x851878], dword ffffffff byte-checked on BOTH images) -> the
[chitin 0x8CF6DC + 0x1C54] game's array (game+0x372C)
CGameObjectArray::GetDeny(field_182, THREAD_ASYNCH [0x851873], &ppObj,
INFINITE) retrying while SHARED [0x851870] OR DENIED [0x851871]
(0x57917c — BOTH retry here, unlike sub_594170); on SUCCESS
[0x85186C] pobj->m_posZ (exe [pobj+0xe]) = this->m_posZ ([this+0xe])
and ReleaseDeny (0x59A010); any other rc leaves WITHOUT releasing.

Our port (src/CProjectileSingleTarget.cpp UpdateBasedOnTargetPoint at
0x6e2700) is the same shape with per-side layout drift handled by the
auto field_map for CProjectileSingleTarget (full byte coverage,
exe_only/ours_only empty): m_pos 6->8, m_posZ 0xe->0x10, m_speed
0x70->0x7a, m_posExactX/Y 0x9c/0xa0->0xac/0xb0, m_deltaX/Y
0xa4/0xa8->0xb4/0xb8, m_driftX/Y 0xac/0xb0->0xbc/0xc0, m_randomMinX/Y
0xb4/0xb8->0xc4/0xc8, m_randomMaxX/Y 0xbc/0xc0->0xcc/0xd0,
m_targetPos 0xc8/0xcc->0xd8/0xdc, m_driftDecay 0xe0->0xf0,
field_182 0x182->0x198, m_nDirection 0x1dc->0x1ea.  The float side is
SSE2 sqrtsd (+0.5 at ds:0xc4a790, byte-checked) + cvttsd2si (NaN ->
INT_MIN), semantically identical; every distance set below keeps
dx^2+dy^2 a positive int so x87 FSQRT and sqrtsd agree bit-exactly.
The one undriven arm (exe AND ours, undrivable-on-orig — c594170
undriven-arm precedent): dx^2+dy^2 wrapping to INT_MIN feeds FSQRT a
negative argument.  The exe NaN arm (0x7e80ae: fldt the NaN constant,
mov $5,%eax) then consults CRT global [0xa18920] at 0x7e80bb — zero
in the emulator because CRT startup never runs — and calls the
math-error handler 0x7eed17 (builds the _exception struct, type 5,
name 0x8c1e20).  Traced end-to-end (Unicorn code hook, /tmp
trace578.out): 0x7eed17 -> 0x7f4a2f -> 0x7f329a/0x7f33b9/0x7f348f ->
0x7f4a82 -> 0x7f2fe7 -> 0x7f3717 -> 0x7f31f2 -> exe 0x4a3a54 ->
0x447990, which faults at 0x4479d5 `mov 0x46(%esi,%edi,1),%al`
walking CRT-error/locale tables whose startup-initialized pointers
the emulator never primes — UC_ERR_READ_UNMAPPED, purely CRT error-
report infrastructure, no app compute involved.  Hypotenuse is NOT
stubbed to dodge this: its result returns in st(0) (unstubbable
against the caller's fadd+__ftol), and stubbing would step around
the NaN-domain computation — forbidden.  Ours on the same input
silently lands NaN -> cvttsd2si -> INT_MIN; the closest drivable
edge replaces it (dist-big: dx^2+dy^2 = 2147418113, just under
INT_MAX, sqrt input still positive, dist 46340 at the ftol boundary,
and the (dx<<10)*speed imul wraps negative before the idiv).

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- GetDirection stubbed with a scripted WORD: its body is float-heavy
  angle math owned by its own row; the value path this function owns
  (the WORD store at m_nDirection) is still compared.
- `_rand`/iwd2r_rand stubbed (cdecl, no args) with per-set scripts:
  CRT rand carries hidden state; call COUNT and each return value are
  compared.
- GetDeny stub `this` masked: the array sub-object sits at drifted
  offsets (exe game+0x372c, ours game+0x3690).
- GetDeny flag arg masked at BYTE width: exe zero-extends
  (xor ecx,ecx; mov cl,[0x851873] at 0x579154), ours ORs the byte into
  ecx's low byte (mov cl,[0xC548EF] at 0x6e2996) — consumed low byte
  identical (c512830/c594170 precedent).  ReleaseDeny zero-extends
  cleanly on both sides (exe 0x5791a8, ours movzx) — no mask needed.
- GetDeny &ppObj masked: compiler frame slot (exe esp+0x20, ours
  esp+0x1c).  The stub writes the same pobj VALUE through the slot;
  the code's read-back is frame-local traffic.
- The sprite fixture pobj is a plain block and the SUCCESS write is
  the one write the auto field_map cannot carry: it targets the
  SPRITE's m_posZ — exe pobj+0xe vs ours pobj+0x10 (CGameObject
  layout; the field_map row m_posZ 14->16 attests ours' offset from
  the PDB independently).  pobj lives outside the this region, so
  those sets land EQUAL(state,layout): final STATE is equal, the only
  sequence delta is that one known target-offset drift.  The write's
  VALUE path (this->m_posZ read at the per-side offsets 0xe/0x10) is
  confirmed by the verbose write dump of deny-success: both sides
  wrote the seeded 0xABCD1234 (2882343476) — a side reading a wrong
  offset would have written unseeded 0 there instead.

Second read (Task 259): the whole listing 0x578ED0-0x5791C0 (212 lines)
against src/CProjectileSingleTarget.cpp:750 again, every store, call and
branch ticked off — same, no src change.  x and y are never copied to a
local: the exe keeps them in ebx/edi until the distance and re-reads the
ARGUMENT slots for m_targetPos (0x578fa6 mov edx,[esp+0x1c] = x's slot,
0x578fc2 = y's slot), and the deny block reuses x's slot as pObject
(0x57915c lea edx,[esp+0x20]).  Types that decide arms: m_speed is read
sign-extended (movsx 0x578f7e / 0x578f9c; ours SHORT), m_driftDecay is
read ZERO-extended (mov cx 0x578f07e / 0x578f0ca; ours WORD).  The deny
loop retries on SHARED (0x57917a) and on DENIED (0x579182) alike and
leaves by three doors: SUCCESS (write + ReleaseDeny), another rc (nothing),
and the INVALID_INDEX entry skip.  Sets added: exact-neg (both exact
positions negative, deltas 0: -5005 >> 10 = -5 and (-4995*3)/4 >> 10 = -4,
the sar floors where a division would not), decay-high (decay 0xFFFF read
as 65535: -70000 + 65535 = -4465 and 70000 - 65535 = 4465), axis-x /
axis-y (one leg 0), dist-one (sqrt(2) + 0.5 = 1.91 -> 1, the rounding-down
edge), pos-neg-y (negative m_pos.y through the inexact (y*4)/3: dy 6),
drift0 (drift 0 on both axes: the v == 0 arms, decay never read),
deny-mixed (four rounds SHARED / DENIED alternating, then SUCCESS),
deny-retry-miss (rounds 1-2 retry, round 3 answers 2: three GetDeny calls,
no write, no ReleaseDeny).

Not tested (second read): the NaN / INT_MIN distance arm (see above);
GetDirection, Hypotenuse and GetDeny / ReleaseDeny are call records (own
rows), so the retry loop is driven by a script, not by a real lock; a
negative rand() remainder is covered by rand-x only.
"""

import struct
from pathlib import Path

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C, 'gchitin': 0x8CF6DC}

CASE = {
    'name': 'CProjectileSingleTarget::UpdateBasedOnTargetPoint',
    'short': 'ProjST::update-target-pt',
    'exe': 0x578ED0,
    'ours': 'CProjectileSingleTarget::UpdateBasedOnTargetPoint',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x2C0,
    'members': ('m_pos', 'm_posZ', 'm_speed', 'm_posExactX', 'm_posExactY',
                'm_deltaX', 'm_deltaY', 'm_driftX', 'm_driftY',
                'm_randomMinX', 'm_randomMinY', 'm_randomMaxX',
                'm_randomMaxY', 'm_targetPos', 'm_driftDecay',
                'field_182', 'm_nDirection'),
    'field_mapped': True,
    'extra': {'gchitin_orig': 0x8CF6DC,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gd_orig': 0x599C70,
              'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rd_orig': 0x59A010,
              'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'gdir_orig': 0x52A480,
              'gdir_ours': ('map', '?GetDirection@CProjectile@@QAEFVCPoint@@@Z'),
              'rand_orig': 0x7E8160,
              'rand_ours': ('map', '?iwd2r_rand@@YAHXZ')},
    'returns': 'void',
}


def _base(v):
    # exe offsets parse as ints, ours as (offset, size) — accept both.
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # Per-image seams: the exe side is frozen (listing literals); ours
    # resolves live from the build PDB and the map (task-94c, c594170
    # precedent) so a main layout move can not rot the fixture.  'array'
    # is unused (GetDeny's `this` is masked) and gone from the resolved
    # dict.
    if side == 'orig':
        off = EXE_OFF
        gchitin = addrs['gchitin_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'game_in_chitin': (layout.our_offsets(pdb, 'CBaldurChitin')
                                  ['m_pObjectGame'][0])}
        gchitin = addrs['gchitin_ours']
    xarg = blk_alloc(4)
    yarg = blk_alloc(4)
    this = blk_alloc(0x2C0)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    pobj = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C0,
                [('x', xarg, 4, 'val'), ('y', yarg, 4, 'val')])
    m.set_arg('x', 0, struct.pack('<I', inp.get('x', 3) & 0xFFFFFFFF))
    m.set_arg('y', 0, struct.pack('<I', inp.get('y', 3) & 0xFFFFFFFF))

    def O(name):
        return _base(ctx['off'][side][name])

    def seed(name, fmt, *vals):
        m.uc.mem_write(this + O(name), struct.pack(fmt, *vals))

    # members seeded with the SAME values at the per-side offsets
    # (drifted offsets are fixture seeding, not masking) — a side
    # reading a wrong offset would consume unseeded zero instead.
    seed('m_pos', '<ii', inp.get('px', 0), inp.get('py', 0))
    seed('m_speed', '<H', inp.get('speed', 100) & 0xFFFF)
    seed('m_posExactX', '<I', inp.get('exactx', 0x11223344) & 0xFFFFFFFF)
    seed('m_posExactY', '<i', inp.get('exacty', 0x55667788))
    seed('m_deltaX', '<i', 7)     # overwritten by both dist arms — a
    seed('m_deltaY', '<i', -9)    # side skipping the write keeps these
    seed('m_driftX', '<i', inp.get('drx', -5))
    seed('m_driftY', '<i', inp.get('dry', 5))
    seed('m_randomMinX', '<i', inp.get('minx', 0))
    seed('m_randomMinY', '<i', inp.get('miny', 0))
    seed('m_randomMaxX', '<i', inp.get('maxx', 0))
    seed('m_randomMaxY', '<i', inp.get('maxy', 0))
    seed('m_targetPos', '<II', 0x7A7B7C7D, 0xFFFFFFFF)  # sentinel: dist0 must
    # NOT write it; dist>0 overwrites with (x, y) on both sides.
    seed('m_driftDecay', '<H', inp.get('decay', 10))
    seed('field_182', '<I', inp.get('field182', 0xFFFFFFFF) & 0xFFFFFFFF)
    seed('m_posZ', '<I', inp.get('posz', 0xABCD1234) & 0xFFFFFFFF)

    # g_pBaldurChitin -> chitin -> active game (deny block only)
    m.uc.mem_write(gchitin, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], struct.pack('<I', game))

    # NB: 'writes' slots index the STACK args only (this excluded); a
    # scripted 'rets' sequence exhausts to 'default' when it runs out,
    # so the deny-miss path omits 'rets' entirely.
    m.add_stub({'name': 'CProjectile::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': inp.get('dir', 0x123)}})
    rrets = inp.get('rrets')
    m.add_stub({'name': 'iwd2r_rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': rrets[-1] if rrets else 0},
                **({'rets': list(rrets)} if rrets else {})})
    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # see docstring: stub this (array drift), flag BYTE (cl-OR
          # artifact), &ppObj (frame-slot traffic).
          'arg_masks': [0, None, 0xFF, 0, None],
          'default': hit if inp.get('deny') != 'miss' else {'ret': 2}}
    # A script drives the rounds by its LENGTH (it exhausts to 0 = SUCCESS,
    # the 'default' hit's pobj write still lands): SHARED then DENIED, the
    # DENIED retries HERE (0x57917c); four rounds alternating; and rounds
    # 1-2 retry, round 3 answers 2 (neither of the three -> no write, no
    # release): the loop leaving by the miss door on a LATER round.
    script = {'retry': [4, 4], 'denied': [4, 5], 'mixed': [4, 5, 4, 5],
              'retry-miss': [4, 5, 2]}.get(inp.get('deny'))
    if script is not None:
        gd['rets'] = list(script)
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # --- dist==0 arm: deltas 1/1, m_targetPos sentinel KEPT, no rand ---
    'dist0': dict(x=0, y=0),
    # --- perfect-square distances (dx, dy exact via y = 3k) ---
    # dx 3, dy 4 -> 5; INVALID deny skip (default field182)
    'tri5': dict(),
    # dx 5, dy 12 -> 13; rand jitter on both axes (rets 3, 7)
    'tri13': dict(x=5, y=9, minx=2, miny=1, maxx=9, maxy=10,
                  rrets=[3, 7]),
    # dx 15, dy 20 -> 25; negative speed WORD (movsx)
    'tri25': dict(x=15, y=15, speed=-50),
    # dx 4, dy 3 -> 5; negative dy (y = -3 -> dy -4, magic trunc)
    'negdy': dict(x=3, y=-3),
    # nonzero m_pos feeds both /3 terms: dy = 8 - 4 = 4, dx 3 -> 5
    'pos-contrib': dict(x=9, y=6, px=6, py=3),
    # negative m_pos.x: dx = -3 - (-6) = 3
    'pos-neg-x': dict(x=-3, y=3, px=-6, py=0),
    # --- speed extremes ---
    # speed 0: deltas 0 but targetPos/drift-decay/pos update still run
    'speed0': dict(x=5, y=9, speed=0),
    # speed WORD minimum 0x8000 -> movsx -32768
    'speed-min': dict(speed=0x8000),
    # --- distance extreme, valid domain: dx 32767, dy 32768 ->
    # sum 2147418113 < INT_MAX (sqrt input positive), dist 46340
    # (the fadd-0.5/ftol truncation boundary); (dx<<10)*speed wraps
    # negative BEFORE the idiv — mid-chain 32-bit wrap edge.
    # (The INT_MIN wrap -> FSQRT domain-error arm is undrivable on
    # orig: CRT error machinery faults in-emulator — see docstring.)
    'dist-big': dict(x=0x7FFF, y=24576, speed=1),
    # --- rand jitter arm shapes ---
    # only X range > 0: exactly one rand, negative remainder (-7 % 5)
    'rand-x': dict(minx=1, maxx=6, rrets=[-7]),
    # only Y range > 0: exactly one rand
    'rand-y': dict(miny=2, maxy=9, rrets=[3]),
    # max < min -> negative range, `jle` skips both calls
    'rand-neg-range': dict(minx=5, miny=5, maxx=2, maxy=2),
    # --- drift decay boundary arms (dist0 still runs the tail) ---
    # v == -decay / v == +decay: add/sub arms land exactly 0
    'decay-bound': dict(drx=-10, dry=10),
    # v inside (-decay, 0) / (0, decay): zero arms
    'decay-mid': dict(drx=-9, dry=9),
    # v past the boundary: partial decay to -1 / +1
    'decay-cross': dict(drx=-11, dry=11),
    # decay 0: v + 0 / v - 0 keeps the drift (never decays)
    'decay0': dict(decay=0, drx=-3, dry=4),
    # direction WORD boundary store
    'dir-word': dict(dir=0xFFFF),
    # --- deny block ---
    # SUCCESS: sprite m_posZ write + ReleaseDeny (EQUAL(state,layout)
    # on the known pobj+0xe/pobj+0x10 target drift — see docstring)
    'deny-success': dict(field182=0x1234),
    # rc 2 (not SHARED/DENIED/SUCCESS): no write, NO ReleaseDeny
    'deny-miss': dict(field182=0x1234, deny='miss'),
    # SHARED, SHARED, then SUCCESS: two retries, write + release
    'deny-retry': dict(field182=0x1234, deny='retry'),
    # SHARED, DENIED, then SUCCESS: DENIED retries here (0x57917c)
    'deny-denied': dict(field182=0x1234, deny='denied'),
    # dist0 arm combined with a successful deny
    'deny-dist0': dict(x=0, y=0, field182=0x1234),
    # posExact near INT_MAX/INT_MIN: delta add wraps negative / positive
    'exact-wrap': dict(exactx=0x7FFFFFF0, exacty=-0x10),
    # --- second read (Task 259) ---
    # negative exact position on BOTH axes with the deltas at 0 (speed
    # 0, only the drift moves it): sar floors, a division would truncate
    # (-5005 >> 10 = -5; (-4995*3)/4 = -3746 >> 10 = -4)
    'exact-neg': dict(exactx=-5000, exacty=-5000, speed=0),
    # WORD m_driftDecay with its high bit set is zero-extended (mov cx):
    # 65535 against drift -70000 / +70000 -> -4465 / +4465 (add / sub arms)
    'decay-high': dict(decay=0xFFFF, drx=-70000, dry=70000),
    # axis-only distances: dx = 0 (dy 4), dy = 0 (dx 4)
    'axis-x': dict(x=0, y=3),
    'axis-y': dict(x=4, y=0),
    # sqrt(2) + 0.5 = 1.914 -> dist 1: the rounding-down edge
    'dist-one': dict(x=2, y=0),
    # negative m_pos.y, inexact (y*4)/3: (-8)/3 = -2 -> dy 6, dist 7
    'pos-neg-y': dict(x=3, y=3, py=-2),
    # drift 0 on both axes: the v == 0 arms (0x57909f / 0x5790eb jle) — the
    # decay word is never read, the deltas pass unchanged
    'drift0': dict(drx=0, dry=0, decay=0xFFFF),
    # deny loop, later rounds: four rounds alternating SHARED / DENIED
    'deny-mixed': dict(field182=0x1234, deny='mixed'),
    # SHARED, DENIED, then rc 2: left without the write and without a release
    'deny-retry-miss': dict(field182=0x1234, deny='retry-miss'),
}
