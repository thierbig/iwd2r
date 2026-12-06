"""0x554870 CVisualEffect::CVisualEffect() -- the visual-effect ctor.

exe body (0x554870..0x5549C4, listing-verified): call CGameObject ctor
0x4C7B30 (stubbed, see below; its 0x4C7B9C store of AI_SPEED_NORMAL 1
-> +0x6A is subsumed by the derived write), rep stosd zero of the
0x22E-byte CVisualEffectBase extent,
vtable 0x84EDFC -> [esi], m_ptTargetPos/m_posExact/m_posOld/m_posDelta
zeroed as pairs, INVALID_INDEX ([0x851878]) -> +0x28A m_nTargetId, -1
-> +0x82 m_nSpeed / +0x86 m_nDuration, counters/directions zeroed,
DEFAULT_TERRAIN_TABLE ([0x8A8168], 16 bytes: ff 05 05 05 05 05 05 05 ff
05 ff 05 ff ff ff 05) -> +0x2B2, then 0x55498F mov cl, [0x84C513]
(AI_SPEED_HASTED == 0; dump: 0x84C511=0x01 NORMAL, 0x84C512=0x03 SLOWED,
0x84C513=0x00 HASTED) / 0x554995 mov [esi+0x6A], cl.  The three list
ctors 0x7FB239 run REAL on the exe (zero +4..+0x14, vtable 0x85F9A0 ->
[eax], block size 0xA -> [eax+0x18]); ours' are COMDAT-inlined.

EVIDENCE-DOC CORRECTION (recorded here per the c5cbc80 precedent):
docs/evidence/554870.md calls [0x84C513] "the AI_SPEED_NORMAL byte
global (value 0)" -- the name is wrong, 0x84C513 is AI_SPEED_HASTED.
Our port believed the doc and wrote AI_SPEED_NORMAL (1); fixed to
AI_SPEED_HASTED in 3d3313282, unit test in tests/test_cre.cpp.

Layout: field_mapped -- ours' live PDB layout drifts +0xA from the exe
header from m_AISpeed on (exe +0x6A / ours +0x74; exe m_terrainTable
0x2B2 / ours 0x2BC; exe extent 0x2C2, ours' live end 0x2CC), so every
orig write is remapped into ours' offsets by layout.field_map.
vptr_norm zaps the per-image vtable stores (derived vtable + three list
vtables each side).

Stub plan -- CGameObject::CGameObject, both sides (kind code, 0 args):
the exe base ctor 0x4C7B30 is not safely runnable here.  Ours' extent
zero goes through the vcruntime memset import (call -> jmp [slot]
thunk), so the slot must be stubbed ours-side (kind iat, action fill;
c48adc0 precedent): with /INCREMENTAL the slot's file value is a
linker leftover -- a stale thunk address -- and executing it lands in
whatever code now occupies that address (668ce5d87's relink reused the
old memset-thunk address for an fs.obj unwind funclet; before that the
leftover happened to be runnable fill code, which is why the case
passed unstubbed earlier).  The exe base ctor
member-initialization path walks runtime-initialized globals that a raw
image load leaves at file values, and the instrumented trail shows the
fault chain 0x40AE80 -> assign helper 0x7FCD57 -> 0x4A373C -> 0x4F7500
-> executing DATA at 0x8607D8..0x8607E0 (the 0xE06D7363 'msc' throw
region), i.e. an indirect jump through an import/runtime slot the
emulator never initializes.  Ours' real base ctor 0x598C60 is harmless,
but the stub must exist on both sides for the call streams to compare.
State-safe: Machine zero-fills `this` on both sides, and every byte the
base ctors write (exe 0..0x22E / ours 0..0x238) is rewritten by the
derived body (rep stosd/memset extent, three list ctors, point pairs,
-1 latches, terrain copy, AI speed); the memset-extent gap bridges as
zeros, so only write-seq bulk extents differ -> EQUAL(state) at worst,
which counts as EQUAL.  The three list ctors stay REAL on both sides
(exe 0x7FB239; ours COMDAT-inlined) -- unwatched real calls never enter
the compared call stream.  EH/fs:[0] stack writes drop in non-strict
runs.

Sets are seed-driven (the ctor is straight-line, one arm): the fill
sweep 0xCC/0x00/0xFF proves every seeded byte is overwritten, the
m_nSpeed/m_nDuration edges prove the -1 latch, m_nTargetId 0 proves
the INVALID_INDEX latch, m_terrainTable seeded with the VISIBLE table
proves the DEFAULT table copy (they differ at indices 8/13/14), and
m_AISpeed 0xFF pins the HASTED write (0, not 1).
"""

