"""0x78BD80 CProgressBar::SetRemoteActionTarget(this, SHORT n, LONG units).

Setter shape clone of 0x78BCE0 (SetRemoteActionProgress): the exe reads
nPlayerNum as a 16-bit signed word (`mov si, word [esp+8]`), range-checks
it signed (0x78bd8c test si,si / jl; 0x78bd8e cmp si,6 / jl), and stores
the dword arg at this + 0x3C + 4*nPlayerNum (normal path 0x78bdbd
`mov eax,[esp+0x10]` / 0x78bdc4 `mov [edi+edx*4+0x3c],eax`, ret 8).
ours (src/CProgressBar.cpp) matches: UTIL_ASSERT guard then
`m_nRemoteActionTarget[n] = nUnits`.

The assert arm falls through in the exe (0x78bdaa-0x78bdb4 still store)
while ours' UtilAssert is __declspec(noreturn) -- c46a2e0/c4022e0
precedent: assert arms are not driven.

Each p-set stores a DISTINCT value (200+idx) into its slot over the
offset-pattern fill, so a store to the wrong slot or width shows as a
final-state DIFF.  `word-width` is the deliberate probe: the argument
dword carries 0x00010005 and the exe truncates to word 5 -> slot 5;
`negval` pins that the store is a full dword (-16, not a byte/word).

`this` is filled with a dword at every 4-byte offset equal to that
offset, so pre-store state is unambiguous on both sides.
"""

CASE = {
    'name': 'CProgressBar::SetRemoteActionTarget',
    'short': 'ProgressBar::SetRemoteActionTarget',
    'exe': 0x78BD80,
    'ours': 'CProgressBar::SetRemoteActionTarget',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nRemoteActionTarget',),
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
    # dword of the array at +0x3C.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nPlayerNum', blk_alloc(4), 4, 'val'),
                 ('nUnits', blk_alloc(4), 4, 'val')])
    for o in range(0, 0x6C, 4):
        m.uc.mem_write(this + o, o.to_bytes(4, 'little'))
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    m.set_arg('nUnits', 1, (inp['val'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    # Exe stores at this+0x3C+4*n (0x78bdb4/0x78bdc4); ours reads the
    # same member live from the layout.
    assert off['m_nRemoteActionTarget'] == 0x3C, off
    return m


SETS = {
    'p0': dict(arg=0, val=200),
    'p1': dict(arg=1, val=201),
    'p2': dict(arg=2, val=202),
    'p3': dict(arg=3, val=203),
    'p4': dict(arg=4, val=204),
    'p5': dict(arg=5, val=205),
    # Width probes.  See docstring.
    'word-width': dict(arg=0x00010005, val=0x51515151),
    'negval': dict(arg=2, val=-16),
}
