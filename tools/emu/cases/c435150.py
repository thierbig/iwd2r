"""CBaldurMessage::SendMapWorldStartRequest (exe 0x435150) - BOOLEAN thiscall(SHORT
direction): a client asks the host to start the world map.

  0x43517B  no session, or this machine is the host: 0
  0x43519A  the host's name out of the player table (index at main object +0x10E0,
            -1 is none); an empty name: 0
  0x435204  the direction as a sign-extended dword in the shared buffer, sent
            guaranteed with the two type bytes 0x84CF8B / 0x84CF8C; 1
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0x10, 'CBaldurMessage::SendMapWorldStartRequest', 'SendMapWorldStartRequest', 0x435150,
    ('map', '?SendMapWorldStartRequest@CBaldurMessage@@QAEEF@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), **msg_model.STATIC, **msg_model.extra('send')},
    returns='u8')

SETS = {
    'client': dict(direction=3),
    'negative': dict(direction=-2),
    'host': dict(direction=3, host=1),
    'closed': dict(direction=3, open_=0),
    'no-host': dict(direction=3, hostname=None),
    'host-no-name': dict(direction=3, hostname=b''),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10,
                [('nDirection', blk_alloc(4), 4, 'val')])
    m.set_arg('nDirection', 0, struct.pack('<i', inp['direction']))
    w = msg_model.World(lib_model.Lib(m, side, addrs), pe, addrs)
    w.session(**{k: v for k, v in inp.items() if k != 'direction'})
    w.send()
    w.snapshot()
    return m
