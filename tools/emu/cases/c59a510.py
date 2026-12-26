"""0x59A510 CGameObjectArrayEntry::CGameObjectArrayEntry(void), differential
emu.

Trivial 12-byte entry ctor (CGameObjectArray.cpp:46).  exe body 0x59A510-
0x59A52F is pure inline stores with NO calls: zero m_shareCounts[3] (word @0
+ byte @2), zero m_denyCounts[3] (word @3 + byte @5), then m_objectId word
@6 = -1 and the union m_objectIntPtr dword @8 = -1, returns this in eax.
Ours uses two 3-byte memsets that must lower to the same stores.  The this
buffer is poison-seeded 0xCC so every zero / -1 is a proven write, not an
ambient one.  No callees on either side (free tripwire, Task 184: no
stubs), pack(2) so all offsets are byte-exact on both sides.
"""

import struct

CASE = {
    'name': 'CGameObjectArrayEntry::CGameObjectArrayEntry',
    'short': 'ctor(void)',
    'exe': 0x59A510,
    'ours': ('map', '??0CGameObjectArrayEntry@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObjectArrayEntry',
    'this_size': 12,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 12, [])
    # poison so the 0/0xFF writes are all proven
    m.uc.mem_write(this, b'\xcc' * 12)
    return m


SETS = {
    'ctor': {},
}
