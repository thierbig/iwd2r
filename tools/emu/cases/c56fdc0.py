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
stubbed inline_ok as well -- ours' MSVC2022 std::string writes
_Mysize/_Myres into the string members, which the exe's byte-remapped
zero-fills cannot mirror (VC6 std::string is 0x10 bytes, MSVC2022's
0x18; the field_map covers only the shared 0x10), so the case measures
the leaf's own stores.  field_mapped through CProjectileAreaExplosion2
so field_2C/field_2E are compared at each side's own offset.  No stack
args; returns 'ptr'.

MEASURED (oracle emu --build, 2026-12-02): DIFF, and irreducible -- the
base-ctor stub never fires because MSVC2022 INLINES the compiler-
generated CProjectileAreaExplosion default ctor into the leaf (ours'
call log holds only the IcewindCVisualEffect call), so ours' inlined
std::string init stores _Myres = 15 at this+0x14 and this+0x2C while
the exe writes nothing there (VC6 empty strings are pure zero-fills).
final state differs at exactly those two capacity bytes; every
semantic byte (string terminators/lengths, field_2C = 0, field_2E =
0x7FFFFFFF), the Icewind call, and the return agree.  Report:
NEEDS-STATE (MSVC2022 inlined std::string capacity init) -- stdlib
representation, not a port disagreement; no case-side lever exists
(state_diff has no byte mask; field_map remaps exe writes only).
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
