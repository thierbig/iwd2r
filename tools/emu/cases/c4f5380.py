"""0x4F5380 CMessageContainerStatus::CMessageContainerStatus(DWWHHH) [thiscall ctor].

Vanilla (evidence docs/evidence/4F5380.md): base CMessage(H,H) prologue
inlined -- flags (stack arg 1) -> DWORD this+0xC, trapDetected (stack
arg 3, WORD) -> WORD this+0x10, trapActivated (stack arg 2, WORD) ->
WORD this+0x12, caller (stack arg 4) -> this+8, target (stack arg 5) ->
this+4, derived vtable 0x848EF0 -> this+0.  Ours (src/CMessage.cpp:13171)
`CMessageContainerStatus(flags, trapActivated, trapDetected, caller,
target)` stores the same three through the out-of-line base ctor --
declared arg order (activated before detected) vs store order
(detected at +0x10 before activated at +0x12) matches vanilla's store
order.  vptr_norm makes the vptr store-order difference final-state
neutral; the payload stores compare directly.  set3-garbage pushes dead
high-word garbage on the WORD params: both sides must mask at the
declared width.  Returns 'ptr'.  sizeof 0x14 both sides (highest store
WORD +0x12; ours CMessage.h:847).
"""

CASE = {
    'name': 'CMessageContainerStatus::CMessageContainerStatus',
    'short': 'MsgContainerStatus::ctor',
    'exe': 0x4F5380,
    'ours': 'CMessageContainerStatus::CMessageContainerStatus',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,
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
    lits = {k: blk_alloc(4) for k in ('flags', 'trapActivated',
                                      'trapDetected', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('flags', lits['flags'], 4, 'val'),
                 ('trapActivated', lits['trapActivated'], 4, 'val'),
                 ('trapDetected', lits['trapDetected'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    for k, v in inp.items():
        if k in lits:
            m.set_arg(k, 0, struct.pack('<I', v & 0xFFFFFFFF))
    return m


SETS = {
    # trapped-and-detected container
    'set1-basic': dict(flags=0x9, trapActivated=1, trapDetected=1,
                       caller=7, target=42),
    'set2-zeros': dict(),
    # WORD params with dead high-word garbage: only the low WORDs may
    # land at +0x10/+0x12
    'set3-garbage': dict(flags=0xDEAD000C, trapActivated=0xABCD1101,
                         trapDetected=0xBEEF2202, caller=0xCAFE1111,
                         target=0xD00D2222),
    'set4-sentinel': dict(flags=0xFFFFFFFF, trapActivated=0xFFFF,
                          trapDetected=0x7FFF, caller=0x11223344,
                          target=0x55667788),
}
