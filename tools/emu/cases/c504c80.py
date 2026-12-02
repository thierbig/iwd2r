"""0x504C80 CMessageSaveGame::UnmarshalMessage(this, pData, dwSize)

Evidence docs/evidence/504C80.md: *(this+0xc) = *(int*)(pData + 3) and
return 1 -- the strref dword sits right after the SPEC_MSG_HEADER_LENGTH
header (ds:0x85E670 = 3); NO size or NULL check, no other reads or
writes.  MarshalMessage (0x504C40) marshals only the low byte, so the
upper three payload bytes are wire noise -- the sets seed distinct full
dword patterns to pin the unbounded dword load, not a byte load.

Expected behaviour is the exe's: the load at pData+3 ignores dwSize
entirely (set3/set4 vary it) and has no bounds check -- a "short" buffer
reads the zero bytes that follow inside the block region, which is the
deliberate no-bounds-check behaviour (set5: 3-byte buffer -> 0; set6:
5-byte buffer -> two payload bytes + zeros).  NULL pData is excluded on
purpose: both sides fault identically and the contract has no verdict
for faults.  Poisoned this+0xC proves the store happens.  Returns 'u32'
(BOOL 1 on both sides).

Vanilla body: 0x504C80 (caller 0x4F1166; vtable 0x8488A0).  Ours: map
name CMessageSaveGame::UnmarshalMessage -- BOOL (BYTE*, DWORD),
m_strRef at this+0xC (src/CMessage.h).
"""

import struct


CASE = {
    'name': 'CMessageSaveGame::UnmarshalMessage',
    'short': 'MessageSaveGame::Unmarshal',
    'exe': 0x504C80,
    'ours': 'CMessageSaveGame::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSaveGame',
    'this_size': 0x10,
    'members': ('m_strRef',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    off = ctx['off'][side]
    this = blk_alloc(0x10)
    blk = max(inp['buflen'], 8)                  # pad tiny buffers: the exe
    buf = blk_alloc(blk)                         # reads past them into zeros
    sz = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', buf, blk, 'ref'), ('dwSize', sz, 4, 'val')])
    m.set_arg('pData', 0, bytes(inp['buf']))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.set_this(off['m_strRef'], b'\xEE\xEE\xEE\xEE')   # poison: must be overwritten
    return m


def _buf(pattern, n):
    return list(pattern[i % len(pattern)] for i in range(n))


SETS = {
    'set1-distinct':   dict(buf=[0x78, 0x56, 0x34, 0x12, 0xDE, 0xAD, 0xBE, 0xEF],
                            buflen=8, dwsize=8),
    'set2-zeros':      dict(buf=[0] * 8, buflen=8, dwsize=4),
    'set3-ff':         dict(buf=[0xFF] * 8, buflen=8, dwsize=0),
    'set4-dwsize-max': dict(buf=_buf([0x11, 0x22, 0x33, 0x44], 4),
                            buflen=4, dwsize=0xFFFFFFFF),
    'set5-short-3':    dict(buf=[0xAA, 0xBB, 0xCC], buflen=3, dwsize=3),
    'set6-short-5':    dict(buf=[0xAA, 0xBB, 0xCC, 0xDD, 0xEE], buflen=5, dwsize=5),
}
