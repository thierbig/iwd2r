"""0x437D20 CBaldurMessage::OnLeaveAreaLuaCancel -- differential emu case.

exe (disassembly):
    00437d20  mov edx, [0x8cf6d8]            g_pChitin
    00437d26  mov al, [edx+0x1032]           m_bConnectionEstablished
    00437d2c  test al, al / je 0x437d5c      closed -> FALSE
    00437d31  mov bl, [edx+0x1033]           m_bIsHost
    00437d37  mov al, 1 / cmp bl, al
    00437d3c  je 0x437d5c                    host -> FALSE
    00437d3e  mov edx, [esp+4]               pByteMessage (2-arg form!)
    00437d43  mov esi, [0x85e670]            3 = CNetwork::SPEC_MSG_HEADER_LENGTH
    00437d49  mov dl, [esi+edx]              pByteMessage[3] = reply value
    00437d4c  mov [ecx+0xdc], dl             m_nLeaveAreaLuaReplyValue (byte)
    00437d52  mov [ecx+0xdb], al             m_bLeaveAreaLuaReplyReturned = 1
    00437d59  ret 8                          TRUE (al==1 from 0x437d37)
    00437d5c  xor al, al / ret 8             FALSE

NOTE: the 2-argument form `ret 8` (pByteMessage, dwSize-ignored), unlike the
sibling handlers' (nMsgFrom, buffer, dwSize) -- dwSize is never read, proven
by a set with dwSize=999.  Zero callee calls in either body: the exe reads
the gates straight out of [g_pChitin+...] and the header-length constant
from image data [0x85e670]; ours (src/CMessage.cpp:7499) reads the same
fields through g_pChitin->cNetwork.* directly, so no stubs at all.

ours-side offsets resolved live and asserted against the exe literals
(m_bConnectionEstablished 0x1032, m_bIsHost 0x1033,
m_bLeaveAreaLuaReplyReturned 0xDB, m_nLeaveAreaLuaReplyValue 0xDC) so a
drifted header fails loudly instead of masking as a state DIFF.
"""
import struct
from pathlib import Path

EXE_CONN_EST = 0x1032     # CNetwork::m_bConnectionEstablished (dword byte)
EXE_IS_HOST = 0x1033      # CNetwork::m_bIsHost
EXE_REPLY_FLAG = 0xDB     # CBaldurMessage::m_bLeaveAreaLuaReplyReturned
EXE_REPLY_VALUE = 0xDC    # CBaldurMessage::m_nLeaveAreaLuaReplyValue

EXE_GCHITIN = 0x8CF6D8    # g_pChitin


CASE = {
    'name': 'CBaldurMessage::OnLeaveAreaLuaCancel',
    'short': 'BaldurMessage::OnLeaveAreaLuaCancel',
    'exe': 0x437D20,
    'ours': 'CBaldurMessage::OnLeaveAreaLuaCancel',
    'convention': 'thiscall',
    # receiver IS written (0xDB/0xDC member stores) but by raw offset on
    # both sides; with this_class None there is no field_map (c432050 rule)
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {'gchitin_orig': EXE_GCHITIN,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x100)     # receiver: member stores land at 0xDB/0xDC
    chitin = blk_alloc(0x2000)  # gates 0x1032/0x1033
    pdata = blk_alloc(12)       # wire buffer (arg 'ref')
    dwsize = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('pByteMessage', pdata, 12, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    # 3-byte SPEC header + reply value at [3]; bytes 4..11 filler
    wire = bytearray(b'\x01\x02\x03')
    wire.append(inp['reply'])
    wire += b'\xaa\xbb\xcc\xdd\xee\xf0\x11\x22'
    m.set_arg('pByteMessage', 0, bytes(wire))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))

    if side == 'orig':
        off_conn, off_host = EXE_CONN_EST, EXE_IS_HOST
        off_flag, off_val = EXE_REPLY_FLAG, EXE_REPLY_VALUE
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_host = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bIsHost'))
        bm = layout.our_offsets(pdb, 'CBaldurMessage')
        off_flag = bm['m_bLeaveAreaLuaReplyReturned'][0]
        off_val = bm['m_nLeaveAreaLuaReplyValue'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_host == EXE_IS_HOST, f'ours m_bIsHost drifted: {off_host:#x}'
        assert off_flag == EXE_REPLY_FLAG, \
            f'ours m_bLeaveAreaLuaReplyReturned drifted: {off_flag:#x}'
        assert off_val == EXE_REPLY_VALUE, \
            f'ours m_nLeaveAreaLuaReplyValue drifted: {off_val:#x}'

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_host, struct.pack('<B', inp['gsh']))
    return m


SETS = {
    # session closed -> ret 0, member stores skipped (this stays zeroed)
    'closed': {'gso': 0, 'gsh': 0, 'reply': 2, 'dwsize': 12},
    # we host -> ret 0 even with the session open
    'host': {'gso': 1, 'gsh': 1, 'reply': 2, 'dwsize': 12},
    # client cancel: value 2 -> m_nLeaveAreaLuaReplyValue=2, flag=1, ret 1
    'client-cancel': {'gso': 1, 'gsh': 0, 'reply': 2, 'dwsize': 12},
    # reply 0: value byte comes from the wire (not a default), flag still 1
    'client-reply0': {'gso': 1, 'gsh': 0, 'reply': 0, 'dwsize': 12},
    # dwSize is never read: same stores with a bogus size
    'client-bogus-size': {'gso': 1, 'gsh': 0, 'reply': 7, 'dwsize': 999},
}
