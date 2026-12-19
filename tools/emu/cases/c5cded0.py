"""0x5CDED0 CInfinity::GetSegmentPoints -- differential emu case.

exe: thiscall, ret 0x14 (ppPoints, 4 ints), never derefs this.  Listing
/tmp/task113/5CDED0.asm; ours src/CInfinity.cpp `// 0x5CDED0`.  Shape:

  swap:   `cmp a3, a5; jle` at 0x5CDEDF -- branch A (a3 > a5) swaps the
          register roles (esi/ebp = a2/a4, edi/ebx = a5/a3); branch B
          keeps them (esi/ebp = a4/a2, edi/ebx = a5/a3).  Net: nDx =
          nStartX - nEndX, nDy = nStartY - nEndY with the pairs swapped
          iff nEndY > nStartY -- ours' explicit pair swap is the same
          thing (sets A/E/F drive branch A, B/C/D/G/H branch B).
  xdir:   `test esi, esi; jge` 0x5CDF0B -- nDx < 0 negates it and sets
          the flag local to -1 (0x5CDF11), +1 otherwise.
  count:  dispatch `cmp esi, ebx; jle` 0x5CDF1B -- strict > means
          Octant0; count = (max/10 + 2) via the 0x66666667 imul +
          `sar edx,2` + sign-bit fixup (`shr eax,1f; lea edx,[edx+eax+2]`)
          -- plain C `/10 + 2` -- then count*8 bytes (sizeof POINT).
          The exe stores the count into the caller's dead a4 slot
          (0x5CDF38, arg-space reuse) and returns it from there
          (0x5CDF5D); ours keeps it in a local and returns it.  Stack
          writes are dropped from the compare, eax is the check.
  alloc:  operator new[] 0x7FC95B (cdecl caller-cleans 0x5CDF49) --
          ours names ??_U@YAPAXI@Z (c4cff70 rule); size arg compared
          raw (no mask) so count*8 is pinned.
  call:   pushes (flag, ebx=nDy, esi=nDx, edi, ebp, eax=buffer) -- last
          push is lowest address, so the octant sees (pPoints, ebp, edi,
          nDx, nDy, flag) = branch B (a2, a3) / branch A (a4, a5) --
          exactly ours' post-swap (nEndX, nEndY).  `mov [edx], eax`
          0x5CDF56 stores the buffer through *ppPoints (ref block,
          bump_new pointer identical both sides per c423210).  Octants
          stubbed raw-compare (nargs 6, pop 24): the six args ARE the
          check -- including the (ebp, edi) pair order the summary
          decode first read backwards.

Fixture: thiscall this block (never dereferenced), ppPoints ref block,
a2/a3/a4/a5 int cells planted per set.  No field_mapped members.
"""

CASE = {
    'name': 'CInfinity::GetSegmentPoints',
    'short': 'segment points: pair swap, div-by-10 count, octant dispatch',
    'exe': 0x5CDED0,
    'ours': 'CInfinity::GetSegmentPoints',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'oct0_orig': 0x5CEA70,
        'oct0_ours': ('map', '?GetPointsOctant0@CInfinity@@QAEHPAUPOINT@@HHHHH@Z'),
        'oct1_orig': 0x5CEB90,
        'oct1_ours': ('map', '?GetPointsOctant1@CInfinity@@QAEHPAUPOINT@@HHHHH@Z'),
    },
    'returns': 'u32',
}

# (nEndX, nEndY, nStartX, nStartY) = exe (a2, a3, a4, a5)


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    ppblk = blk_alloc(4)
    cells = [blk_alloc(4) for _ in range(4)]

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('pp', ppblk, 4, 'ref'),
                 ('a2', cells[0], 4, 'val'),
                 ('a3', cells[1], 4, 'val'),
                 ('a4', cells[2], 4, 'val'),
                 ('a5', cells[3], 4, 'val')])
    for name, cell in zip(('a2', 'a3', 'a4', 'a5'), cells):
        m.set_arg(name, 0, p('<i', inp[name]))

    # operator new[]: bump allocator, size arg compared raw (no mask) --
    # count*8 is part of the check (c4cff70: no arg_masks on new).
    m.add_stub({'name': 'operator_new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new'})
    # the octants are rows 1-2 themselves; stubbed here so the six
    # stack args (pPoints, nEndX, nEndY, nDx, nDy, nXDirection) carry
    # the full swap/dispatch/xdir check (raw compare, c5d1100 rule).
    m.add_stub({'name': 'CInfinity::GetPointsOctant0', 'kind': 'code',
                'addr': addrs['oct0_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::GetPointsOctant1', 'kind': 'code',
                'addr': addrs['oct1_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24, 'default': {'ret': 0}})
    return m


SETS = {
    # branch B (a3 <= a5), nDx=100 > nDy=10 -> Octant0(buf,0,0,100,10,1),
    # count 12
    'A-octant0-plain': dict(a2=0, a3=0, a4=100, a5=10),
    # branch A (a3 > a5), nDx=45 <= nDy=95 -> Octant1(buf,5,5,45,95,1),
    # count 11
    'B-octant1-swap': dict(a2=50, a3=100, a4=5, a5=5),
    # branch B, nDx=-70 -> 70 + xdir=-1; 70 > 40 -> Octant0(buf,80,0,70,
    # 40,-1), count 9
    'C-neg-dx': dict(a2=80, a3=0, a4=10, a5=40),
    # nDx == nDy -> jle takes Octant1 (pins the STRICT >), count 7
    'D-equal-boundary': dict(a2=0, a3=0, a4=50, a5=50),
    # branch A with distinct swapped pair: Octant0(buf,7,0,93,30,1),
    # count 11 -- pins (ebp, edi) = (a4, a5) order
    'E-swap-octant0': dict(a2=100, a3=30, a4=7, a5=0),
    # branch A + nDx=-90 -> 90, xdir=-1; nDy=40 -> Octant0(buf,90,10,90,
    # 40,-1), count 11
    'F-swap-neg-dx': dict(a2=0, a3=50, a4=90, a5=10),
    # nDx=9 < 10 -> count 9/10+2 = 2, 16-byte alloc (div truncation)
    'G-div-truncation': dict(a2=0, a3=0, a4=9, a5=5),
    # nDx=-70 -> 70 + xdir=-1 but 70 <= nDy=100 -> Octant1(buf,80,0,70,
    # 100,-1), count 12 (xdir=-1 into Octant1)
    'H-octant1-negdx': dict(a2=80, a3=0, a4=10, a5=100),
}
