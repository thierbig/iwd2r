"""CNetwork::FetchFrame (exe 0x7A7890) - BYTE* thiscall(PLAYER_ID& from, DWORD&
size): the next frame from DirectPlay.

Only one of its results is still possible.  Ours has no DirectPlay (ADR 0002, see the
NOTE in the source), so it always takes the exe's path for "no message": the buffer is
allocated, the critical section at +0xF6A entered and left, the size set to 0, the
sender untouched, the buffer freed, NULL returned (0x7A7952).  The sets answer the
exe's IDirectPlay4::Receive with errors; that call has no counterpart in ours and is
not compared.  The two arms with a frame (0x7A78F7 a larger buffer, 0x7A7935 success)
do not exist in ours and are not measured here.
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetwork::FetchFrame', 'FetchFrame, no message', 0x7A7890,
    ('map', '?FetchFrame@CNetwork@@QAEPAEAAI0@Z'), net_model.extra(), returns='u32')

SETS = {
    'no-messages': dict(rc=0x887700BE),
    'generic-error': dict(rc=0x80004005),
    'invalid-parameter': dict(rc=0x80070057),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    args = ('dpIDFrom', 'dwSize')
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0,
                [(n, blk_alloc(4), 4, 'ref') for n in args])
    w = net_model.Net(lib_model.Lib(m, side, addrs), pe, addrs)
    m.this_addr = w.net
    for n in args:
        m.set_arg(n, 0, struct.pack('<I', 0xABCDABCD))
    play = w.block('DirectPlay', 8)
    w.p32(w.net, play)
    vt = w.lib.big_block(0x80)
    w.p32(play, vt)
    if side == 'orig':
        m.add_stub({'name': 'IDirectPlay4::Receive', 'kind': 'iat', 'addr': vt + 0x64,
                    'conv': 'stdcall', 'nargs': 6, 'pop': 24,
                    'action': lambda _m, a: (inp['rc'], None)})
    w.snapshot()
    return m
