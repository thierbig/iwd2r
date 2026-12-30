"""0x57F640 CProjectileWhirlwind::CProjectileWhirlwind (evidence
docs/evidence/57F640.md).

The WhirlwX tornado projectile ctor (projectile type 305; exe vtable
0x851444; exe sizeof 0x35A): builds the by-value CResRef("WhirlwX")
temp, runs the CProjectileSingleTarget(CResRef) base ctor, then a
straight-line store sequence -- m_nLifetime=0x3e8, m_nLegBudget=0x3e8,
field_2B6=0, the IcewindCProjectileTargetMap tracker init at +0x2ba,
CSound m_loopSound init at +0x2f0, m_bFinishing=0, m_wanderSeed=0,
vtable, and a run of fixed constants into the tracker/SFX fields
(word [this+0x1d8]=1, word [this+0x70]=5, [tracker+4]=this,
[tracker+0x28]=8, dword [tracker+0x32]=0x46, [tracker+0x20]=0x21,
[tracker+0x18]=3, SetLooping(1) call, m_fireSoundRef = "EFF_P105"
through CResRef::operator=(PBD), [this+0x15a]=1).  The exe flow has
ZERO conditional jumps (verified dump 0x57F640..0x57F757), so there
are no input-driven arms: ONE set.

Fixture notes:
- The exe builds the CResRef temp IN the by-value arg slot (sub esp,8;
  mov ecx,esp at 0x57F65F; temp ctor 0x78A9D0 ret 4 pops only its
  char*; base ctor 0x578110 ret 8 pops the arg).  Ours builds the temp
  at [ebp-0x18] and pushes two dwords to its by-value base COMDAT.
  Structurally equivalent; the base stub pops 8 on both sides.
- Stub waivers, none hiding a ported-logic diff:
  - CProjectileSingleTarget::CProjectileSingleTarget(CResRef) stubbed
    BOTH sides (exe 0x578110 / ours' by-value COMDAT): ITS OWN ROW is
    the other worker's Batch 17 (0x578110) -- stubbed here as the
    shared base below both shapes; the base's fields stay zeroed
    equally on both sides (not in CASE['members']).
  - IcewindCProjectileTargetMap init stubbed BOTH sides (exe 0x55ACC0 /
    ours ??0IcewindCProjectileTargetMap@@QAE@XZ): NOT equivalent
    shapes.  The exe ctor reads TWO CALLER-STACK DEAD BYTES
    (mov al,[esp-5] 0x55ACC0 / mov cl,[esp+0xf] 0x55ACCC -- scratch
    left by the just-returned temp CResRef frame) and stores them at
    +8/+9, then links a global list at 0x8e28c0; ours is the re-modeled
    WSO-import ctor (stores own vtable 0xC795D0, plants an empty
    hash-map sentinel node via malloc(0x1c), +0x10=0xa).  Running the
    exe's real init copies uninitialized-stack bytes (never -- we do
    not copy UB); running ours stores constants the exe never writes.
    The stub pins the SHARED observable semantics (empty tracker);
    the tracker's own row can pin the rest later.
  - ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
    VC6), default ret=this so EAX (the ctor's return value, computed
    before the cookie call) survives the stub engine's EAX write.
  - ours-side CRT IAT insurance (memcpy/memmove/malloc/free, c55dbd0
    precedent: an unbound slot holds its raw file-image value and wild-
    jumps): NOT expected to fire -- the real callees below the CSound
    init are plain stores -- but the CSound init is a real leaf we do
    not control, so the slots stay bound.
- Everything else runs REAL both sides: the CResRef(char*) temp ctor
  (exe 0x78A9D0 / ours through its ILT thunk), CSound init (exe
  0x7A8BB0 / ours 0x7D0370), the SFX-init call (exe 0x586A90 -- its
  arg is the constant 1, so only the TRUE arm runs: byte [ecx+1]=1,
  dword [ecx+8]|=0x200 / ours equivalent), and CResRef::operator=(PBD)
  for "EFF_P105" (exe 0x78AD40 / ours 0x6EBDF0).
- CASE['members'] lists the seven DIRECT members annotated in
  src/CProjectileSingleTarget.h's CProjectileWhirlwind block.
  field_mapped is True: layout.field_map walks the CProjectileSingleTarget
  -> CProjectile base chain to closure (plain-class bases via
  header_index, unlike c40a280's template CResHelper base), so base-region
  stores the exe's ctor flow itself makes (m_fireSoundRef "EFF_P105" at
  exe 0x152, the word-5 SFX field at 0x70, and the shifted copies of the
  seven direct members) bridge by member name to ours' shifted offsets.
- Known tolerated divergences (verdict EQUAL(state,layout), not EQUAL):
  store ORDER differs (exe writes vtable 0x851444 late at 0x57F6BE, ours
  stores its own vtable early -> vptr_norm zeroes both, but the member
  store sequence interleaves differently); ours' tracker-internal word
  0x46 store sits at a different sub-offset than the exe's dword 0x46
  (WSO-import IcewindCProjectileTargetMap internal layout divergence,
  absorbed by the byte map); ours' member offsets sit +0xa..+0x22 from
  the exe's (non-constant by region) -- bridged by field_map.

Second read (2026-12-29): listing 0x57F640-0x57F757 against
src/CProjectile.cpp:6075 and our compiled ctor: same, store for store
(lifetime and leg budget 1000 at 0x57F68B/0x57F691, field_2B6 0, the
tracker owner/8/70/33/3/skip-source stores 0x57F6D3-0x57F70E,
m_bFinishing and m_wanderSeed 0 at 0x57F6B2/0x57F6B8, field_1D8 1,
speed 5, sub_586A90(TRUE) -> byte +1 = 1 and flags |= 0x200, both height
gates 0 at 0x57F72A/0x57F730, "EFF_P105" through 0x78AD40,
m_loopFireSound 1 at 0x57F73F).  No conditional jump; the three stores
at [esp+0x20]/[esp+0x24] (0x57F687/0x57F6A8/0x57F709) land on the SEH
scope record just below the return address: the try level, i.e. unwind
bookkeeping.  The exe stores m_nRange as the DWORD 0x46 at tracker+0x32
(the range word plus two pad bytes); GatherTargets 0x55AD90 reads a WORD
at +0x32 (0x55ADD0/0x55AE18), so ours' WORD m_nRange is the same value.
New set ctor-filled: the object is filled with a position-dependent
pattern before the ctor runs (what operator new hands out), so every
zero/FALSE store and the OR into the visual effect flags count.
EQUAL(state,layout), the same write/call/instruction counts as the
zeroed set.  Control: with the pattern on our side only the set reads
DIFF, final-state bytes all over the object; the only bytes outside the
byte map are +0x2AB..+0x2AD (the top three bytes of the visual effect
flags dword).  NOT TESTED: the base ctor 0x578110 and the tracker ctor
0x55ACC0 (stubbed; own cases c578110.py / c55acc0.py), and the real
callees only through the stores they make into this object.
"""

