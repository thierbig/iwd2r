"""0x554F00 CVisualEffect::Move(const CPoint& targetPos).

Per-tick movement of a visual effect toward a target point.  Exe shape:
dy = (tp.y<<2)/0x55555556-trunc - (m_pos.y<<2)/trunc (per-term 4/3
scaling, 0x554f0c-0x554f4e), dx = tp.x - m_pos.x (0x554f62/0x554f78).
Static CVEFVidCell::GetDirection(&m_pos, tp, (WORD)m_nNewDirection)
0x551670 is called with the direction arg ZERO-extended (xor ecx,ecx;
mov cx 0x554f3c); its WORD return is sign-extended (movsx ecx, ax
0x554f6f) and stored to the DWORD m_nNewDirection [this+0x2a6]
BEFORE the distance gate (store 0x554fa5, gate 0x554fa3/0x554fab).
Gate: (dy^2<<4)/9magic(0x38e38e39, sar 1 + sign fix) + dx^2 vs
(m_nSpeed+1)^2 (imul of itself), `jle` SKIPS — equality skips too.
Skip arm (0x55519b) writes nothing else: m_posDelta keeps its prior
value (seeded sentinel).  Otherwise: length = __ftol(sqrt((double)
(dx^2+dy^2)) + 0.5) — x87 fild/fstp + FSQRT 0x7e8034 + fadd
[0x848dd0] (=0.5) + __ftol 0x7e812c, all running in-emulation.
length==0 (0x55504c): m_posDelta = (1,1).  length>0: vx =
(dirTab0[dir]*m_ptStartDeltaV.x + dirTab1[dir]*m_ptStartDeltaV.y)
/1000 (0x10624dd3 sar 6) from the stride-2 signed-word tables
0x84ed40/0x84ed60, vy from 0x84ed80/0x84eda0 — all four
byte-identical on our image (0xc77ba0/bc0/be0/c00, verified);
m_posDelta = ((dx<<10)*m_nSpeed)/length + vx per axis (x 0x555079,
y 0x555095).  Tail (both arms, 0x5550b9): m_posExact += m_posDelta;
per-axis drift decay of m_ptStartDeltaV vs m_nDeltaVDec — v<0:
(v <= -dec ? v+dec : 0) 0x5550e1-0x555109, v>0: (v >= dec ? v-dec :
0) 0x55510b-0x55511f, v==0 no store (jle/jge skip); final
m_pos.x = m_posExact.x >> RESOLUTION_INC (0x55517f), m_pos.y =
signfix((3*m_posExact.y)/4) >> RESOLUTION_INC (cdq/and edx,3/sar 2
0x555189-0x555196).  RESOLUTION_INC is the in-image byte [0x85eb66]
(=0x0a, verified) read four times (0x555061/0x55507f/0x55516d/
0x555187); ours folds the same literal 10 (shl/sar 0xa) — identical
shifts in-emulation, a source-level constant fold only, so no fixture
seam is built for it (no plant, no image entry).

Offset drift (auto field_map from src/CVisualEffect.h): m_pos 6->8,
m_nSpeed 0x82->0x8c, m_ptStartDeltaV 0x8a/0x8e->0x94/0x98,
m_nDeltaVDec 0x92->0x9c, m_posExact 0x28e/0x292->0x298/0x29c,
m_nNewDirection 0x2a6->0x2b0, m_posDelta 0x2aa/0x2ae->0x2b4/0x2b8.
this_size 0x2C2 = layout.exe_members_dir('CVisualEffect') max member
end align_up 2 (m_terrainTable 0x2b2 is 16 bytes ending 0x2c2,
probed); ours' live extent comes from ctx['our_end'].

Float domain (c578ed0 precedent): exe x87 FSQRT 0x7e8034 / __ftol
0x7e812c vs ours SSE2 cvtdq2pd+sqrtsd (+0.5 at ds:0xc48790,
byte-identical to exe 0x848dd0) + cvttsd2si agree bit-exactly while
the sqrt input is a positive int32 — every drivable set below keeps
dx^2+dy^2 positive.  One undriven arm, undrivable-on-orig
(c594170/c578ed0 precedent): dx^2+dy^2 wrapping to a negative int
feeds FSQRT a negative argument; the exe NaN arm (fld NaN const at
0x7e80ae) then walks CRT error machinery whose startup-initialized
state the emulator never primes and faults UC_ERR_READ_UNMAPPED at
0x4479d5 — the same CRT sqrt 0x7e8034 chain traced through
0x7eed17->...->0x447990 in c578ed0; ours on the same input takes
ucomisd/ja (0x8491a6/0x8491aa) to the unbound CRT sqrt thunk
0xbc3587.  'len0' reaches the length==0 arm honestly instead: speed
46340 makes (speed+1)^2 = 2147488481 wrap to a negative int, so the
tp==m_pos gate value 0 passes the `jle`, and sqrt(0)+0.5 truncates
to 0 on both sides (ftol/cvttsd2si of 0.5 = 0).

Stack note: the exe stages dx^2+dy^2 for fild into the CALLER's ret-4
arg slot ([esp+0x30] 0x555014, reloaded 0x55501d) — stack traffic
outside the object, excluded from the verdict like every stack diff;
ours keeps the value in registers.

Stub waiver (arg_masks / placement) — none hides a semantic diff:
- CVEFVidCell::GetDirection (exe 0x551670, ours
  ?GetDirection@CVEFVidCell@@SAFABVCPoint@@0F@Z via ILT 0x410ba4 ->
  0x848a60) is stubbed with a scripted WORD return: it already has
  its own case (tools/emu/cases/c551670.py — integer angle math with
  a tp==pos early-out that returns the direction arg unchanged), so
  re-running it here would only re-test that row.  What THIS function
  owns stays compared at the stub boundary: the direction ARG (the
  zero-extension of m_nNewDirection — 'dir-high' seeds 0x...800C so a
  movsx on our side would push 0xffff800C and DIFF; exe xor ecx/mov cx
  0x554f3c vs ours movzx 0x8490c4), the target-point pointer arg, and
  the WORD return's path into m_nNewDirection and the stride-2 table
  index (exe movsx 0x554f6f vs ours cwde 0x8490e2).
- &m_pos (stub arg0) masked: the first-parameter pointer sits at the
  drifted object offsets (exe this+6 vs ours this+8); the pointed-to
  bytes are the compared fixture, not the pointer itself.
"""

