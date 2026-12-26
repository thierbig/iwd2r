"""0x7AD3A0 CVidCell::DeleteResPaletteAffect() -- res-change palette teardown, fixed range [0].

exe (0x7AD3A0): ebx=0; three guard/delete/zero walks over
[this+0x38] pRangeTints[0] (0x7AD3A6), [this+0x5C] pRangeAdds
(0x7AD3BC), [this+0x80] pRangeLights (0x7AD3D2): nonnull -> push;
operator delete 0x7FC984 (0x7AD3AE/0x7AD3C4/0x7AD3DD); store 0 AND
zero the matching aRange*Periods[0] byte INSIDE the same guard
(0x7AD3B9 /esi+0x54/, 0x7AD3CF /esi+0x78/, 0x7AD3EB /esi+0x9C/).
A null pointer skips BOTH the free and the period zeroing.  Plain
`ret` (no stack args).

Ours (src/CVidCell.cpp DeleteResPaletteAffect, marked
#binary-identical): identical guard shapes.  operator delete is
stubbed name-matched (exe 1-arg 0x7FC984, ours sized ??3@YAXPAXI@Z)
so freed pointers compare through deterministic blk allocation.

Offsets: exe side pinned from the disassembly above; ours side
resolves &CVidCell::m_paletteAffects live from the build PDB
(layout.our_offsets, the CVidCell class -- ours' CVidImage is a
DIFFERENT class whose m_paletteAffects sits at +40 and seeding from
it leaves ours' real slots at +44 all null, an invisible-to-
EQUAL(state) vacuous run) plus the CVIDIMG_PALETTEAFFECT strides
(src/CVidPalette.h) -- the same strides the exe image carries
(0x38-0x2C == 0x0C etc.).

Sets cover, per guard arm across the three guards: all three pointers
live (3 frees, all three slots zeroed, all three period bytes 0x5A ->
0); all three null (no frees, slots stay null, period bytes stay
0x5A -- the guard also guards the period store); tints+lights live
with adds null (2 frees, tint+light periods zeroed, the ADD period
stays 0x5A -- zeroing is per-guard, not unconditional); and
lights-only (1 free, only the light period zeroes).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidCell::DeleteResPaletteAffect',
    'short': 'VidCell::DelResPalAffect',
    'exe': 0x7AD3A0,
    'ours': ('map', '?DeleteResPaletteAffect@CVidCell@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

# exe CVidCell offsets, pinned from 0x7AD3A0's own disassembly.
EXE_OFF = dict(tints=0x38, tintp=0x54, adds=0x5C, addp=0x78,
               lights=0x80, lightp=0x9C)
# CVIDIMG_PALETTEAFFECT strides (src/CVidPalette.h), added to the live
# ours-side base of m_paletteAffects.
TYP = dict(tints=0x0C, tintp=0x28, adds=0x30, addp=0x4C,
           lights=0x54, lightp=0x70)


def _off(side, pe):
    if side == 'orig':
        return dict(EXE_OFF)
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    pa = layout.our_offsets(pdb, 'CVidCell')['m_paletteAffects'][0]
    return {k: pa + v for k, v in TYP.items()}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    p1 = blk_alloc(0x10)
    p2 = blk_alloc(0x10)
    p3 = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    off = _off(side, pe)
    for k in ('tintp', 'addp', 'lightp'):
        m.uc.mem_write(this + off[k], p('<B', 0x5A))
    live = dict(tints=p1, adds=p2, lights=p3)
    for k in ('tints', 'adds', 'lights'):
        val = live[k] if inp['live'][k] else 0
        m.uc.mem_write(this + off[k], p('<I', val))

    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    return m


def _s(tints=True, adds=True, lights=True):
    return dict(live=dict(tints=tints, adds=adds, lights=lights))


SETS = {
    'delall_r0': _s(),
    'delall_null': _s(tints=False, adds=False, lights=False),
    'delall_mixed': _s(adds=False),
    'delall_lights_only': _s(tints=False, adds=False),
}