import struct

CASE = {
    'name': 'CProjectileWhirlwind::CProjectileWhirlwind',
    'short': 'CProjectileWhirlwind::ctor',
    'exe': 0x57F640,
    'ours': ('map', '??0CProjectileWhirlwind@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x35A,     # exe sizeof (evidence 57F640.md)
    'members': ('m_nLifetime', 'm_nLegBudget', 'field_2B6', 'm_targetMap',
                'm_loopSound', 'm_bFinishing', 'm_wanderSeed'),
    'field_mapped': True,
    # ctors store their OWN image's vtable (0x851444 exe at 0x57F6BE vs
    # ours' live vtable early in its flow); norm zeroes both own-image
    # vptr writes -- store ORDER still differs, so this row lands
    # EQUAL(state), not EQUAL.
    'vptr_norm': True,
    'extra': {
        'basector_orig': 0x578110,  # frozen: CProjectileSingleTarget(CResRef)
        'basector_ours': ('map',
                          '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'tracker_orig': 0x55ACC0,   # frozen: IcewindCProjectileTargetMap
        'tracker_ours': ('map', '??0IcewindCProjectileTargetMap@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',       # both sides return this (exe 0x57F757 mov eax,esi)
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    # ours' stores reach +0x368 (m_wanderSeed) -- never hard-code ours'
    # extent; our_end comes from ours' own PDB (c509730 pattern).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    if inp.get('fill'):
        # operator new hands out raw memory: a position-dependent pattern
        # makes every store (and every MISSING zero/FALSE store) visible
        m.set_this(0, bytes((i * 7 + 0x5A) & 0xFF for i in range(size)))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    # base CProjectileSingleTarget(CResRef) ctor: (this, by-value 8-byte
    # CResRef); the callee pops the arg (ret 8 both sides).
    stub('CProjectileSingleTarget::ctor(CResRef)',
         addrs['basector_' + side], 'thiscall', 2, 8,
         default={'ret': this})
    # IcewindCProjectileTargetMap init: no stack args (thiscall, ret 0);
    # see docstring for why both sides get the same empty-tracker stub.
    # arg_masks [0]: the recorded this is the EMBEDDED m_targetMap address
    # (exe blk+0x2ba vs ours blk+0x2d4 -- the known +0x1A layout shift
    # field_map bridges in the state compare; the calls compare has no
    # field-map bridge), so it is masked like c43b080's per-side CString
    # temps; ret=this keeps the shared-empty-tracker semantics.
    stub('IcewindCProjectileTargetMap::ctor', addrs['tracker_' + side],
         'thiscall', 0, 0, masks=[0], default={'ret': this})
    if side == 'ours':
        # CRT IAT insurance for the real CSound init (c55dbd0 precedent).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': STACK_LO + 0x1000}})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        # EAX must survive the cookie check (c40a280 note): our epilogue
        # computes the return value BEFORE the cookie call.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': this}, inline_ok=True)
    return m


SETS = {
    # Straight-line ctor: zero conditional jumps in the exe flow, no
    # input-driven arms to drive (see docstring).  One set pins the full
    # store sequence end to end.
    'ctor': dict(),
    # second read 2026-12-29: the same over a pattern-filled object (new
    # memory), so the zero/FALSE stores and the store widths count
    'ctor-filled': dict(fill=True),
}
