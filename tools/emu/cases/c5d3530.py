"""0x5D3530 CScreenChapter::OnKeyDown, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 17 of the 19
basic blocks of the original.
The two misses are one arm, the exe's inlined GetCurrentVideoMode NULL
path (CChitin.cpp:2505 returns NULL; the exe merged return-NULL and the
PrintScreen deref into je 0x5d3587, xor ecx,ecx, fault at mov edx,[ecx]
0x5d3589). 0x5d3587 counts only by faulting inside the block -- an
ERROR verdict, which the case gate forbids -- and 0x5d3591 is the
instruction after the vtable call, dead because the fault happens
before the call.

Out of contract: search draws with nKeysFlags >= 7 walk past the
5-entry m_pVirtualKeysFlags array. The exe then reads its own following
members (exe +0x134..) while ours reads our layout, whose two unmapped
padding bytes at +0x136/+0x137 surface as 0xa5 stub args; ours stays
2 entries behind the exe from there on. Real input never passes more
than CSCREENCHAPTER_VIRTUAL_KEYS (5) flags, and for nKeysFlags <= 5 the
sides pass byte-identical values iteration by iteration (checked with
/tmp/w-p3-emu-w129/probe5d3530c.py). 'array-boundary' proves the full
in-contract sweep. This is the known CScreenChapter layout divergence
(+2 CKeyInfo alignment, +4 before m_pMainPanel) on out-of-contract
input, not a source difference; RULES.md forbids reshaping the struct
to close it.
"""
import world

CASE = world.case(0x5D3530, 140, 'CScreenChapter', 'CScreenChapter::OnKeyDown')

SETS = {
    'draw-0': {'seed': 5, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
    'draw-1': {'seed': 602, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 117}},
    'draw-2': {'seed': 10, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 48}},
    'draw-3': {'seed': 30, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 77}},
    'draw-4': {'seed': 0, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 48}},
    'no-keys': {'seed': 5, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 0}},
    'handled': {'seed': 5, 'set': {'OnKeyDown#0.ret': 1, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 9}},
    'return-hosting': {'seed': 5, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 13}},
    'snapshot': {'seed': 5, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 1, 'this.m_pVirtualKeysFlags[0]': 44}},
    'array-boundary': {'seed': 7, 'set': {'OnKeyDown#0.ret': 0, 'arg0': 5, 'this.m_pVirtualKeysFlags[0]': 9}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
