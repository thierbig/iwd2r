"""Emulation case for IcewindMisc::sub_584610 (direction -> offset point).

CPoint sub_584610(int nDirection)

A pure jump-table switch, no calls anywhere in the covered range:

  exe 0x584610:  mov eax,[esp+8]; cmp eax,0xf; ja 0x584744 (default)
                 jmp [eax*4 + 0x58476c]  -> 16 arms 0x584624..0x584743
  each arm:  mov eax,[esp+4]; mov [eax],x; mov [eax+4],y; ret
  (arg1 [esp+4] = the hidden CPoint return buffer the caller passes,
   arg2 [esp+8] = nDirection; VC6 returns an 8-byte MFC class through
   memory, so the exe's signature is cdecl (CPoint* out, int nDir))
  ours ?sub_584610@IcewindMisc@@SA?AVCPoint@@H@Z compiles to the same
  ABI: hidden out-ptr [ebp+8], nDirection [ebp+0xC], jump table at
  0x86d51c, arms identical except the default (see below).  The case
  passes the same out-ptr to both sides, so EAX (= out-ptr on both
  sides) and the 8-byte out-ptr write must match per set.

The default arm is NOT exercised: it is fatal on both sides.  Exe
0x584744 pushes (0x39, file, "FALSE", 0) and calls the assert logger
0x780C00, whose tail jmps the shared fatal-exit tail 0x7e9bb9 (push
0xa; call 0x7f2b6e; push 0x16; call 0x7f2cc1; push 3; call 0x7e9dee =
exit(3)); the (0,0) store at 0x58475E is unreachable dead code.  Ours
0x86d506 calls CUtil::UtilAssert (SuspendThreads/ShutDown/abort,
noreturn -- the compiled default arm has no fallthrough ret at all,
just the alignment nop before the jump table).  Asserting FALSE is
fatal either way; running it would need emulated assert-shutdown
machinery on both sides, so the compared surface is the 16 in-range
arms (all the behaviour the game can reach with a valid direction).

Fixtures: an 8-byte out-point blob and the nDirection value cell; no
stubs and no IAT kits -- neither side calls anything in the covered
range.
"""
import struct

CASE = {
    'name': 'IcewindMisc::sub_584610', 'short': 'sub_584610',
    'exe': 0x584610,
    'ours': ('map', '?sub_584610@IcewindMisc@@SA?AVCPoint@@H@Z'),
    'convention': 'cdecl', 'returns': 'void',
    'this_class': 'IcewindMisc', 'this_size': 0,
    'members': (), 'field_mapped': False, 'vptr_norm': True,
    'extra': {},
}

# The exe's arm table, read off the listing (x, y) per direction index
# 0..15 -- the case lets each side run its own table and compares the
# writes, so this dict is documentation, not fixture input.
ARMS = (
    (0, 20), (-10, 18), (-19, 14), (-25, 8),
    (-20, 0), (-25, -8), (-19, -14), (-10, -18),
    (0, -20), (10, -18), (19, -14), (25, -8),
    (20, 0), (25, 8), (19, 14), (10, 18),
)

SETS = {('dir%d' % i): dict(nDir=i) for i in range(16)}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    PT = blk_alloc(8)        # hidden CPoint return buffer (arg 1)
    cell_nd = blk_alloc(4)   # 'val' push: nDirection
    THISD = blk_alloc(0x10)  # dummy this (cdecl free fn; Machine wants one)
    m = Machine(side, pe, addrs[side], CASE['convention'], THISD, 0x10,
                [('pt', PT, 8, 'ref'), ('ndir', cell_nd, 4, 'val')])
    m.uc.mem_write(cell_nd, pack('<i', inp['nDir']))
    return m