import struct

CASE = {
    'name': 'CVisualEffect::Move',
    'short': 'CVE::move',
    'exe': 0x554F00,
    'ours': 'CVisualEffect::Move',
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    # layout.exe_members_dir('CVisualEffect') max member end align2:
    # m_terrainTable at 0x2b2 is 16 bytes ending 0x2c2 (probed).
    'this_size': 0x2C2,
    'members': ('m_pos', 'm_nSpeed', 'm_ptStartDeltaV', 'm_nDeltaVDec',
                'm_posExact', 'm_nNewDirection', 'm_posDelta'),
    'field_mapped': True,
    'extra': {
        'gdir_orig': 0x551670,
        'gdir_ours': ('map', '?GetDirection@CVEFVidCell@@SAFABVCPoint@@0F@Z'),
    },
    'returns': 'void',
}


def _base(v):
    # exe offsets parse as ints, ours as (offset, size) tuples
    return v[0] if isinstance(v, tuple) else v


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    tp = blk_alloc(8)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('tp', tp, 8, 'ref')])
    m.set_arg('tp', 0, struct.pack('<ii', inp.get('tx', 300),
                                   inp.get('ty', 400)))

    def O(name):
        return _base(ctx['off'][side][name])

    def seed(name, fmt, *vals):
        m.uc.mem_write(this + O(name), struct.pack(fmt, *vals))

    seed('m_pos', '<ii', inp.get('px', 100), inp.get('py', 200))
    seed('m_nSpeed', '<i', inp.get('speed', 10))
    seed('m_ptStartDeltaV', '<ii', inp.get('dvx', 8), inp.get('dvy', -6))
    seed('m_nDeltaVDec', '<i', inp.get('decay', 2))
    seed('m_posExact', '<ii', inp.get('exactx', 1000), inp.get('exacty', 2000))
    # the WORD at this member is the zero-extension probe; 'dir-high'
    # seeds 0x1234800C so a movsx would push 0xffff800C (DIFF)
    seed('m_nNewDirection', '<I', inp.get('dirseed', 3))
    # sentinel: skip arm must keep it, take arm overwrites
    seed('m_posDelta', '<ii', 0x7A7B7C7D, 0x11223344)

    # both sides push dir -> tp -> &m_pos, so the stack args are
    # [&m_pos, tp, dir]; caller cleans (exe add esp,0xc 0x554fa0,
    # ours add esp,0xc 0x8490e8) -> pop 0
    m.add_stub({
        'name': 'CVEFVidCell::GetDirection',
        'kind': 'code',
        'addr': addrs['gdir_' + side],
        'conv': 'cdecl',
        'nargs': 3,
        'pop': 0,
        'arg_masks': [0, None, None],
        'default': {'ret': inp.get('dirret', 5)},
    })
    return m


