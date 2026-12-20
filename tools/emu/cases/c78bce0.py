"""0x78BCE0 CProgressBar::SetRemoteActionProgress(this, SHORT n, LONG units).

Setter shape (template for 0x78BD80/0x78BE20/0x78BEC0): the exe reads
nPlayerNum as a 16-bit signed word (`mov si, word [esp+8]`), range-checks
it signed (0x78bcec test si,si / jl; 0x78bcee cmp si,6 / jl), and stores
the dword arg at this + 0x24 + 4*nPlayerNum (normal path 0x78bd1d
`mov eax,[esp+0x10]` / `mov [edi+edx*4+0x24],eax`, ret 8).  ours
(src/CProgressBar.cpp) matches: UTIL_ASSERT guard then
`m_nRemoteActionProgress[n] = nUnits`.

The assert arm falls through in the exe (0x78bd0a-0x78bd14 still store)
while ours' UtilAssert is __declspec(noreturn) -- c46a2e0/c4022e0
precedent: assert arms are not driven.

Each p-set stores a DISTINCT value (100+idx) into its slot over the
offset-pattern fill, so a store to the wrong slot or width shows as a
final-state DIFF.  `word-width` is the deliberate probe: the argument
dword carries 0x00010005 and the exe truncates to word 5 -> slot 5;
`negval` pins that the store is a full dword (-16, not a byte/word).

`this` is filled with a dword at every 4-byte offset equal to that
offset, so pre-store state is unambiguous on both sides.
"""

CASE = {
    'name': 'CProgressBar::SetRemoteActionProgress',
    'short': 'ProgressBar::SetRemoteActionProgress',
    'exe': 0x78BCE0,
    'ours': 'CProgressBar::SetRemoteActionProgress',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nRemoteActionProgress',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x6C)
    # Every dword in the object reads back its own offset (0x00..0x68):
    # unambiguous pre-store state; the store must overwrite exactly one
    # dword of the array at +0x24.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nPlayerNum', blk_alloc(4), 4, 'val'),
                 ('nUnits', blk_alloc(4), 4, 'val')])
    for o in range(0, 0x6C, 4):
        m.uc.mem_write(this + o, o.to_bytes(4, 'little'))
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    m.set_arg('nUnits', 1, (inp['val'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    # Exe stores at this+0x24+4*n (0x78bd14/0x78bd24); ours reads the
    # same member live from the layout.
    assert off['m_nRemoteActionProgress'] == 0x24, off
    return m


SETS = {
    'p0': dict(arg=0, val=100),
    'p1': dict(arg=1, val=101),
    'p2': dict(arg=2, val=102),
    'p3': dict(arg=3, val=103),
    'p4': dict(arg=4, val=104),
    'p5': dict(arg=5, val=105),
    # Width probes.  See docstring.
    'word-width': dict(arg=0x00010005, val=0x51515151),
    'negval': dict(arg=2, val=-16),
}
