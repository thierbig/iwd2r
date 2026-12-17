"""0x573600 CProjectileFieryCloud::CProjectileFieryCloud(this) -- the fiery-cloud area projectile.


Vanilla (docs/evidence/573600.md): SEH frame; base ctor 0x56EDD0 with
the pooled DWORD 0x100 at [0x84F1BC]; `mov dword [ebx],0x84FB98`; DWORD +0x65E = 0 first -- the leaf's own first-member zero
store, kept per the i064 ruling (52CA10); "ICloudX"
@0x8AF38C + "EFF_M40"@0x8AF384 into the first description
(+0x4E2), flip; "ICloudR"@0x8AF37C into the second (+0x50E,
no sound), flip, BYTE +0x53A = 1, BYTE +0x53C = 0xD;
"ICloudA"@0x8ACBDC + "ARE_M05"@0x8AF374 into the third
(+0x540), flip, BYTE +0x574 = 1, BYTE +0x575 = 1, +0x578 =
0x5DC (field_38 1500), BYTE +0x584 = 1 (field_44); +0x4C0 =
1050 (0x41A); WORD +0x1D8 = 1; WORD +0x2AE = 100.

Plain ret, eax = this.  Ours (src/CProjectile.cpp:3878): field_65E = 0 first, then CProjectileArea(0x100) -- same
order as the exe -- the three descriptions with field_2C/
field_2E on the second and field_34/field_35/field_38 = 1500/
field_44 on the third, duration 1050, field_1D8 = 1, radius
100.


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

MEASURED (oracle emu, 2026-12-03): EQUAL(state,layout), both sides complete
(calls 1/1 -- the base ctor's 0x100 argument agrees; return: both eax = this;
writes orig=293 ours=161 kept 17/16, icount 740/592). The five assigned members
go through the string lane (CASE['strings'], exe m_pData -> our TString (ours_shape 'tstring' since a18e52419)):
"ICloudX", "EFF_M40", "ICloudR" (the second description +0x50E), "ICloudA",
"ARE_M05" read back identical from both sides.  What is left agrees in final
state: field_65E = 0, the vtable store (exe dword 0x84FB98, vptr_norm), the
three flip lanes field_1 = 1 / m_dwFlags |= 0x200, the second description's
field_2C = 1 / field_2E = 0xD, m_explosion3's flag bytes field_34 / field_35 =
1, field_38 = 1500, field_44 = 1, m_nDuration 1050, field_1D8 and m_nRadius 100
(exe WORD +0x2AE / ours WORD +0x2BC via field_map). The store order differs and
both sides make every store: the exe zeros field_65E (exe +0x65E) before its
vtable store where ours stores the vtable first and field_65E second (ours
+0x69C via field_map); The store order differs (each flip stores its m_dwFlags
before its field_1 on our side, after it in the exe, and ours hoists field_1D8
and m_nRadius ahead of the DWORDs) and ours fuses the two flag bytes into one
WORD store 0x0101 where the exe writes two BYTEs -- codegen, not a port
disagreement.  Before the lane (2026-12-02) the row was NEEDS-STATE on pure
VC6-TString vs MSVC2022-std::string representation (c575b90 family).
"""

CASE = {
    'name': 'CProjectileFieryCloud::CProjectileFieryCloud',
    'short': 'CProjectileFieryCloud::ctor',
    'exe': 0x573600,
    'ours': 'CProjectileFieryCloud::CProjectileFieryCloud',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_nRadius',),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the assigned members, exe TString m_pData -> our
    # TString ours_shape 'tstring' ("ICloudX" m_explosion1.m_animation, "EFF_M40"
    # m_explosion1.m_sound, "ICloudR" the second description +0x50E, "ICloudA"
    # m_explosion3.m_animation, "ARE_M05" m_explosion3.m_sound)
    'strings': [{'orig': 0x4E6, 'ours': 0x4F4},
                {'orig': 0x4F6, 'ours': 0x50C},
                {'orig': 0x512, 'ours': 0x530},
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
