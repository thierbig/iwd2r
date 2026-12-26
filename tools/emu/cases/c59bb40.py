"""0x59BB40 CGameRemoteObjectArray::InitiateControl(PLAYER_ID
remotePlayerID, LONG remoteObjectID, LONG localObjectID) -> BOOL,
differential emu.

70 bytes, two calls: Add(this, remotePlayerID, remoteObjectID,
localObjectID, 0) unconditionally (exe 0x59bb58), then when the
chitin's hosting byte is EXACTLY 1 (exe 0x59bb61 cmp byte
[g_pChitin+0x1033], 1) a second Add(this, m_idLocalPlayer,
localObjectID, localObjectID, 0) (exe 0x59bb74), return TRUE.

Seam: Add (0x59AEF0, verified separately by c59aef0) is stubbed as a
paired same-name thiscall stub so its five args (this + 4 stack) are
the compared events; the return value is ignored by both bodies.
The hosting gate reads CChitin+0x952 (CNetwork, static_assert
CChitin.h:295) + 0x6E1 (GetSessionHosting's byte) and +0x6FA
(m_idLocalPlayer, static_assert CNetwork.h:320) -- i.e. absolute
chitin+0x1033 / +0x104C on BOTH sides: the exe reads them inline,
ours reads them through its real CNetwork::GetSessionHosting
(one-sided watch, inline_ok, c43b980 precedent) and the inline
m_idLocalPlayer load.  The g_pChitin global points at a 0x1100 blob
planted identically per side.

Sets cover hosting=1 (two Add calls), hosting=0 and hosting=2 (the
strict ==1 byte test, one Add call), and a second id triple with
hosting=1 to pin arg pass-through into the stub events.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::InitiateControl',
    'short': 'InitiateControl(PLAYER_ID, LONG, LONG) -> BOOL',
    'exe': 0x59BB40,
    'ours': ('map', '?InitiateControl@CGameRemoteObjectArray@@QAEHIHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x86,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'add_orig': 0x59AEF0,
        'add_ours': ('map', '?Add@CGameRemoteObjectArray@@QAEHIHHE@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
    },
}

W = dict(rpid=0x00020001, roid=0x00030002, loid=0x00030003,
         idlp=0x00010000, hosting=1)

SETS = {
    'hosting':          dict(W),
    'not-hosting':      dict(W, hosting=0),
    'hosting-byte-2':   dict(W, hosting=2),
    'alt-ids-hosting':  dict(W, rpid=0x00040001, roid=0x00050002,
                             loid=0x00050003),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x86)          # array object: never dereferenced here
    chitin = blk_alloc(0x1100)      # CChitin blob (c43b980 precedent)
    ra = blk_alloc(4)
    rb = blk_alloc(4)
    rl = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x86,
                [('rpid', ra, 4, 'val'), ('roid', rb, 4, 'val'),
                 ('loid', rl, 4, 'val')])

    m.uc.mem_write(ra, pack('<I', inp['rpid']))
    m.uc.mem_write(rb, pack('<I', inp['roid']))
    m.uc.mem_write(rl, pack('<I', inp['loid']))

    # CNetwork::GetSessionHosting byte and m_idLocalPlayer, absolute.
    m.uc.mem_write(chitin + 0x1033, bytes([inp['hosting']]))
    m.uc.mem_write(chitin + 0x104C, pack('<I', inp['idlp']))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    # Add is the verified callee (c59aef0); stub paired so its 5 args
    # (this + 4 stack) are the compared events.  Return ignored.
    m.add_stub({'name': 'Add',
                'addr': addrs['add_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': 1}})

    if side == 'ours':
        m.add_watch({'name': 'CNetwork::GetSessionHosting',
                     'addr': addrs['gsh_ours'],
                     'conv': 'thiscall', 'nargs': 0,
                     'inline_ok': True})

    return m
