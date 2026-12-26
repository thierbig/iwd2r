"""0x4F7470 CMessageHandler::CMessageHandler -- ctor.

Exe 0x4F7470: `push 0xa; call 0x7fb239` (CPtrList_Construct(10),
building the embedded m_messageList CPtrList base at +0..+0x18), then
vtable 0x84d478 at +0 (0x4F747A), byte +0x1C = 0 (0x4F7480,
m_bLastArbitrationLockStatus), `mov eax,esi` (0x4F7484) and `ret`
(0x4F7487).  Ours (src/CMessage.cpp:10417) constructs the compat
CPtrList(blockSize=10) (compat/mfc_list.h mirrors the exe MFC layout:
m_nCount +0xC, m_nBlockSize +0x18, 0x1c bytes -- see the comment there)
and stores m_bLastArbitrationLockStatus = FALSE; both callee sides are
real in-image code, no stubs.

Verdict rides on final state (EQUAL(state)): MSVC stores the outer
vptr earlier in the write order than ours; vptr_norm masks +0 (the
CPtrList base vptr is overwritten by the outer vtable on both sides).
"""

CASE = {
    'name': 'CMessageHandler::CMessageHandler',
    'short': 'CMessageHandler-ctor',
    'exe': 0x4F7470,
    'ours': 'CMessageHandler::CMessageHandler',
    'convention': 'thiscall',
    'this_class': 'CMessageHandler',
    'this_size': 0x20,
    'members': ('m_bLastArbitrationLockStatus',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x20, [])


# A ctor takes no inputs; the SETS contract still wants branch coverage.
# The ctor is input-free, so the sets prove determinism (fresh `this`
# each run) rather than distinct arms.
SETS = {
    'set1-fresh': dict(),
    'set2-repeat': dict(),
}
