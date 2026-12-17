"""0x56FDC0 CProjectileAreaExplosion2::CProjectileAreaExplosion2(this) --
the second explosion description (animation + sound + visual effect).

Vanilla: SEH frame; zero-fills the two VC6 strings at +0x0 and +0x10
(the `mov al,[esp+3]` / `mov cl,[esp+0xb]` flag bytes read the
sub-esp scratch, which the emu stack zero-initializes -- the VC6
uninitialized-flag artifact lands as a 0 either way); calls
IcewindCVisualEffect::IcewindCVisualEffect 0x586A40 on m_visualEffect
at +0x20; then `mov byte [esi+0x2c],bl` and
`mov dword [esi+0x2e],0x7fffffff`; plain ret, eax = this.  Ours
(src/CProjectileArea.h:22) default-constructs the base and sets
field_2C = 0; field_2E = 0x7FFFFFFF.

Stubs: IcewindCVisualEffect ctor on both sides (exe 0x586A40; ours the
map name), inline_ok.  Ours' compiler-generated
CProjectileAreaExplosion::CProjectileAreaExplosion default ctor is
stubbed inline_ok as a codegen guard -- MSVC2022 INLINES it into the
leaf (it never fired in any run), so the leaf's inlined std::string
init is what executes on our side.  The two default-constructed string
members go through the string lane (CASE['strings'], exe m_pData
offsets 0x4/0x14 -> our std::string object bases 0x0/0x18): content
compared (both sides decode b'' -- the exe's zero-filled VC6 TStrings
and ours' _Myres-15 empty strings), the representation writes (the
exe's zero-fills, ours' inlined buf-pointer/_Mysize/_Myres stores)
dropped from the write-seq / final-state compare.  The leaf's own
stores -- field_2C = 0, field_2E = 0x7FFFFFFF -- compare through the
field_map at each side's own offset.  No stack args; returns 'ptr'.

MEASURED (oracle emu --build, 2026-12-03): EQUAL(layout), both sides
complete (calls 0/0 -- every callee is stubbed inline_ok or inlined;
return: both eax = this; writes orig=21 ours=25 kept 2/2, icount
35/40).  Both strings read b'' on both sides.  Before the lane
(2026-12-02) the row was DIFF/NEEDS-STATE on pure stdlib
representation: ours' inlined std::string init stores _Myres = 15 at
this+0x14 and this+0x2C where the exe's VC6 empty strings are pure
zero-fills -- the c573460 family, not a port disagreement; the lane
now carries exactly those two members and what is left (field_2C,
field_2E through the field_map) agrees in sequence and state.
"""

CASE = {
    'name': 'CProjectileAreaExplosion2::CProjectileAreaExplosion2',
    'short': 'CProjectileAreaExplosion2::ctor',
    'exe': 0x56FDC0,
    'ours': 'CProjectileAreaExplosion2::CProjectileAreaExplosion2',
    'convention': 'thiscall',
    'this_class': 'CProjectileAreaExplosion2',
    'this_size': 0x80,
    'members': ('field_2C', 'field_2E'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the two default-constructed members, exe TString
    # m_pData -> our TString (a18e52419 swapped ours to TString --
    # ours_shape marks it; ours offsets resolve LIVE in build())
    'strings': [{'orig': 0x4, 'ours': 0x0},
                {'orig': 0x14, 'ours': 0x18}],
    'extra': {'icewind_orig': 0x586A40,
              'icewind_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
              # compiler-generated base ctor: inline at the leaf,
              # so a build may have no out-of-line copy
              'base_ours': ('map?', '??0CProjectileAreaExplosion@@QAE@XZ')},
    'returns': 'ptr',
}


_EXE_STRING_PATHS = {0x4: ('m_animation',), 0x14: ('m_sound',)}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if side == 'ours':
        # ours' members are TStrings now (a18e52419): resolve the member
        # offsets LIVE from the build PDB and name the m_pData slot
        # (base+4), exactly like the exe entries
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        for entry in CASE['strings']:
            entry['ours'] = layout.nested_offset(
                pdb, 'CProjectileAreaExplosion',
                _EXE_STRING_PATHS[entry['orig']]) + 4
            entry['ours_shape'] = 'tstring'
    m.add_stub({'name': 'IcewindCVisualEffect::IcewindCVisualEffect',
                'kind': 'code', 'addr': addrs['icewind_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx',
                'inline_ok': True})
    if side == 'ours' and addrs['base_ours'] is not None:
        # ours-only: the compiler-generated base default ctor writes
        # MSVC2022 std::string internals the exe side cannot mirror.  It is
        # inlined into the leaf, so a build usually has no out-of-line copy
        # and the spec above resolves to None (nothing to hook).
        m.add_stub({'name': 'CProjectileAreaExplosion::CProjectileAreaExplosion',
                    'kind': 'code', 'addr': addrs['base_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
