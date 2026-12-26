"""0x5D1100 CInfinity::SetViewPort(const CRect&) -- differential emu case.

exe: thiscall, ret 4, (&rRect).  Listing /tmp/task113/5D1100.asm; ours
src/CInfinity.cpp `// 0x5D1100`.  Shape:

  gate:    byte/word [this+0x2C] bWEDDemanded; zero ->
           UtilAssert(5615, "...Infinity.cpp", "FALSE", 0) 0x780C00
           and return 0 (the exe's xor eax/ret 4 tail is VC6 dead code
           behind the noreturn assert -- ours is __declspec(noreturn)
           too, so both sides terminate at the call; c5cb260 rule).
  copy:    16-byte copy of *arg1 over rViewPort [this+0x48..+0x54]
           (old left/top kept in edi/ebx, old right/bottom in frame
           locals).
  scroll:  skip iff (nCurrentX == m_ptScrollDest.x && nCurrentY ==
           m_ptScrollDest.y) [0x5D1174-0x5D1184] OR (m_ptScrollDest ==
           (-1, -1)) [0x5D1186-0x5D1197]; otherwise both halves shift
           by the viewport-origin delta: sd.x += newLeft - oldLeft,
           sd.y += newTop - oldTop (0x5D1199-0x5D11B2).  Ours' boolean
           form `if ((n != sd) && (sd.x != -1 || sd.y != -1))` is the
           same predicate -- the sets drive every row of its truth
           table (equal; plain mismatch; (-1,-1); x-equal/y-differ;
           x-equal/y-differ with sd.y==-1; x-differ with sd.x==-1).
  tail:    SetViewPosition(newLeft + nCurrentX - oldLeft,
           newTop + nCurrentY - oldTop, 1) 0x5D11F0 -- the three int
           args ARE the arithmetic check (raw compare; add order
           differs exe vs ours, values equal) -- then
           `mov byte [this+0x15F], 1` (m_bResizedViewPort, BOOLEAN
           byte both sides) and return 1.

Stubs: UtilAssert (noreturn, line + literal pointers masked --
ours asserts a different __FILE__/__LINE__, image-local drift) and
SetViewPosition (real receiver this both sides, args compared).
Fixture: members bWEDDemanded/rViewPort/nCurrentX/nCurrentY/
m_ptScrollDest/m_bResizedViewPort via ctx['off'] per side; the arg
rect planted in a ref block.
"""

CASE = {
    'name': 'CInfinity::SetViewPort',
    'short': 'viewport swap: gate, scroll-dest shift, SetViewPosition',
    'exe': 0x5D1100,
    'ours': 'CInfinity::SetViewPort',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('bWEDDemanded', 'rViewPort', 'nCurrentX', 'nCurrentY',
                'm_ptScrollDest', 'm_bResizedViewPort'),
    'field_mapped': True,
    'extra': {
        'uasrt_orig': 0x780C00,
        'uasrt_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'svp_orig': 0x5D11F0,
        'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
    },
    'returns': 'u32',
}

# fixture geometry: old rViewPort, current scroll position, arg rect.
OLD_VP = (10, 20, 650, 500)
NEW_VP = (30, 60, 700, 560)
NCURR = (100, 200)


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    rblk = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('rrect', rblk, 0x10, 'ref')])

    sd = inp.get('sd', NCURR)          # m_ptScrollDest, default == nCurrent
    m.uc.mem_write(inf + off['bWEDDemanded'], p('<I', inp.get('wed', 1)))
    m.uc.mem_write(inf + off['rViewPort'], p('<4i', *OLD_VP))
    m.uc.mem_write(inf + off['nCurrentX'], p('<2i', *NCURR))
    m.uc.mem_write(inf + off['m_ptScrollDest'], p('<2i', *sd))
    m.uc.mem_write(inf + off['m_bResizedViewPort'], p('<B', 0))
    m.uc.mem_write(rblk, p('<4i', *NEW_VP))

    # noreturn: the real 0x780C00 sprintfs and halts; the exe's
    # xor-eax/ret 4 fallback tail is VC6 dead code behind it and ours'
    # __declspec(noreturn) call ends the run at the call -- both sides
    # record terminated.  Line + literal pointers masked (ours asserts
    # its own __FILE__/__LINE__; image-local literal drift, c5cb260).
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['uasrt_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None],
                'default': {'ret': 0}})
    # SetViewPosition(int x, int y, BOOLEAN): the three args carry the
    # viewport-delta arithmetic -- THE check (raw compare, c45f6d0).
    m.add_stub({'name': 'CInfinity::SetViewPosition', 'kind': 'code',
                'addr': addrs['svp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    # bWEDDemanded == 0 -> UtilAssert, both sides terminate there
    'A-gate-assert': dict(wed=0),
    # sd == nCurrent -> no shift; SetViewPosition(120, 240, 1), ret 1
    'B-equal-noshift': dict(),
    # sd != nCurrent, no -1 -> both halves shift by (+20, +40)
    'C-plain-shift': dict(sd=(150, 250)),
    # sd == (-1,-1) -> skip even though sd != nCurrent (stays (-1,-1))
    'D-neg1-skip': dict(sd=(-1, -1)),
    # x equal, y differ, sd.y == -1 (sd.x != -1) -> shift (the OR leg)
    'E-xequal-ydiffer': dict(sd=(100, -1)),
    # x equal, y differ, sd has no -1 -> shift
    'F-xequal-ydiffer-pos': dict(sd=(100, 250)),
    # x differ, sd.x == -1 but sd.y != -1 -> still shifts (only the
    # FULL (-1,-1) pair skips)
    'G-xdiffer-halfneg1': dict(sd=(-1, 250)),
}
