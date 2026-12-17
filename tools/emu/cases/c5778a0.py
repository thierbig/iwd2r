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
block sizing are stdlib representation, not port semantics; the
string member itself goes through the string lane (MEASURED below).

MEASURED (oracle emu, 2026-12-03): EQUAL(state,layout), both sides complete
(calls 1/1 -- the base ctor's 0x100 argument agrees; return: both eax = this;
writes orig=117 ours=69 kept 4/4, icount 298/248). The two assigned members go
through the string lane (CASE['strings'], exe m_pData -> our TString (ours_shape 'tstring' since a18e52419)):
"SoPainX", "EFF_P49" read back identical from both sides.  What is left agrees
in final state: the vtable store (exe dword 0x850B70, vptr_norm), m_nRadius 300
(exe WORD +0x2AE / ours WORD +0x2BC via field_map) and the flip lane field_1 =
1 / m_dwFlags |= 0x200. Only the flip's store order differs (its m_dwFlags
before its field_1 on our side, after it in the exe) -- codegen, not a port
disagreement.  Before the lane (2026-12-02) the row was NEEDS-STATE on pure
VC6-TString vs MSVC2022-std::string representation (c575b90 family).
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
    # string lane: the assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("SoPainX" m_explosion1.m_animation, "EFF_P49"
    # m_explosion1.m_sound)
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x4F6, 'ours': 0x50C}],
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
              'newvector_ours': ('map', '??_U@YAPAXI@Z'),
              'delvector_ours': ('map', '??_V@YAXPAX@Z'),
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'ptr',
}


# exe m_pData literal -> the member it names (src/CProjectileArea.h:
# m_explosion1 /* 04E2 */, m_explosion2 /* 050E */, m_explosion3 /* 0540 */;
# VC6 TString m_pData at +4).  Ours' TString offsets resolve LIVE in
# build() (layout.nested_offset) -- the landing literals 0x4F4/0x50C/0x530/
# 0x574/0x58C drifted with the layout move (c509730 rot pattern).
_EXE_STRING_PATHS = {
    0x4E6: ('m_explosion1', 'm_animation'),
    0x4F6: ('m_explosion1', 'm_sound'),
    0x512: ('m_explosion2', 'm_animation'),
    0x544: ('m_explosion3', 'm_animation'),
    0x554: ('m_explosion3', 'm_sound'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if side == 'ours':
        # string-lane ours offsets resolve LIVE from the build PDB;
        # machine.py validates the lane ints before build() and consumes it
        # after both builds, so patching CASE here is seen by the
        # comparison (c5319a0 precedent)
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        for entry in CASE['strings']:
            entry['ours'] = layout.nested_offset(
                pdb, CASE['this_class'],
                _EXE_STRING_PATHS[entry['orig']]) + 4  # entry names m_pData
            entry['ours_shape'] = 'tstring'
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
        # ours' TString grows through vector operator new -> malloc
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['newvector_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delvector_ours'], 'conv': 'cdecl',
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
