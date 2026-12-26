"""0x78BDD0 CProgressBar::GetRemoteWaiting(this, SHORT nPlayerNum) -> BOOLEAN.

Getter shape, cloned from c78bc90 (full shape rationale there): exe reads
nPlayerNum as a 16-bit signed word (0x78bdd1), range-checks signed
(0x78bdd9 test si,si / js; 0x78bdde cmp si,6 / jl), and returns the BYTE
at this + 0x1d + nPlayerNum via `mov al` (0x78be00/0x78be0c) -- upper
eax is whatever the caller left; the machine starts registers clean on
both sides, so 'u32' comparison is well-defined.  ours matches
(src/CProgressBar.cpp, m_bRemoteWaiting[n]).

Assert arm calls CUtil::UtilAssert and falls through (exe UB, dead in
practice) -- c46a2e0 precedent, not driven.  `word-width` probes the
word truncation.  The byte array at +0x1d is planted explicitly (100+i)
on top of the offset pattern so each slot reads a distinct value.
"""

CASE = {
    'name': 'CProgressBar::GetRemoteWaiting',
    'short': 'ProgressBar::GetRemoteWaiting',
    'exe': 0x78BDD0,
    'ours': 'CProgressBar::GetRemoteWaiting',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_bRemoteWaiting',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x6C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nPlayerNum', blk_alloc(4), 4, 'val')])
    for o in range(0, 0x6C, 4):
        m.uc.mem_write(this + o, o.to_bytes(4, 'little'))
    base = off['m_bRemoteWaiting']
    assert base == 0x1D, off
    for i in range(6):
        m.uc.mem_write(this + base + i, bytes([100 + i]))
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    return m


SETS = {
    'p0': dict(arg=0),
    'p1': dict(arg=1),
    'p2': dict(arg=2),
    'p3': dict(arg=3),
    'p4': dict(arg=4),
    'p5': dict(arg=5),
    'word-width': dict(arg=0x00010005),
}
