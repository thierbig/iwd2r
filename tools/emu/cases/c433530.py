"""0x433530 CBaldurMessage::OnSignal(INT, BYTE*, DWORD) -> BOOLEAN.

Server->client signal handler: the enqueue half of the signal ring
(ours src/CMessage.cpp:5424).  Reads SPEC_MSG_HEADER_LENGTH(=3), then
pMessage[3] = signalType and pMessage[4] = signalData, stores
m_pnSignalFrom[end] = (BYTE)nMsgFrom, m_pnSignalType[end] = signalType,
m_pnSignalData[end] = signalData, advances
m_nSignalQueueEnd = (end + 1) % m_nSignalQueueSize, returns TRUE.
Listing 0x433530..0x433578 (exe, 29 instructions, verified):

    eax = [0x85e670] SPEC_MSG_HEADER_LENGTH (global read, not folded)
    bl  = [esp+8] nMsgFrom  LOW BYTE only (byte lane into +0x2b)
    ecx = [esp+0x10] pMessage; dl = pMessage[len]; al = pMessage[len+1]
    cl  = [esi+0x2a] end;  [ecx+esi+0x2b] = bl   (m_pnSignalFrom[end])
    [ecx+esi+0x43] = dl  (m_pnSignalType[end]);  [edx+esi+0x5b] = al
    (m_pnSignalData[end])
    ecx = [esi+0x28] size; eax = [esi+0x2a] end; inc; cdq; idiv ecx;
    [esi+0x2a] = dl   ((end+1) % size, signed idiv like ours' C %)
    mov al, 1;  ret 0xC.

ours matches 1:1 (src/CMessage.cpp:5424, PDB offsets asserted live so
layout drift fails loudly -- c433950 waiver-10 rule).  NO STUBS: neither
side calls anything (free tripwire).  Comparison surface = the `this`
block (ring arrays + end, pre-planted 0xAA so wrong-index or missed
stores show as state DIFF) and the payload reads through the 'ref'
pMessage arg.  SPEC_MSG_HEADER_LENGTH asserted == 3 from real image
bytes both sides (exe 0x85E670; ours ?SPEC_MSG_HEADER_LENGTH@CNetwork@
@2HB -- ours really loads it, c433950 waiver intro).

Sets cover: plain enqueue, ring wrap end 23 -> 0, nMsgFrom high-bits
discard (exe reads only the low byte -- ours' BYTE store truncates the
same way), qsize=1 degenerate modulo, and an end=5 mid-ring store
against planted neighbours that catches off-by-one indexing.
Expected verdicts: all EQUAL(state) -- the ring + end lanes differ from
their pre-plants in every set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnSignal',
    'short': 'enqueue signal ring: from/type/data at end, wrap modulo',
    'exe': 0x433530,
    'ours': ('map', '?OnSignal@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,           # ring ends at +0x72; c433950 used 0x80
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # TRUE
    'image': [],
    'extra': {
        'spec_orig': 0x85E670,   # CNetwork::SPEC_MSG_HEADER_LENGTH
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a1 = blk_alloc(4)   # nMsgFrom (exe reads its LOW byte only)
    a2 = blk_alloc(8)   # pMessage payload (3 hdr + type + data)
    a3 = blk_alloc(4)   # dwSize (unused by both sides)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', a1, 4, 'val'), ('a2', a2, 4, 'ref'),
                 ('a3', a3, 4, 'val')])
    m.set_arg('a1', 0, pack('<I', inp['nfrom'] & 0xFFFFFFFF))
    m.set_arg('a3', 0, pack('<I', 7))

    # -- image constants (asserted, never planted) ------------------------
    assert struct.unpack('<i', m.uc.mem_read(addrs['spec_' + side], 4))[0] == 3

    # -- plants ------------------------------------------------------------
    # payload: 3-byte header junk, [3]=signalType, [4]=signalData
    m.uc.mem_write(a2, bytes([0x11, 0x22, 0x33, inp['sig'], inp['data'],
                              0x44, 0, 0]))
    # ring pre-plant: 0xAA everywhere so a wrong-index or missed store is
    # a visible state DIFF, neighbours at end+-1 catch off-by-one indexing
    qsize, end = inp['qsize'], inp['end']
    m.uc.mem_write(this + 0x28, bytes([qsize]))
    m.uc.mem_write(this + 0x2a, bytes([end]))
    m.uc.mem_write(this + 0x2b, b'\xaa' * 24)
    m.uc.mem_write(this + 0x43, b'\xaa' * 24)
    m.uc.mem_write(this + 0x5b, b'\xaa' * 24)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CBaldurMessage')
        assert off['m_nSignalQueueSize'][0] == 0x28
        assert off['m_nSignalQueueEnd'][0] == 0x2a
        assert off['m_pnSignalFrom'][0] == 0x2b
        assert off['m_pnSignalType'][0] == 0x43
        assert off['m_pnSignalData'][0] == 0x5b
    return m


SETS = {
    # plain enqueue at end 0
    'enqueue-basic':  dict(nfrom=2, sig=83, data=42, qsize=24, end=0),
    # ring wrap: end 23 -> 0 via (23+1) % 24
    'enqueue-wrap':   dict(nfrom=3, sig=52, data=1, qsize=24, end=23),
    # nMsgFrom high bits discarded: exe reads [esp+8] low byte only
    # (0x10205 -> 5); ours' BYTE member store truncates identically
    'nfrom-high':     dict(nfrom=0x10205, sig=0xFF, data=0x80, qsize=24,
                           end=7),
    # degenerate modulo: (0+1) % 1 == 0, end stays 0
    'qsize-1':        dict(nfrom=1, sig=54, data=0, qsize=1, end=0),
    # mid-ring store at end 5 against 0xAA neighbours: catches off-by-one
    'end-mid':        dict(nfrom=4, sig=0x41, data=0x2A, qsize=24, end=5),
}
