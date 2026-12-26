"""0x4D0680 GameSpyDecode6Bits(pIn, pOut) [static, pure].

Three bytes to four 6-bit values (the GameSpy number encoding):
pOut[0] = pIn[0] >> 2, pOut[1] = (pIn[0] & 3) << 4 + pIn[1] >> 4,
pOut[2] = (pIn[1] & 0xf) << 2 + pIn[2] >> 6, pOut[3] = pIn[2] & 0x3f.
Straight-line, no branches, no callees (doc "Callees: None") -- so no
stubs and no control-flow flip set; the free tripwire is the 6-set
byte compare itself.

FINDING FIXED (this case + c4d0520/c4d05a0/c4d06d0 siblings): the exe
statics are __stdcall -- 0x4D06C1 `ret 8` (this function), 0x4D0599
`ret 0xC` (Rc4KeySchedule), 0x4D067A `ret 0xC` (Rc4Crypt), 0x4D07EA
`ret 4` (Encode6Bits) -- and the exe call sites clean nothing
(0x4D133D `call 0x4d0680` flows straight on to `xor esi,esi`).  Ours
declared the four helpers plain __cdecl (mangle @@YAX...), so our call
sites emitted an extra `add esp, N`.  Fixed src/CGameSpy.cpp to
__stdcall (mangles @@YGX...); the harness does not compare post-return
ESP, so this case pins the convention through the function's OWN ret
form running unmolested: each machine executes the real `ret 8` /
`ret` epilogue, and ours' body now rets 8 exactly like the exe's.

Fixture: pIn = 3-byte arg block filled from the set, pOut = 8-byte arg
block (4 written + 4 untouched: an OOB byte on either side would DIFF),
plus a 4-byte never-touched this-anchor because the harness model
requires a receiver slot.  Sets drive every mask/shift term: zeros
(all terms 0), ones (low-bit terms only), maxes (every term saturated
to 0x3f), the exact mask boundaries 0x03/0x0f/0x3f, and the shift
boundaries 0x04/0x10/0x40.  Behavior is pinned by
tests/test_gamespy.cpp [gamespy] through the validate answer.
"""

import struct

CASE = {
    'name': 'GameSpyDecode6Bits',
    'short': 'GameSpyDecode6Bits: 3 bytes -> 4 six-bit values',
    'exe': 0x4D0680,
    'ours': ('map', '?GameSpyDecode6Bits@@YGXPBEPAE@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 4,             # anchor only; the function never touches it
    'members': (),
    'extra': {},
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(4)
    inblk = blk_alloc(3)
    outblk = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'stdcall', anchor, 4,
                [('pin', inblk, 3, 'ref'), ('pout', outblk, 8, 'ref')])
    m.uc.mem_write(inblk, bytes(inp['b']))
    return m


SETS = {
    # every mask/shift term 0
    'zeros': dict(b=(0x00, 0x00, 0x00)),
    # low bits only: pIn[0]&3 = 1, pIn[1]&0xf = 1, pIn[2]&0x3f = 1
    'ones': dict(b=(0x01, 0x01, 0x01)),
    # every term saturated: all four outputs 0x3f
    'maxes': dict(b=(0xFF, 0xFF, 0xFF)),
    # exact mask boundaries: & 3 = 3, & 0xf = 0xf, & 0x3f = 0x3f
    'masks': dict(b=(0x03, 0x0F, 0x3F)),
    # shift boundaries: bit 2 of b0, bit 4 of b1, bit 6 of b2 set
    'shifts': dict(b=(0x04, 0x10, 0x40)),
    # mixed real-world triple
    'mixed': dict(b=(0xAB, 0xCD, 0xEF)),
}
