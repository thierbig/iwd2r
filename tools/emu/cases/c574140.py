"""0x574140 CProjectileProduceFire::CProjectileProduceFire(this) -- the produce-fire area projectile.


Vanilla (docs/evidence/574140.md): SEH frame; base ctor 0x56EDD0 with
the pooled DWORD 0x100 at [0x84F1BC]; `mov dword [ebx],0x84FE08`; inline CoW assigns: "PFireX"@0x8AF3E0 ->
m_explosion1.m_animation +0x4E2, "EFF_P45"@0x8AF31C ->
m_explosion1.m_sound +0x4F2 (the only storm of the three
that gives the launch burst a sound), flip +0x502;
"PFireA"@0x8AF3D8 -> m_explosion3.m_animation +0x540,
"ARE_P03"@0x8ACA04 -> m_explosion3.m_sound +0x550, flip
+0x560; BYTE +0x574 = 1 (field_34), BYTE +0x575 = 1
(field_35), DWORD +0x578 = 750 (field_38, the density base
only this storm sets); DWORD +0x4D4 = 10, +0x4D8 = 0,
+0x4DC = 10000, +0x4C0 = 100; WORD +0x1D8 = 1; WORD +0x2AE
= 60.

Plain ret, eax = this.  Ours (src/CProjectile.cpp:3965): CProjectileArea(0x100), the same four string assigns and
three flips, m_explosion3.field_34/field_35 = TRUE and
field_38 = 750, interval 10, countdown 0, modulus 10000,
duration 100, field_1D8 = 1, radius 60.


The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
0x100 argument is compared on the call.  The visualEffect flips run
REAL on both sides (0x586A90 is a 0xC-byte POD 3-store method; ours
IcewindCVisualEffect::sub_586A90 -- stubbing it would hide the
observable).  field_mapped through CProjectileArea (m_nRadius);
vptr_norm; returns 'ptr'.  Each side's allocation chain is stubbed
with the deterministic bump allocator (exe operator new[] 0x7FC95B /
delete[] 0x7FC984; ours scalar ??2 / ??3 plus the _memcpy IAT slot
with action 'copy'), all inline_ok -- allocator identity is stdlib
representation, not port semantics (family precedent c575b90).

MEASURED (oracle emu, 2026-12-02): DIFF, both sides complete (calls
1/1 -- the base ctor's 0x100 argument agrees; return: both eax =
this; writes orig=234 ours=130 kept 108/53, icount 591/465).
No differing byte below this+0x4F5: the vtable store (exe dword
0x84FE08, vptr_norm), every scalar store (m_nRadius exe WORD +0x2AE /
ours WORD +0x2BC via field_map, the interval/modulus/duration
DWORDs, the flip lanes field_1 = 1 / m_dwFlags |= 0x200) lands below
the string band and agrees.  The divergence is pure VC6-TString vs
MSVC2022-std::string representation (c575b90 family): both heap
blocks carry the identical first-payload dword 1919501904 ("PFir"),
but the exe's refcount-prefixed block puts it at heap+1 (ptr lane
0x11001001, capacity lane 31) while ours puts it at heap+0 (ptr lane
0x11001000, _Mysize 6, _Myres 15); the exe's first string triple
writes land at this+0x4E6/0x4EA/0x4EE vs ours 0x4F4/0x504/0x508.  the 6-char
animation's NUL lane widens the heap band to 0x1000-
0x1007 + 0x1010.
First differing bytes: this 0x4F5-0x504, heap 0x1000-0x1007
(listing truncated at 8).  Report: NEEDS-STATE (VC6 TString vs
std::string representation) -- stdlib representation, not a port
disagreement; state_diff has no byte mask and field_map cannot
reconcile sub-member lanes of differently shaped string classes.
"""

CASE = {
    'name': 'CProjectileProduceFire::CProjectileProduceFire',
    'short': 'CProjectileProduceFire::ctor',
    'exe': 0x574140,
    'ours': 'CProjectileProduceFire::CProjectileProduceFire',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'newscalar_ours': ('map', '??2@YAPAXI@Z'),
              'deletescalar_ours': ('map', '??3@YAXPAX@Z'),
              'memcpy_ours': ('import', 'memcpy')},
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
    if side == 'orig':
        # the VC6 CoW path allocates through operator new[] 0x7FC95B
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        # ours' std::string grows through scalar operator new -> malloc
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newscalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['deletescalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        # operator= copies through the VCRUNTIME140 _memcpy IAT slot
        # (thunk 0xBC5F75); the exe inlines rep movsd
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
