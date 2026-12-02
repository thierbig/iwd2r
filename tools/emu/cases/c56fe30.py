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
stubbed inline_ok too, for the same MSVC2022-std::string-internals
reason as c56fdc0.  field_mapped through CProjectileAreaExplosion3 so
the leaf's eight stores are compared at each side's own offsets.  No
stack args; returns 'ptr'.

MEASURED (oracle emu --build, 2026-12-02): DIFF, and irreducible for
the same reason as c56fdc0 -- MSVC2022 inlines the compiler-generated
base ctor into the leaf (the stub never fires), so ours' inlined
std::string init stores _Myres = 15 at this+0x14 and this+0x2C where
the exe's VC6 empty strings are pure zero-fills.  Final state differs
at exactly those two capacity bytes; every semantic byte (m_pPoints =
NULL, field_30/34/35/36/44 = 0, field_38 = 0xFA, field_3C = 6,
field_40 = 0x1E), the Icewind call, and the return agree.  Report:
NEEDS-STATE (MSVC2022 inlined std::string capacity init).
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
    'extra': {'icewind_orig': 0x586A40,
              'icewind_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
              'base_ours': ('map', '??0CProjectileAreaExplosion@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'IcewindCVisualEffect::IcewindCVisualEffect',
                'kind': 'code', 'addr': addrs['icewind_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx',
                'inline_ok': True})
    if side == 'ours':
        # ours-only: the compiler-generated base default ctor writes
        # MSVC2022 std::string internals the exe side cannot mirror.
        m.add_stub({'name': 'CProjectileAreaExplosion::CProjectileAreaExplosion',
                    'kind': 'code', 'addr': addrs['base_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
