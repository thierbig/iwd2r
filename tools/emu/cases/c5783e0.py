"""0x5783E0 CProjectileSingleTarget::~CProjectileSingleTarget -- the
complete destructor (the deleting wrapper 0x5780F0 tails here).

Evidence (docs/evidence/5783E0.md) + exe disasm: store the vtable
(0x850CAC) at +0, then the compiler's member teardown: if *(this+0x192)
(m_animation) non-null, CVidCell::~CVidCell on that pointer (0x7AD0F0)
then operator delete of it (0x7FC984); if *(this+0x196) (m_shadow)
non-null, the same pair; then unconditional CVidBitmap::~CVidBitmap
(0x7B2DB0) and CVidPalette::~CVidPalette (0x7BEEE0) on the member
subobjects, then the CProjectile base dtor 0x51E9B0 with ecx = this.
m_visualEffect (IcewindCVisualEffect) is trivial on both sides: no
teardown.  Ours is ??1CProjectileSingleTarget@@UAE@XZ
(src/CProjectileSingleTarget.cpp:115): the same two NULL-checked
`delete m_animation / delete m_shadow` spelled in the body, the bitmap
and palette members torn down implicitly after it, base dtor last.

Stubs on BOTH sides under the same names: CVidCell::~CVidCell
(exe 0x7AD0F0 / ours ??1CVidCell@@QAE@XZ -- non-virtual dtor in both,
so `delete` is a direct dtor call plus a free; the cell pointer VALUE
is the same address both sides, so the stub's this is compared in
full, no mask), operator delete ('free' action; exe 0x7FC984 unsized,
ours the C++14 sized ??3@YAXPAXI@Z under the same name with nargs 1 --
only the pointer is captured, the size arg is not the observable; the
c579de0 precedent), CVidBitmap::~CVidBitmap and
CVidPalette::~CVidPalette with arg_masks[0] (the c536fc0 precedent:
both sides pass the member subobject at their own offset -- exe
0x1E2/0x19A, ours (PDB) 0x1F8/0x1B0, the standing VC6-CString-vs-MSVC-
std::string base drift), and the base dtor unmasked (single
inheritance: base subobject at +0 both sides).

vptr_norm (the exe stores 0x850CAC, ours our own vtable -- symmetric
zapped vptr writes).  Four sets: both cell pointers null (delete arms
skipped), both pointing at live blocks (dtor + free of each), and each
one alone (the two NULL guards 0x57840A / 0x57842C are independent).
Second read (2026-12-30), listing 0x5783E0-0x57847F against
src/CProjectileSingleTarget.cpp:115: same, store for store, call for
call (vtable, m_animation +0x192, m_shadow +0x196, CVidBitmap +0x1E2,
CVidPalette +0x19A, base 0x51E9B0).  Not tested: the bodies of the five
callees (stubs).
Complete dtor: no flags arg, returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileSingleTarget::~CProjectileSingleTarget',
    'short': 'CProjectileSingleTarget::dtor',
    'exe': 0x5783E0,
    'ours': '??1CProjectileSingleTarget@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileSingleTarget',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'vidcell_orig': 0x7AD0F0,
              'vidcell_ours': ('map', '??1CVidCell@@QAE@XZ'),
              'del_orig': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAXI@Z'),
              'vidbitmap_orig': 0x7B2DB0,
              'vidbitmap_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
              'vidpalette_orig': 0x7BEEE0,
              'vidpalette_ours': ('map', '??1CVidPalette@@QAE@XZ'),
              'base_orig': 0x51E9B0,
              'base_ours': ('map', '??1CProjectile@@UAE@XZ')},
    'returns': 'void',
}

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    # m_animation / m_shadow: exe this+0x192/0x196 (frozen listing
    # literals); ours resolves LIVE from the build PDB -- the landing
    # literals 0x1a8/0x1ac drifted +0xC with the layout move (c509730 rot
    # pattern), so the dtor's NULL guards fire on the right members.
    if side == 'orig':
        anim_off, shadow_off = 0x192, 0x196
    else:
        import layout
        st = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                CASE['this_class'])
        anim_off, shadow_off = st['m_animation'][0], st['m_shadow'][0]
    which = inp['live']                       # False, True, 'anim', 'shadow'
    if which:
        anim = blk_alloc(0x100) if which in (True, 'anim') else 0
        shadow = blk_alloc(0x100) if which in (True, 'shadow') else 0
        if anim:
            m.set_this(anim_off, struct.pack('<I', anim))
        if shadow:
            m.set_this(shadow_off, struct.pack('<I', shadow))
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vidcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free'})
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['vidbitmap_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['vidpalette_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CProjectile::~CProjectile', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m


SETS = {
    'set1-null-cells': dict(live=False),
    'set2-live-cells': dict(live=True),
    # second read (2026-12-30): each guard on its own -- 0x578404 reads
    # +0x192 and 0x578426 reads +0x196, one delete per pointer
    'set3-animation-only': dict(live='anim'),
    'set4-shadow-only': dict(live='shadow'),
}
