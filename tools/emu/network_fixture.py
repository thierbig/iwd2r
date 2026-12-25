"""Shared fixture of the CNetwork cases: one object with its session and
player tables filled, the arguments of the call, and the CString model.

    m, lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state, args)

state  {member name: bytes | int | list}; an int is stored with the member's
       width (WIDTH), a list fills an array member, and a text member
       (TEXT) takes bytes and gets its own character buffer.
args   [(name, kind, value)]: 'val' an integer, 'ref' the bytes of a block
       passed by address, 'str' the text of a CString passed by reference.

The members come from the headers on the exe side and from the build PDB on
ours (ctx['off']), so CASE['members'] must name every one that `state` uses.
Stores into the object or an argument compare through the final state; a text
store compares by content through lib_model's `CString store` record.
"""
import struct

import lib_model

SIZE = 0xF82
WINDOW = 0x88                   # sizeof(CNetworkWindow), pinned in CNetwork.h
PLAYERS = 6

WIDTH = {
    'm_nServiceProvider': 4, 'm_bSessionEnumerated': 1, 'm_bSessionSelected': 1,
    'm_nSession': 4, 'm_nTotalSessions': 4, 'm_pbSessionPasswordRequired': 1,
    'm_pSessionGuid': 16, 'm_guidSession': 16, 'm_bConnectionEstablished': 1,
    'm_nMaxPlayers': 4, 'm_nLocalPlayer': 4, 'm_pPlayerID': 4, 'm_pbPlayerVisible': 1,
}
TEXT = {'m_psSessionName', 'm_psPlayerName'}

# Six players: 1 and 4 share the name "Bruenor" and the id 0x22, 1 not visible
# yet; 3 is an empty slot; 5 has the odd flag value 2, which `== TRUE` and
# `!= FALSE` read differently.
TABLE = {
    'm_psPlayerName': [b'Drizzt', b'Bruenor', b'Wulfgar', b'', b'Bruenor', b'Regis'],
    'm_pPlayerID': [0x11, 0x22, 0x33, 0, 0x22, 0x66],
    'm_pbPlayerVisible': [1, 0, 0, 0, 1, 2],
}


def machine(side, pe, addrs, ctx, case, state, args=()):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO                      # same block addresses on both sides
    this = blk_alloc(SIZE)
    blocks = [(name, blk_alloc(len(v) if kind == 'ref' else 4), len(v) if kind == 'ref' else 4,
               'val' if kind == 'val' else 'ref') for name, kind, v in args]
    m = Machine(side, pe, addrs[side], case['convention'], this, SIZE, blocks)
    lib = lib_model.Lib(m, side, addrs)
    for (_n, addr, _s, _k), (_name, kind, v) in zip(blocks, args):
        if kind == 'val':
            m.uc.mem_write(addr, struct.pack('<I', v & 0xFFFFFFFF))
        elif kind == 'str':
            m.uc.mem_write(addr, struct.pack('<I', lib.new_chars(v)))
        else:
            m.uc.mem_write(addr, bytes(v))
    off = ctx['off'][side]
    for name, value in state.items():
        items = value if isinstance(value, list) else [value]
        width = 4 if name in TEXT else WIDTH[name]
        for i, v in enumerate(items):
            if name in TEXT:
                v = lib.new_chars(v)
            if isinstance(v, int):
                v = (v & ((1 << 8 * width) - 1)).to_bytes(width, 'little')
            m.set_this(off[name] + i * width, v)
    return m, lib
