"""0x57EAD0 CProjectileSunray::~CProjectileSunray -- the complete
destructor (the deleting wrapper 0x57EAB0 tails here).

Evidence (docs/evidence/57EAD0.md) + exe disasm: no branches -- the VC6
complete dtor has an SEH frame (push -1 / handler / fs:[0] chain /
state var) and stores NO vtable, then the compiler's member teardown in
reverse declaration order: CVidPalette::~CVidPalette on this+0x26C
(exe 0x7BEEE0), CVidCell::~CVidCell on this+0x192 (0x7AD0F0), then the
CProjectile base dtor 0x51E9B0 with ecx = this; unwind; bare ret.  The
trailing scalars (+0x290 m_bTransparent, +0x294 m_bRandomFrame, +0x298
m_nDuration, +0x29A m_nState) are POD: no teardown on either side.

Ours is ??1CProjectileSunray@@UAE@XZ (src/CProjectileSunray.h; empty
braces -- the members spell the teardown implicitly).

All three callees are stubbed on BOTH sides under the same names (the
bodies touch real palette/vidcell internals and the base teardown is
the 0x51E9B0 row's own business): exe literals 0x7BEEE0 / 0x7AD0F0 /
0x51E9B0, ours the map-named ??1CVidPalette@@QAE@XZ / ??1CVidCell@@QAE@XZ
/ ??1CProjectile@@UAE@XZ.  The two member-dtor stubs carry arg_masks[0]
(the c536fc0 OnList precedent): both sides pass the member subobject at
their own class offset -- exe m_animation 0x192 / m_palette 0x26C, ours
(PDB) 0x1A8 / 0x284, the standing VC6-CString-vs-MSVC-std::string base
drift -- so an interior-pointer this is masked; callee identity and
order still compare.  The base dtor's this is compared in full.

vptr_norm; one accepted residue: the exe chain stores no vtable at all
(0x57EAB0 and 0x57EAD0 both omit the VC6 vptr store), while our MSVC
complete dtor does -- zapped to a one-sided ('this',0,4,0) kept write,
so the write sequence differs and the verdict is EQUAL(state) on the
final this-region (all zeros both sides), with the compared calls
proving the aligned three-step teardown.  Complete dtor: no flags arg,
returns 'void'.
"""

CASE = {
    'name': 'CProjectileSunray::~CProjectileSunray',
    'short': 'CProjectileSunray::dtor',
    'exe': 0x57EAD0,
    'ours': '??1CProjectileSunray@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileSunray',
    'this_size': 0x2A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'vidpalette_orig': 0x7BEEE0,
              'vidpalette_ours': ('map', '??1CVidPalette@@QAE@XZ'),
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
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['vidpalette_' + side], 'conv': 'thiscall',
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
