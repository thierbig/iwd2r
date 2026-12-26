"""0x78BE20 CProgressBar::SetRemoteWaiting(this, SHORT n, BOOLEAN b).

Setter shape clone of 0x78BCE0 with a BYTE store: the exe reads
nPlayerNum as a 16-bit signed word (`mov si, word [esp+8]`),
range-checks it signed (0x78be2c test si,si / jl; 0x78be2e cmp si,6 /
jl), reads the BOOLEAN arg as a single byte (0x78be5d `mov al, byte
[esp+0x10]`) and stores it at this + 0x1D + nPlayerNum (0x78be64
`mov byte [edx+edi+0x1d],al`, ret 8).  ours (src/CProgressBar.cpp)
matches: UTIL_ASSERT guard then `m_bRemoteWaiting[n] = bValue`; member
m_bRemoteWaiting[6] at +0x1D.

The assert arm falls through in the exe (0x78be4a-0x78be54 still store)
while ours' UtilAssert is __declspec(noreturn) -- c46a2e0/c4022e0
precedent: assert arms are not driven.

Each p-set stores a DISTINCT byte (200+idx) into its slot over the
offset-pattern fill, so a store to the wrong slot or width shows as a
final-state DIFF.  `word-width` probes the 16-bit arg read (0x00010005
-> slot 5); `byte-width` pins that only the arg's LOW byte is stored
(val 0x00000102 -> byte 0x02, upper bytes must not leak into the next
slot).

`this` is filled with a dword at every 4-byte offset equal to that
offset, so pre-store state is unambiguous on both sides.
"""

CASE = {
    'name': 'CProgressBar::SetRemoteWaiting',
    'short': 'ProgressBar::SetRemoteWaiting',
    'exe': 0x78BE20,
    'ours': 'CProgressBar::SetRemoteWaiting',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_bRemoteWaiting',),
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
    # byte of the array at +0x1D.
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nPlayerNum', blk_alloc(4), 4, 'val'),
                 ('bValue', blk_alloc(4), 4, 'val')])
    for o in range(0, 0x6C, 4):
        m.uc.mem_write(this + o, o.to_bytes(4, 'little'))
    m.set_arg('nPlayerNum', 0, inp['arg'].to_bytes(4, 'little'))
    m.set_arg('bValue', 1, (inp['val'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    # Exe stores at this+0x1D+n (0x78be54/0x78be64); ours reads the same
    # member live from the layout.
    assert off['m_bRemoteWaiting'] == 0x1D, off
    return m


SETS = {
    'p0': dict(arg=0, val=200),
    'p1': dict(arg=1, val=201),
    'p2': dict(arg=2, val=202),
    'p3': dict(arg=3, val=203),
    'p4': dict(arg=4, val=204),
    'p5': dict(arg=5, val=205),
    # Width probes.  See docstring.
    'word-width': dict(arg=0x00010005, val=0x51),
    'byte-width': dict(arg=2, val=0x00000102),
}
