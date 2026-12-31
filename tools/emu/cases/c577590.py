"""0x577590 CProjectileBigBoulder::CProjectileBigBoulder(this) -- the flying
boulder area projectile ctor (vtable 0x850AD4), CProjectileArea tier (evidence
docs/evidence/577590.md; caller DecodeProjectile 0x51EAF0, plain `ret` at
0x5776A5).

Second read (listing 0x577590-0x5776A5 against the source): same, store for
store -- CProjectileArea(100) (push 0x64, call 0x56EDD0), vtable, [this+0x1DE]
=1 (0x5775DE), CResRef("BIGBOLDR" 0x8AF4A0) 0x78A990, SetTravelAnimation(this,
[temp],[temp+4]) 0x5775F6, m_bTravels=1 (byte, 0x5775FB), m_explosion3 bytes
0x574=1 / 0x575=0, +0x4D4=10, +0x4D8=0, +0x4DC=10, WORD +0x1D8=1, WORD
m_nRadius +0x2AE=100, WORD m_speed +0x70=7, m_fireSoundRef+0x152 =
CResRef("AM6103e" 0x8AF498), m_arrivalSoundRef+0x15E = CResRef("AM5101e"
0x8AF490), eax = this.  Two stores are the exe's EH bookkeeping, not source:
`this` into a local before the base ctor ([esp+0x10] at 0x5775AF) and a zero
into [esp+0x28] at 0x5775CF (the SEH record's first slot).  The else arm
(0x577604: field_1DE=0, m_bTravels=0, when strlen is 0) exists only in the exe:
ours folds strlen("BIGBOLDR") at compile time (no call, the arm is compiled
out), so no set can run it on both sides; the literal is const, a player can
never reach it.

Vanilla: pushes 0x64 and calls the CProjectileArea base ctor 0x56EDD0
(stubbed both sides, NOT inline_ok -- the 100 radius argument is the one
thing the stub pins); stamps the vtable; takes the strlen("BIGBOLDR")
nonzero branch (the literal lives in the image, so the zero branch is
data-unreachable): field_1DE=1, temp CResRef("BIGBOLDR") via the real
CResRef(const char*), SetTravelAnimation(temp) -- STUBBED both sides (exe
0x572080, ours ?SetTravelAnimation@CProjectileArea@@QAEXABVCResRef@@@Z),
NOT inline_ok: the exe's real callee descends malloc 0x7fc95b -> 0x7e9772
-> 0x4a3a90 and faults reading the emulator's uninitialized CRT heap, so
neither side can run it real.  The stub is the ABI witness: the exe pushes
the temp's 8 content bytes ([temp]/[temp+4], thiscall nargs 2 pop 8 --
identical shape at all five callers 0x571EEC/0x57217C/0x57464C/0x576A09/
0x5775F6), while ours (pre-fix) takes const CResRef& and receives one
pointer (thiscall nargs 1 pop 4, dereferenced at ours 0x6d9a71) -- a real
FINDING, fixed by taking CResRef by value (trivially copyable, no user
copy ctor in src/CResRef.h).  Then m_bTravels=1, m_explosion3.field_34
=1/field_35=0 (ours merges into one WORD store -- state compares, the
sequence difference is what EQUAL(state,layout) tolerates), WORD field_1D8=1,
m_nRadius=100, m_speed=7, m_nTriggerInterval=10, m_nTriggerCountdown=0,
m_nHitModulus=10, m_fireSoundRef="AM6103e" and m_arrivalSoundRef="AM5101e"
through the real CResRef temp ctor + real CResRef::operator= (un-stubbed,
un-watched: their stack temps are dropped and their member stores compare
through state); eax = this (ours: mov eax,esi at 0x6f1df1).

Ours' /GS __security_check_cookie runs for real and is invisible (reads
only, self-consistent cookie).  field_mapped through CProjectileArea: every
exe offset this ctor touches has a src comment (m_speed 0070, m_fireSoundRef
0152, m_arrivalSoundRef 015E, field_1D8/field_1DE on CProjectileSingleTarget,
m_nRadius 02AE, m_nTriggerInterval/Countdown/HitModulus/m_bTravels 04D4-04E0,
m_explosion3.field_34/35).  SETS: one -- the ctor takes no arguments and has
no drivable branches (the strlen arm is decided by image data).
"""

CASE = {
    'name': 'CProjectileBigBoulder::CProjectileBigBoulder',
    'short': 'CProjectileBigBoulder::ctor',
    'exe': 0x577590,
    'ours': 'CProjectileBigBoulder::CProjectileBigBoulder',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'sta_orig': 0x572080,
              'sta_ours': ('map',
                           '?SetTravelAnimation@CProjectileArea@@QAEXVCResRef@@@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    # Post-fix shape: both sides take CResRef by VALUE (2 content dwords).
    m.add_stub({'name': 'CProjectileArea::SetTravelAnimation',
                'kind': 'code', 'addr': addrs['sta_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 0})
    return m


SETS = {
    'set1-ctor': dict(),
}
