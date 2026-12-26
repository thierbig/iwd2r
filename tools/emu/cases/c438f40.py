"""0x438F40 CBaldurMessage::OnLeaveAreaNameCancel(BYTE* pByteMessage, DWORD dwSize) -> BOOLEAN.

Client-side receive arm of the LEAVEAREANAME (120/114) permit exchange --
the host's cancel/reject reply (exe 0x438F40..0x438F7E, `ret 8`: the
buffer and a dwSize it never reads; ours src/CMessage.cpp
CBaldurMessage::OnLeaveAreaNameCancel).  Pure guard + store, no callees:

    if (chitin->cNetwork.m_bConnectionEstablished == 0) return FALSE
        (chitin+0x1032 byte, 0x438F46 test / 0x438F4E je 0x438F7C)
    if (chitin->cNetwork.m_bIsHost == 1) return FALSE
        (chitin+0x1033 byte, 0x438F51..0x438F5C je 0x438F7C -- the host's
        own request never reaches this handler)
    this->m_nLeaveAreaNameReplyValue [+0xDF]
        = pByteMessage[[0x85E670]]        (0x438F63 header-length image
        load, 0x438F69 payload byte load, 0x438F6C store)
    this->m_bLeaveAreaNameReplyReturned [+0xDE] = 1   (0x438F72)
    return TRUE                            (0x438F79 ret 8)

Comparison surface = the u8 return plus the full `this` window
(CBaldurMessage exe sizeof 0xF8, layout static_assert in src/CMessage.h):
the only writes either side can make are the two member bytes at
+0xDE/+0xDF, and both sides resolve the payload index through their own
SPEC_MSG_HEADER_LENGTH image dword ([0x85E670] exe /
?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB ours, both 3 -- asserted live,
never planted).  No size check exists on either side: the dwSize-edge set
proves the store still happens with dwSize 0.

Per-side offsets: the chitin->cNetwork embed (+0x952) and the guard bytes
(+0x1032/+0x1033) and the two member offsets are resolved live through
layout.our_offsets on ours and asserted equal to the exe's flat constants
(c438bf0 rule); the plants then use one shared offset per side.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: resolved live in build() and
# asserted equal before use.
GUARD_OPEN_ORIG = 0x1032   # CChitin::cNetwork + CNetwork::m_bConnectionEstablished
GUARD_HOST_ORIG = 0x1033   # + CNetwork::m_bIsHost
REPLY_RET_ORIG = 0xDE      # CBaldurMessage::m_bLeaveAreaNameReplyReturned
REPLY_VAL_ORIG = 0xDF      # CBaldurMessage::m_nLeaveAreaNameReplyValue

CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaNameCancel',
    'short': 'BaldurMessage::OnLeaveAreaNameCancel',
    'exe': 0x438F40,
    'ours': ('map', '?OnLeaveAreaNameCancel@CBaldurMessage@@QAEEPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # image constants: asserted live, never planted
        'hdrlen_orig': 0x85E670,
        'hdrlen_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN_ORIG
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST_ORIG
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        assert bm['m_bLeaveAreaNameReplyReturned'][0] == REPLY_RET_ORIG
        assert bm['m_nLeaveAreaNameReplyValue'][0] == REPLY_VAL_ORIG

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pdata = blk_alloc(0x10)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pByteMessage', pdata, 0x10, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])

    # -- image constants (asserted, never planted): both sides read their
    # own SPEC_MSG_HEADER_LENGTH dword for the payload index
    assert m.uc.mem_read(addrs['hdrlen_' + side], 4) == struct.pack('<i', 3)

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN_ORIG, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST_ORIG, struct.pack('<B', inp['host']))
    m.uc.mem_write(pdata + 0, b'\x01\x02\x03')               # spec header
    m.uc.mem_write(pdata + 3, struct.pack('<B', inp['payload']))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    return m


W = dict(open=1, host=0, payload=0x7F, dwsize=4)

SETS = {
    # connected client: payload stored at +0xDF, flag raised at +0xDE, TRUE
    'client-accept': dict(W),
    # payload byte edges 0 and 0xFF
    'payload-0': dict(W, payload=0),
    'payload-ff': dict(W, payload=0xFF),
    # no size check on either side: dwSize 0 still stores the byte at +3
    'dwsize-ignored': dict(W, dwsize=0, payload=0x41),
    # guard bails: empty stream, FALSE, `this` untouched
    'closed': dict(W, open=0),
    'is-host': dict(W, host=1),
}
