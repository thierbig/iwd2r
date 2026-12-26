"""0x5CDFC0 CInfinity::GetWorldCoordinates(sret, const CPoint& ptScreen).

sret thiscall (`ret 8`): arg0 = hidden CPoint* out, arg1 = &ptScreen.
The exe reads rViewPort {left 0x48, top 0x4C, right 0x50, bottom 0x54} and
nNewX 0x40 / nNewY 0x44 with SIGNED INCLUSIVE bounds:

- 0x5CDFC5 ebx = rViewPort.left; 0x5CDFCC cmp x, left + 0x5CDFCE jl miss;
  0x5CDFD0 cmp x, right + 0x5CDFD3 jg miss  -> x in [left, right]
- 0x5CDFD8 esi = top; 0x5CDFDD cmp y, top + jl; 0x5CDFDF cmp y, bottom +
  0x5CDFE2 jg  -> y in [top, bottom]
- hit: 0x5CDFE4-0x5CDFF0 out = {x + nNewX - left, y + nNewY - top}
- miss: 0x5CE006/09 or ecx,edx,-1 -> {-1, -1}; both arms return the sret
  pointer in EAX (0x5CDFF2 / 0x5CE001).

Ours (src/CInfinity.cpp GetWorldCoordinates) gated on
`rViewPort.PtInRect(ptScreen)` — MFC CRect::PtInRect (compat shim) is
right/bottom-EXCLUSIVE, so it drops the (right, y), (x, bottom) and
(right, bottom) seam points the exe maps.  Same defect class as
GetScreenCoordinates, whose fix (src/CInfinity.cpp, inline inclusive
compare citing the PostRender inline copy 0x5CEF63-78) this row mirrors
against the function's own body 0x5CDFCC-0x5CDFE2.  Sets B/C/D are the
seam points: pre-fix they DIFF ((-1,-1) ours vs mapped exe), post-fix
all sets EQUAL.

No stubs: the body is computation only (extra = {}).

ABI check: CPoint (compat/mfc_geometry.h) has user ctors, so BOTH images
lower the by-value return through the hidden sret slot -- the `out` block
is passed 'ref' as arg0; its writes land in the 'arg:out' lane and EAX
(sret pointer, deterministic blk) compares equal.
"""

import struct

CASE = {
    'name': 'CInfinity::GetWorldCoordinates',
    'short': 'screen->world map: inclusive rViewPort bounds, miss = (-1,-1)',
    'exe': 0x5CDFC0,
    'ours': 'CInfinity::GetWorldCoordinates',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x160,
    'members': ('nNewX', 'nNewY', 'rViewPort'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',            # sret pointer in EAX on both arms, both sides
}

SETS = {
    'A-mid':         {'vx': (100, 100, 300, 300), 'nnx': 40, 'nny': 30,
                      'px': 200, 'py': 200},
    'B-right-seam':  {'vx': (100, 100, 300, 300), 'nnx': 40, 'nny': 30,
                      'px': 300, 'py': 200},
    'C-bottom-seam': {'vx': (100, 100, 300, 300), 'nnx': 40, 'nny': 30,
                      'px': 200, 'py': 300},
    'D-corner-seam': {'vx': (100, 100, 300, 300), 'nnx': 40, 'nny': 30,
                      'px': 300, 'py': 300},
    'E-out':         {'vx': (100, 100, 300, 300), 'nnx': 40, 'nny': 30,
                      'px': 99,  'py': 100},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    if side == 'orig':
        # exe literals (verified against the listing above)
        o_nnx, o_nny, o_vp = 0x40, 0x44, 0x48
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CInfinity')

        def o1(name):
            v = off[name]
            return v if isinstance(v, int) else v[0]

        o_nnx, o_nny, o_vp = o1('nNewX'), o1('nNewY'), o1('rViewPort')
        # our header comments pin the same offsets the exe reads
        assert (o_nnx, o_nny, o_vp) == (0x40, 0x44, 0x48), \
            (o_nnx, o_nny, o_vp)

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    out = blk_alloc(8)              # hidden sret slot (arg0)
    ptb = blk_alloc(8)              # const CPoint& ptScreen (arg1)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('out', out, 8, 'ref'), ('pt', ptb, 8, 'ref')])

    left, top, right, bottom = inp['vx']
    m.uc.mem_write(this + o_vp, pack('<iiii', left, top, right, bottom))
    m.uc.mem_write(this + o_nnx, pack('<i', inp['nnx']))
    m.uc.mem_write(this + o_nny, pack('<i', inp['nny']))
    m.uc.mem_write(ptb, pack('<ii', inp['px'], inp['py']))
    return m