CASE = {
    'name': 'CVisualEffect::CVisualEffect',
    'short': 'CVisualEffect::ctor',
    'exe': 0x554870,
    'ours': ('map', '??0CVisualEffect@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVisualEffect',
    'this_size': 0x2C2,
    'members': ('m_AISpeed', 'm_nSpeed', 'm_nDuration',
                'm_activeAnimations', 'm_timedEvents', 'm_triggeredEvents',
                'm_ptTargetPos', 'm_nTargetId', 'm_posExact', 'm_posOld',
                'm_nExistanceCounter', 'm_nDirection', 'm_nNewDirection',
                'm_posDelta', 'm_terrainTable'),
    'field_mapped': True,
    'extra': {'base_orig': 0x4C7B30,
              'base_ours': ('map', '??0CGameObject@@QAE@XZ'),
              'memset_ours': ('import', 'memset')},
    'vptr_norm': True,
    'returns': 'ptr',
}

# (name, byte size) for seeding; sizes are exe semantics from the src
# header comments, not build-specific values.
SEED_MEMBERS = (
    ('m_AISpeed', 1), ('m_nSpeed', 4), ('m_nDuration', 4),
    ('m_activeAnimations', 28), ('m_timedEvents', 28),
    ('m_triggeredEvents', 28),
    ('m_ptTargetPos', 8), ('m_nTargetId', 4), ('m_posExact', 8),
    ('m_posOld', 8), ('m_nExistanceCounter', 4), ('m_nDirection', 4),
    ('m_nNewDirection', 4), ('m_posDelta', 8), ('m_terrainTable', 16),
)

# DEFAULT_VISIBLE_TERRAIN_TABLE (src/CGameObject.cpp, exe 0x84C514) --
# what the ctor does NOT write; seeding it proves the DEFAULT copy.
VISIBLE_TABLE = bytes([255, 5, 5, 5, 5, 5, 5, 5,
                       5, 5, 255, 5, 255, 5, 255, 5])


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(0x2C2, ctx['our_end'])
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    # The base ctor is stubbed identically on both sides (docstring:
    # the exe one is booby-trapped by runtime-uninitialized globals).
    m.add_stub({'name': 'CGameObject::CGameObject',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': 'plain', 'ret': 0})
    if side == 'ours':
        # Ours' extent zero calls memset through the vcruntime IAT (the
        # exe inlines rep stosd); the slot's file value is an incremental
        # -link leftover (see docstring), so it must be stubbed.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})

    fill = inp.get('fill', 0xCC)
    for name, nbytes in SEED_MEMBERS:
        if name in inp:
            val = inp[name]
            data = (val if isinstance(val, bytes)
                    else val.to_bytes(nbytes, 'little'))
        else:
            data = bytes([fill]) * nbytes
        m.set_this(off[name], data)
    return m


SETS = {
    # Every seeded byte 0xCC: the ctor overwrites all of them (memset
    # extent, target/old/delta points, -1 latches, terrain table, AI speed).
    's01-garbage-cc': {},
    # All-zero seeds: idempotence -- same values rewritten.
    's02-zeros': dict(fill=0x00),
    # All-0xFF: the -1 latches are already 0xFFFFFFFF, but AI speed
    # 0xFF -> 0, terrain 0xFF -> the table, counters 0xFF -> 0.
    's03-ff': dict(fill=0xFF),
    # m_nSpeed/m_nDuration extremes: both latch to -1 (0xFFFFFFFF).
    's04-speed-duration-edges': dict(m_nSpeed=0x7FFFFFFF,
                                     m_nDuration=0x80000000),
    # m_nTargetId 0 -> INVALID_INDEX 0xFFFFFFFF ([0x851878] read both).
    's05-targetid-zero': dict(m_nTargetId=0),
    # Terrain seeded with the VISIBLE table: overwritten by DEFAULT,
    # which differs at indices 8, 13 and 14.
    's06-terrain-visible': dict(m_terrainTable=VISIBLE_TABLE),
    # m_AISpeed 0xFF -> 0 (AI_SPEED_HASTED, [0x84C513]) -- pins 3d3313282.
    's07-aispeed-ff': dict(m_AISpeed=0xFF),
}
