"""0x4AD280 CPersistantEffectBurningDeath::CPersistantEffectBurningDeath(this)

Evidence docs/evidence/4AD280.md: the VC6 ctor inlines the base
constructor and stores, on `this` (0x1A bytes, all fields written):
vptr (own image), m_done +0x4 = 0, m_deleted +0x8 = 0,
m_numDamage +0xC word = 0, m_persistantType +0xE word = 1,
m_sourceID +0x10 = -1, m_counter +0x14 = 0, m_charredDegree +0x18
byte = 0xFF (CVidPalette::NO_TINT), m_charredIncrement +0x19 byte = 0.
The evidence NOTE records the historical finding this case guards: the
first port left m_persistantType at the base's 0 (fixed;
src/CGameEffect.cpp:18553, base ctor port 0x4AD250 at src/CGameEffect.cpp:18490).
Callees: none on the exe side (fully inlined); ours runs the real
CPersistantEffect base ctor (0x4AD250 port) before the derived stores --
same final bytes, coarser write sequence, hence 'void' + state verdicts.

Returns 'void' -- the contract is the object state, not EAX (the
decompile is `void`; MSVC ctor EAX residue is not part of it).

vptr_norm: TRUE -- both sides store their own image's vtable pointer at
+0; the comparison asks "was a vptr stored", not "which address".

Each set poisons the whole `this` block with a different fill byte
before the run: the ctor must overwrite every field regardless of the
initial content (a conditional or partial write diverges in the write
log, a skipped field diverges in final state against the exe's stored
values).
"""

CASE = {
    'name': 'CPersistantEffectBurningDeath::CPersistantEffectBurningDeath',
    'short': 'PersistantEffectBurningDeath::ctor',
    'exe': 0x4AD280,
    'ours': 'CPersistantEffectBurningDeath::CPersistantEffectBurningDeath',
    'convention': 'thiscall',
    'this_class': 'CPersistantEffectBurningDeath',
    'this_size': 0x1A,
    'members': (),
    'field_mapped': True,
    'extra': {},
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    this = blk_alloc(0x1A)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1A, [])
    m.set_this(0, bytes([inp['poison']]) * 0x1A)
    return m


SETS = {
    'set1-zeroed':   dict(poison=0x00),
    'set2-uninit':   dict(poison=0xCC),
    'set3-ones':     dict(poison=0xFF),
}
