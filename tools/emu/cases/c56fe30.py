"""0x56FE30 CProjectileAreaExplosion3::CProjectileAreaExplosion3(this) --
the third explosion description (the lingering-burn one).

Vanilla: same head as 0x56FDC0 (SEH frame, zero-filled VC6 strings at
+0x0/+0x10 -- the flag bytes read sub-esp scratch, zero in the emu;
IcewindCVisualEffect ctor 0x586A40 on +0x20), then the leaf: dwords
+0x2c and +0x30 zero, bytes +0x34/+0x35/+0x36/+0x44 zero, dwords
+0x38 = 0xfa (250), +0x3c = 6, +0x40 = 0x1e (30); plain ret, eax =
this.  Ours (src/CProjectileArea.h:53) sets m_pPoints = NULL and the
same constants.

Stubs: IcewindCVisualEffect ctor on both sides (exe 0x586A40; ours the
map name), inline_ok; ours' compiler-generated
CProjectileAreaExplosion::CProjectileAreaExplosion default ctor
stubbed inline_ok as a codegen guard (MSVC2022 INLINES it into the
leaf; it never fired in any run), for the same reason as c56fdc0.
The two default-constructed string members inherited from
CProjectileAreaExplosion go through the string lane (CASE['strings'],
exe m_pData offsets 0x4/0x14 -> our std::string object bases
0x0/0x18) exactly as c56fdc0: content compared, representation writes
dropped.  field_mapped through CProjectileAreaExplosion3 so the
leaf's eight stores are compared at each side's own offsets.  No
stack args; returns 'ptr'.

MEASURED (oracle emu --build, 2026-12-03): EQUAL(state,layout), both
sides complete (calls 0/0; return: both eax = this; writes orig=28
ours=31 kept 9/8, icount 42/46).  Both strings read b'' on both
sides.  The sequence delta is MSVC codegen on the leaf: ours fuses
the field_34/field_35 byte stores into one WORD store (the exe writes
three BYTEs +0x34/+0x35/+0x36, ours a WORD + a BYTE) and orders
field_38/field_3C ahead of the field_44 byte (exe order: all four
bytes first) -- same bytes, same values, same final state (the
c573460 fused-flag-bytes note).  Before the lane (2026-12-02) the row
was DIFF/NEEDS-STATE for the same c56fdc0 reason -- ours' inlined
std::string init stored _Myres = 15 at this+0x14 and this+0x2C where
the exe's VC6 empty strings are pure zero-fills (the c573460 family,
not a port disagreement); the lane carries exactly those two members
and what is left (m_pPoints, field_30/34/35/36/38/3C/40/44 through
the field_map) agrees in state.
"""

CASE = {
    'name': 'CProjectileAreaExplosion3::CProjectileAreaExplosion3',
    'short': 'CProjectileAreaExplosion3::ctor',
    'exe': 0x56FE30,
    'ours': 'CProjectileAreaExplosion3::CProjectileAreaExplosion3',
    'convention': 'thiscall',
    'this_class': 'CProjectileAreaExplosion3',
    'this_size': 0x80,
    'members': ('m_pPoints', 'field_30', 'field_34', 'field_35',
                'field_36', 'field_38', 'field_3C', 'field_40', 'field_44'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: the two inherited default-constructed members, exe
    # TString m_pData -> our TString (a18e52419 swapped ours to
    # TString -- ours_shape marks it; ours offsets resolve LIVE in
    # build())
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
