"""0x78BD30 CProgressBar::GetRemoteActionTarget(this, SHORT nPlayerNum) -> LONG.

Getter shape, cloned from c78bc90 (full shape rationale there): exe reads
nPlayerNum as a 16-bit signed word (0x78bd31), range-checks signed
(0x78bd39 test si,si / js; 0x78bd3e cmp si,6 / jl), and returns the dword
at this + 0x3c + 4*nPlayerNum (0x78bd60/0x78bd6c).  ours matches
(src/CProgressBar.cpp, m_nRemoteActionTarget[n]).

Assert arm calls CUtil::UtilAssert and falls through (exe UB, dead in
practice) -- c46a2e0 precedent, not driven.  `word-width` probes that
the exe truncates 0x00010005 to word 5 while a full-dword index on the
ours side would DIFF.  Every dword of `this` reads back its own offset,
so a wrong scale/offset surfaces as a ret DIFF naming what was read.
"""

CASE = {
    'name': 'CProgressBar::GetRemoteActionTarget',
    'short': 'ProgressBar::GetRemoteActionTarget',
    'exe': 0x78BD30,
    'ours': 'CProgressBar::GetRemoteActionTarget',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nRemoteActionTarget',),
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
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    assert off['m_nRemoteActionTarget'] == 0x3C, off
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
