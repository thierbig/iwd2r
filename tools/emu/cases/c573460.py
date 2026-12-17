"""0x573460 CProjectileIceStorm::CProjectileIceStorm(this) -- the ice-storm area projectile.


Vanilla (docs/evidence/573460.md): SEH frame; base ctor 0x56EDD0 with
the pooled DWORD 0x100 at [0x84F1BC]; `mov dword [ebx],0x84FAFC`; inline CoW assigns: "IStormX"@0x8AF36C ->
m_explosion1.m_animation +0x4E2, flip +0x502; "IStormA"
@0x8AF364 -> m_explosion3.m_animation +0x540, "ARE_M04"
@0x8AF260 -> m_explosion3.m_sound +0x550, flip +0x560; BYTE
+0x574 = 1 (field_34) and BYTE +0x575 = 1 (field_35) with
+0x576 (field_36) left 0 -- the mirror image of AcidStorm's
flags; DWORD +0x4D4 = 10, +0x4D8 = 0, +0x4DC = 10000,
+0x4C0 = 100; WORD +0x1D8 = 1; WORD +0x2AE = 200.

Plain ret, eax = this.  Ours (src/CProjectile.cpp:3859): CProjectileArea(0x100), the same four string assigns and
three flips, m_explosion3.field_34/field_35 = TRUE, interval
10, countdown 0, modulus 10000, duration 100, field_1D8 = 1,
radius 200.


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

MEASURED (oracle emu, 2026-12-03): EQUAL(state,layout), both sides
complete (calls 1/1 -- the base ctor's 0x100 argument agrees; return:
both eax = this; writes orig=183 ours=105 kept 13/12, icount 460/373).
The three assigned members go through the string lane (CASE['strings'],
exe m_pData -> our TString (ours_shape 'tstring' since a18e52419)): "IStormX", "IStormA", "ARE_M04" read
back identical from both sides.  What is left agrees in final state:
the vtable store (exe dword 0x84FAFC, vptr_norm), m_nRadius exe WORD
+0x2AE / ours WORD +0x2BC via field_map, the interval/modulus/duration
DWORDs, field_1D8, the flip lanes field_1 = 1 / m_dwFlags |= 0x200 and
both flag bytes.  The store order differs (each flip stores its
m_dwFlags before its field_1 on our side, after it in the exe) and ours
fuses the two flag bytes into one WORD store 0x0101 where the exe
writes two BYTEs -- codegen, not a port disagreement.  Before the lane
(2026-12-02) the row was NEEDS-STATE on pure VC6-TString vs
MSVC2022-std::string representation (c575b90 family): both heap blocks
carried the identical first-payload dword 1869894473 ("ISto"), but the
exe's refcount-prefixed block put it at heap+1 (ptr lane 0x11001001,
capacity lane 31) while ours put it at heap+0 (ptr lane 0x11001000,
_Mysize 7, _Myres 15).
"""

CASE = {
    'name': 'CProjectileIceStorm::CProjectileIceStorm',
    'short': 'CProjectileIceStorm::ctor',
    'exe': 0x573460,
    'ours': 'CProjectileIceStorm::CProjectileIceStorm',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the three assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("IStormX" m_explosion1.m_animation, "IStormA"
    # m_explosion3.m_animation, "ARE_M04" m_explosion3.m_sound)
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x544, 'ours': 0x574},
                {'orig': 0x554, 'ours': 0x58C}],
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
