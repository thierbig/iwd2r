"""0x57CE80 CProjectile850F9C::~CProjectile850F9C -- the complete
destructor (the deleting wrapper 0x57CE60 tails here).

Evidence (docs/evidence/57CE80.md) + exe disasm: no branches --
`mov dword ptr [ecx], 0x850F9C` (vtable store), then the compiler's
member teardown in reverse declaration order: CVidBitmap::~CVidBitmap on
this+0x26C (the exe inlines VC6 member dtors as __thiscall calls to the
out-of-line complete dtor 0x7B2DB0), CVidCell::~CVidCell on this+0x192
(0x7AD0F0), then the CProjectile base dtor 0x51E9B0 with ecx = this;
bare ret.  The trailing members (+0x32E IcewindCVisualEffect and the
BYTE/WORD scalars) are POD: no teardown on either side.

Ours is ??1CProjectile850F9C@@UAE@XZ (src/CProjectile850F9C.h; empty
braces -- the same members spell the same teardown implicitly).

All three callees are stubbed on BOTH sides under the same names (the
bodies touch vidcell/vidbitmap internals and the base teardown is the
0x51E9B0 row's own business): exe literals 0x7B2DB0 / 0x7AD0F0 /
0x51E9B0, ours the map-named ??1CVidBitmap@@QAE@XZ / ??1CVidCell@@QAE@XZ
/ ??1CProjectile@@UAE@XZ.  The two member-dtor stubs carry arg_masks[0]
(the c536fc0 OnList precedent): both sides pass the member subobject at
their own class offset -- exe m_glow 0x192 / field_26C 0x26C, ours
(PDB) 0x1A8 / 0x284, the standing VC6-CString-vs-MSVC-std::string base
drift -- so an interior-pointer this normalizes differently and is
masked; callee identity and order still compare.  The base dtor's this
is compared in full.

vptr_norm; one accepted residue: the exe chain stores no vtable at all
(0x57CE60 and 0x57CE80 both omit the VC6 vptr store), while our MSVC
complete dtor does -- zapped to a one-sided ('this',0,4,0) kept write,
so the write sequence differs and the verdict is EQUAL(state) on the
final this-region (all zeros both sides), with the compared calls
proving the aligned three-step teardown.  Complete dtor: no flags arg,
returns 'void'.
"""

CASE = {
    'name': 'CProjectile850F9C::~CProjectile850F9C',
    'short': 'CProjectile850F9C::dtor',
    'exe': 0x57CE80,
    'ours': '??1CProjectile850F9C@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile850F9C',
    'this_size': 0x340,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'vidbitmap_orig': 0x7B2DB0,
              'vidbitmap_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
              'vidcell_orig': 0x7AD0F0,
              'vidcell_ours': ('map', '??1CVidCell@@QAE@XZ'),
              'base_orig': 0x51E9B0,
              'base_ours': ('map', '??1CProjectile@@UAE@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['vidbitmap_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vidcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CProjectile::~CProjectile', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0})
    return m


SETS = {
    'set1-default': dict(),
}
