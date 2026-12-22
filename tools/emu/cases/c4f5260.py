"""0x4F5260 CMessageClearDialogActions::CMessageClearDialogActions(H,H) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5260.md, Callees None): the base
CMessage(H,H) prologue is inlined -- caller (stack arg 1) -> this+8,
target (stack arg 2) -> this+4, then the derived vtable 0x84D06C ->
this+0.  No calls at all.
Ours (src/CMessage.cpp:11771) is `CMessageClearDialogActions(caller,
target) : CMessage(caller, target) {}` -- the same three stores but
through the real out-of-line base ctor, so the vptr store ORDER differs
(ours stores the base vtable inside the base call and the derived one
after it; vanilla stores only the derived vtable once).  vptr_norm
zero-normalizes every store whose value is a vtable pointer, so both
sides compare as "a vptr was stored at offset 0"; the +4/+8 payload
stores are final-state identical.  Returns 'ptr' (MSVC ctors hand
`this` back in EAX).  sizeof 0xC both sides -- the derived class adds
no members (ours CMessage.h:694, body has none).
"""

CASE = {
    'name': 'CMessageClearDialogActions::CMessageClearDialogActions',
    'short': 'MsgClearDialogActions::ctor',
    'exe': 0x4F5260,
    'ours': 'CMessageClearDialogActions::CMessageClearDialogActions',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xC,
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
    lits = {k: blk_alloc(4) for k in ('caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<I', inp.get('caller', 0) & 0xFFFFFFFF))
    m.set_arg('target', 0, struct.pack('<I', inp.get('target', 0) & 0xFFFFFFFF))
    return m


SETS = {
    # ordinary message: distinct caller/target ids
    'set1-basic': dict(caller=7, target=42),
    # all-zero: empty ids
    'set2-zeros': dict(),
    # LONG extremes
    'set3-extremes': dict(caller=0xFFFFFFFF, target=0x80000000),
    # distinct sentinels pin WHICH arg lands at WHICH offset
    'set4-sentinel': dict(caller=0x11223344, target=0x55667788),
}