SETS = {
    # tp == m_pos: gate 0 <= 121 skips; only m_nNewDirection is
    # written, m_posDelta keeps the sentinel
    'skip': dict(tx=100, ty=200),
    # dy=3 (12/3 - 4/3), gate (9<<4)/9 = 16 == (3+1)^2: equality takes
    # the jle -> skip with a NONZERO dy (pins the <= boundary)
    'gate-eq': dict(px=0, py=1, tx=0, ty=3, speed=3),
    # defaults: dx=200 dy=267 gate 166736 > 121, length 334
    'base': dict(),
    # negative m_pos: dx=6, dy=16 (36/3 - (-12/3)), gate 491 > 121
    'pos-contrib': dict(px=-3, py=-3, tx=3, ty=9),
    # negative dy through the whole take path: dy = 4/3 - 36/3 = -11,
    # gate 215 vs (12+1)^2 = 169 -> passes; length sqrt(121) = 11
    'negdy': dict(px=7, py=9, tx=7, ty=1, speed=12),
    # speed 0: (0+1)^2 = 1, gate passes, posDelta = vx/vy only
    'speed0': dict(speed=0),
    # (46340+1)^2 = 2147488481 wraps negative -> gate 0 passes;
    # sqrt(0)+0.5 -> length 0 -> m_posDelta = (1,1) arm
    'len0': dict(speed=46340, tx=100, ty=200),
    # dx=32767 dy=24576: dy^2<<4 wraps to 1073741824, /9 = 119304647,
    # gate 1192980936; sqrt input 1677656065 stays positive, length
    # lands on the 40959/40960 ftol boundary
    'dist-big': dict(px=0, py=0, tx=32767, ty=18432, speed=0),
    # table index boundaries: dir 0 (FROMX entry 1000) and dir 15
    'dir0': dict(dirret=0),
    'dir15': dict(dirret=15),
    # negative FROMX entry (index 6 = -707)
    'negvx': dict(dirret=6),
    # decay boundary: v == +/-dec lands exactly 0
    'decay-bound': dict(dvx=-10, dvy=10, decay=10),
    # inside the boundary -> 0 via the zero arms
    'decay-mid': dict(dvx=-9, dvy=9, decay=10),
    # past the boundary -> -1 / +1
    'decay-cross': dict(dvx=-11, dvy=11, decay=10),
    # dec 0: decay subtracts/adds 0, values unchanged
    'decay0': dict(decay=0, dvx=-3, dvy=4),
    # v == 0: neither side stores, stays 0
    'decay-zero-v': dict(dvx=0, dvy=0, decay=3),
    # m_posExact add wraps int32
    'exact-wrap': dict(exactx=0x7FFFFFF0, exacty=-0x10),
    # zero-extension probe: the WORD 0x800C is compared at the stub
    # (movsx would push 0xffff800C)
    'dir-high': dict(dirseed=0x1234800C),
}
