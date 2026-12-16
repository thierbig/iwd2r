"""0x433310 CBaldurMessage::RemoveSignalsFromQueue(BYTE, BYTE) [thiscall].

Signal-queue compaction over the three inline BYTE arrays of
CBaldurMessage: for cnt in [0, m_nSignalQueueSize), skip entries whose
m_pnSignalFrom[cnt] == 0xFF (dead senders, 0x43333A), erase IN PLACE the
(type, data) match (0x43334E-0x433355: From=0xFF, Type=0, Data=0), and in
the else arm compact only when cnt != m_nSignalQueueEnd (0x43335E:
copy the (From,Type,Data) triple down to the end slot, erase cnt), then
++m_nSignalQueueEnd.  Tail: m_nSignalQueueStart = 0 (dl born 0,
0x4333A6), m_nSignalQueueEnd = nEndNewQueue (0x4333AD), return TRUE.
Member offsets are the same in BOTH images (exe [esi+0x28..0x5B], ours
annotated 0x28/0x29/0x2A/0x2B/0x43/0x5B in src/CMessage.h).

Fixture: a planted CBaldurMessage whose queue region is preseeded with
per-set entries; size/entries vary to drive every branch -- empty queue,
in-place erase, compaction copy, dead-sender skip, contiguous keep
(cnt == end, no copy), all-dead, no-match full keep, and a full 24-slot
mixed queue.  Slots beyond m_nSignalQueueSize are planted zero and never
read by either side.

No callees: both bodies are straight-line loops with no calls (exe
0x433310-0x4333B6 has none; ours likewise), so the compared call streams
are empty and the verdict is carried entirely by the state lanes.

NOTE: m_nSignalQueueSize is NOT modified by either side (only Start/End
are rewritten); the planted byte at 0x28 survives to the final compare.
"""

import struct

CASE = {
    'name': 'CBaldurMessage::RemoveSignalsFromQueue',
    'short': 'RemoveSignalsFromQueue',
    'exe': 0x433310,
    'ours': ('map', '?RemoveSignalsFromQueue@CBaldurMessage@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x74,           # queue region ends at 0x0073
    'members': ('m_nSignalQueueSize', 'm_nSignalQueueStart',
                'm_nSignalQueueEnd', 'm_pnSignalFrom', 'm_pnSignalType',
                'm_pnSignalData'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    a_t = blk_alloc(4)                  # 'val' arg cells (start() reads the
    a_d = blk_alloc(4)                  # dword from the cell, c4022e0 form)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('signalType', a_t, 4, 'val'),
                 ('signalData', a_d, 4, 'val')])
    m.set_arg('signalType', 0, struct.pack('<I', inp['sig_t']))
    m.set_arg('signalData', 0, struct.pack('<I', inp['sig_d']))

    n = len(inp['entries'])
    m.set_this(off['m_nSignalQueueSize'], bytes([n]))
    m.set_this(off['m_nSignalQueueStart'], b'\x55')   # prove the rewrite
    m.set_this(off['m_nSignalQueueEnd'], b'\x66')
    frm = bytearray(24)
    typ = bytearray(24)
    dat = bytearray(24)
    for i, (f, t, d) in enumerate(inp['entries']):
        frm[i] = f
        typ[i] = t
        dat[i] = d
    m.set_this(off['m_pnSignalFrom'], bytes(frm))
    m.set_this(off['m_pnSignalType'], bytes(typ))
    m.set_this(off['m_pnSignalData'], bytes(dat))
    return m


def e(f, t, d):
    return (f, t, d)


SETS = {
    # Empty queue: loop never runs, Start/End rewritten to 0.
    'empty': dict(sig_t=1, sig_d=2, entries=[]),
    # Match on entry 0 (erased in place), entry 1 kept via the compaction
    # copy down to slot 0.
    'match-head-compact': dict(sig_t=1, sig_d=2,
                               entries=[e(1, 1, 2), e(2, 3, 4)]),
    # No match: both kept; cnt==end on both visits so no copies run.
    'no-match-contiguous': dict(sig_t=9, sig_d=9,
                                entries=[e(1, 1, 2), e(2, 3, 4)]),
    # Dead sender at slot 0 is skipped without counting; slot 1 compacts
    # down to slot 0.
    'dead-sender-skip': dict(sig_t=9, sig_d=9,
                             entries=[e(0xFF, 1, 2), e(2, 3, 4)]),
    # All entries dead: queue empties (End=0), arrays untouched.
    'all-dead': dict(sig_t=9, sig_d=9,
                     entries=[e(0xFF, 1, 2), e(0xFF, 3, 4)]),
    # Match on the LAST entry: kept prefix compacts in place (cnt==end),
    # match erases the tail slot.
    'match-tail': dict(sig_t=3, sig_d=4,
                       entries=[e(1, 1, 2), e(2, 3, 4)]),
    # Middle match: slot 1 erased in place, slot 2 compacts to slot 1,
    # End=2.
    'match-middle': dict(sig_t=3, sig_d=4,
                         entries=[e(1, 1, 2), e(2, 3, 4), e(3, 5, 6)]),
    # Full 24-slot queue, mixed: dead slots, matches, and a kept tail the
    # compaction walks the whole way down.
    'full-queue-mixed': dict(
        sig_t=7, sig_d=8,
        entries=[e(0xFF, 0, 0)] * 3 + [e(1, 7, 8), e(2, 1, 2)] +
                [e(0xFF, 5, 5)] * 2 + [e(3, 7, 8)] +
                [e(4, 1, 1)] * 15 + [e(5, 7, 8)]),
    # Zero-arg edge: type/data 0 matches entries explicitly erased to the
    # (FF,0,0) shape by an earlier poll.
    'zero-sig-args': dict(sig_t=0, sig_d=0,
                          entries=[e(0xFF, 0, 0), e(1, 0, 0), e(2, 0, 1)]),
}
