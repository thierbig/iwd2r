"""0x4D06D0 GameSpyEncode6Bits -- 6-bit value to its base64-ish digit.

exe (jump-table form) and ours (src/CGameSpy.cpp:97,
?GameSpyEncode6Bits@@YGEE@Z): 0..25 -> 'A'..'Z', 26..51 -> 'a'..'z',
52..61 -> '0'..'9', 62 -> '+', 63 -> '/', everything else -> ' '.  The
exe masks the input itself (0x4d06d4 `and eax, 0xff`), compares
`cmp eax, 0x3f` / `ja 0x4d0829` (the space leaf), and indexes the jump
table at 0x4d0830 for 0..0x3f, one `mov al, X; ret 4` leaf per digit;
ours spells the same table as an if-chain.  Same table, same boundaries
-- no deviation papered over.

Pure leaf, no stubs, no memory traffic: the compare is the return value
('unsigned char' => AL, exe leaves/`ret 4` stdcall pop).  Sets hit both
sides of every range edge in the chain: 0/25/26, 51/52, 61/62/63, and
the past-table space leaf at 64 (first value past 0x3f) and 255 (max).
Pinned by tests/test_gamespy.cpp [gamespy] through the `uw3JE6xA`
validate answer (covers upper case, lower case and digits).
"""

import struct

CASE = {
    'name': 'GameSpyEncode6Bits',
    'short': 'GameSpyEncode6Bits',
    'exe': 0x4D06D0,
    'ours': ('map', '?GameSpyEncode6Bits@@YGEE@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'extra': {},
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u8',
}

GUARD = 4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    anchor = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'stdcall', anchor, 4,
                [('val', blk_alloc(4), 4, 'val')])
    m.set_arg('val', 0, pack('<I', inp['v']))
    return m


SETS = {
    's00-A':      {'v': 0},
    's01-Z':      {'v': 25},
    's02-a':      {'v': 26},
    's03-z':      {'v': 51},
    's04-0':      {'v': 52},
    's05-9':      {'v': 61},
    's06-plus':   {'v': 62},
    's07-slash':  {'v': 63},
    's08-space':  {'v': 64},
    's09-max':    {'v': 255},
}
