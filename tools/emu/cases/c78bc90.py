"""0x78BC90 CProgressBar::GetRemoteActionProgres(this, SHORT nPlayerNum) -> LONG.

Getter shape (template for 0x78BD30/0x78BDD0/0x78BE70): the exe reads
nPlayerNum as a 16-bit signed word (`mov si, word [esp+8]`), range-checks
it signed (0x78bc9c test si,si / js; 0x78bca2 cmp si,6 / jl), and returns
the dword at this + 0x24 + 4*nPlayerNum.  ours (src/CProgressBar.cpp)
matches: UTIL_ASSERT guard then `return m_nRemoteActionProgress[n]`.

The assert arm (nPlayerNum < 0 or >= 6) calls CUtil::UtilAssert
(0x780c00), where the exe FALLS THROUGH after the call (dead code: the
real UtilAssert never returns) while ours is __declspec(noreturn).
c46a2e0/c4022e0 precedent: assert arms are not driven; both images die
on a fired assert and their fall-through UB differs by construction.
Sets here cover the reachable contract: each of the six slots plus one
width probe.

The `word-width` set is the deliberate probe: the argument dword carries
0x00010005 and the exe truncates to word 5 -> slot 5.  A full-dword index
on the ours side would read outside the 0x6c object and DIFF -- that is
the finding, not fixture noise.

`this` is filled with a dword at every 4-byte offset equal to that
offset, so any wrong member offset or scale on either side surfaces as a
ret DIFF naming the offset it actually read.
"""

CASE = {
    'name': 'CProgressBar::GetRemoteActionProgres',
    'short': 'ProgressBar::GetRemoteActionProgres',
    'exe': 0x78BC90,
    'ours': 'CProgressBar::GetRemoteActionProgres',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nRemoteActionProgress',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x6C)
    # Every dword in the object reads back its own offset (0x00..0x68),
    # so a wrong index scale or member offset is visible in the ret.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nPlayerNum', blk_alloc(4), 4, 'val')])
    for o in range(0, 0x6C, 4):
        m.uc.mem_write(this + o, o.to_bytes(4, 'little'))
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    # off['m_nRemoteActionProgress'] is 0x24 on both sides (header
    # annotation vs live PDB); the offset pattern above already overlaps
    # it -- kept explicit so the member stays a named fixture anchor.
    assert off['m_nRemoteActionProgress'] == 0x24, off
    return m


SETS = {
    'p0': dict(arg=0),
    'p1': dict(arg=1),
    'p2': dict(arg=2),
    'p3': dict(arg=3),
    'p4': dict(arg=4),
    'p5': dict(arg=5),
    # Width probe: exe reads the low word (5).  See docstring.
    'word-width': dict(arg=0x00010005),
}
