"""0x5778A0 CProjectileSymbolOfDeath::CProjectileSymbolOfDeath(this) --
the symbol-of-death area projectile (first-explosion shape).

Vanilla (docs/evidence/5778A0.md): SEH frame; base ctor 0x56EDD0 with
the pooled DWORD 0x100 at [0x84F1BC]; `mov dword [ebx],0x850B70` (the
leaf vtable); inline strlen of "SoPainX"@0x8ACC14 (= 7) feeding a VC6
CoW assign through the inlined UnknownContainer_Grow 0x44BC20 into
m_explosion1.m_animation at this+0x4E2; same with "EFF_P49"@0x8ACC0C
into m_explosion1.m_sound at this+0x4F2; `lea ecx,[ebx+0x502]; push 1;
call 0x586A90` (m_explosion1.m_visualEffect copy-from-back TRUE);
`mov word [ebx+0x2ae],0x12c` (m_nRadius 300, overriding the base's
0x100); plain ret, eax = this.  Ours (src/CProjectile.cpp:4705):
CProjectileArea(0x100), m_explosion1.m_animation = "SoPainX",
m_explosion1.m_sound = "EFF_P49",
m_explosion1.m_visualEffect.sub_586A90(TRUE), m_nRadius = 300.

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
0x100 argument is compared on the call.  The visualEffect flip runs
REAL on both sides (0x586A90 is a 0xC-byte POD 3-store method with no
allocation; ours IcewindCVisualEffect::sub_586A90 -- stubbing it would
hide the observable or record a drifted 'blk+0x502' vs ours lane).
field_mapped through CProjectileArea (m_nRadius); vptr_norm; returns
'ptr'.

Each side's allocation chain is stubbed or the CRT walks unmapped
bookkeeping (measured family precedent c575b90: orig
UC_ERR_READ_UNMAPPED under VC6 operator new[] 0x7FC95B; ours faults
through std::string operator= -> ??2@YAPAXI@Z -> malloc and then the
unbound VCRUNTIME140 _memcpy IAT slot).  Allocators stubbed with the
deterministic bump allocator on each side (exe operator new[] 0x7FC95B
/ delete[] 0x7FC984; ours scalar ??2 / ??3) and ours' memcpy through
the IAT with action 'copy', all inline_ok: allocator identity and
block sizing are stdlib representation, not port semantics; the state
diff below documents the string representation divergence they serve.

MEASURED (oracle emu, 2026-12-02): DIFF, both sides complete (calls
1/1 -- the base ctor's 0x100 argument agrees; return: both eax = this;
icount 298/248).  Semantic bytes agree: the vtable store (exe dword
0x850B70, vptr_norm), m_nRadius 300 (exe WORD +0x2AE / ours WORD
+0x2BC via field_map), and the visualEffect flip -- exe field_1=1 /
m_dwFlags|=0x200 through real 0x586A90 at +0x502, ours through real
IcewindCVisualEffect::sub_586A90 (field_1 @+0x525, m_dwFlags @+0x52C)
-- none of these lanes appear in the final-state diff.  The
divergence is pure VC6-TString vs MSVC2022-std::string representation
(same family as c575b90): both heap blocks carry the identical
"SoPainX\\0" payload dword 1632661331, but the exe's refcount-prefixed
block puts it at heap+1 (ptr = 0x11001001, capacity lane 31) while
ours puts it at heap+0 (ptr = 0x11001000, _Mysize 7, _Myres 15); the
exe's string triple writes land at this+0x4E6/0x4EA/0x4EE vs ours
0x4F4/0x504/0x508.  First differing bytes: this 0x4F5-0x504, heap
0x1000-0x1007 (listing truncated at 8).  Report: NEEDS-STATE (VC6
TString vs std::string representation) -- stdlib representation, not
a port disagreement; state_diff has no byte mask and field_map cannot
reconcile sub-member lanes of differently shaped string classes.
"""

CASE = {
    'name': 'CProjectileSymbolOfDeath::CProjectileSymbolOfDeath',
    'short': 'CProjectileSymbolOfDeath::ctor',
    'exe': 0x5778A0,
    'ours': 'CProjectileSymbolOfDeath::CProjectileSymbolOfDeath',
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
