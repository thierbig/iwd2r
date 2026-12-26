"""0x4F5290 CMessageClearGroupSlot::CMessageClearGroupSlot(SHH,H,H) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5290.md): base CMessage(H,H) prologue
inlined -- caller (stack arg 2) -> this+8, target (stack arg 3) ->
this+4, derived vtable 0x84D088 -> this+0, then slotNum (stack arg 1,
SHORT) -> WORD this+0xC.  Ours (src/CMessage.cpp:11897) is
`CMessageClearGroupSlot(slotNum, caller, target)` storing m_slotNum
(SHORT, ours CMessage.h:705 native 000C) after the out-of-line base
ctor.  vptr_norm makes the vptr store-order difference final-state
neutral; the WORD payload store compares directly.
set3-garbage pushes sub-dword params with dead high-word garbage
(Task 165 ABI lesson): both sides must mask at the declared SHORT
width, so the low WORD landing at +0xC must match while the high word
never touches the object.  Returns 'ptr'.  sizeof 0x10 both sides
(highest store WORD +0xC).
"""

CASE = {
    'name': 'CMessageClearGroupSlot::CMessageClearGroupSlot',
    'short': 'MsgClearGroupSlot::ctor',
    'exe': 0x4F5290,
    'ours': 'CMessageClearGroupSlot::CMessageClearGroupSlot',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    lits = {k: blk_alloc(4) for k in ('slotNum', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('slotNum', lits['slotNum'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    # ordinary slot clear: small slot index
    'set1-basic': dict(slotNum=3, caller=7, target=42),
    'set2-zeros': dict(),
    # SHORT extremes with dead high-word garbage on every sub-dword param:
    # both sides must store only the low WORD at +0xC
    'set3-garbage': dict(slotNum=0xABCDFFF7, caller=0xDEAD1111,
                         target=0xBEEF2222),
    # signed-negative slot index, sentinels pin which arg lands where
    'set4-sentinel': dict(slotNum=0xFFFFFFFE, caller=0x11223344,
                          target=0x55667788),
}
