"""CNetwork::SlidingWindowTimeouts (exe 0x7A77D0) - void thiscall(): runs the timers
of every window that has a player.

  0x7A77D3  only with a session (exactly 1)
  0x7A7800  TimeoutCall of the window; on the host, a player who has been silent too
            long (0x7A7819, not the host itself) is thrown out
  0x7A783B  on a client a silent host ends the session: the main object's virtual
            +0x74, one second, and the session is closed if it is still there
"""
import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetwork::SlidingWindowTimeouts', 'SlidingWindowTimeouts', 0x7A77D0,
    ('map', '?SlidingWindowTimeouts@CNetwork@@QAEXXZ'),
    {**net_model.extra('timeoutcall', 'kick', 'closesession'),
     'toclose_ours': ('map', '?OnMultiplayerSessionToClose@CBaldurChitin@@UAEXXZ'),
     'vt_ours': ('map', '??_7CBaldurChitin@@6B@')})

LATE = 5
SETS = {
    'closed': dict(open_=0, local=2),
    'open-2': dict(open_=2, local=2),
    'host-all-in-time': dict(local=2),
    'host-two-late': dict(local=2, late=(0, 5)),
    'host-itself-late': dict(local=2, late=(2,)),
    'host-exactly-now': dict(local=2, late=(1,), limit=1000),
    'client-host-late': dict(late=(2,)),
    'client-player-late': dict(late=(0, 1, 3)),
    'client-host-late-closed-by-callback': dict(late=(2,), closes=0),
    'client-host-late-callback-2': dict(late=(2,), closes=2),
    'gaps': dict(local=2, late=(0, 1, 2, 3, 4, 5), players=(1, 4), windows=(0, 1, 4)),
    'window-flag-2': dict(local=2, late=(0, 1), flag=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0, [])
    w = net_model.Net(lib_model.Lib(m, side, addrs), pe, addrs, (1000, 0))
    m.this_addr = w.net
    w.p8(w.net + 0x6E0, inp.get('open_', 1))
    w.p32(w.net + 0x78E, 2)
    w.p32(w.net + 0x78A, inp.get('local', 4))
    for i in range(6):
        if i not in inp.get('players', range(6)):
            w.p32(w.net + 0x74E + 4 * i, 0)
        w.p8(w.window(i), inp.get('flag', 1) if i in inp.get('windows', range(6)) else 0)
        w.p32(w.window(i) + 0x80, inp.get('limit', LATE) if i in inp.get('late', ()) else 5000)

    def toclose(_m, a):
        if 'closes' in inp:
            w.p8(w.net + 0x6E0, inp['closes'])
        return 0, [w.name(a[0])]

    vt = w.lib.big_block(0x140) if side == 'orig' else addrs['vt_ours']
    w.p32(w.chitin, vt)
    m.add_stub({'name': 'OnMultiplayerSessionToClose', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'kind': 'iat' if side == 'orig' else 'code', 'action': toclose,
                'addr': vt + 0x74 if side == 'orig' else addrs['toclose_ours']})
    for key in ('timeoutcall', 'kick', 'closesession'):
        w.stub(key)
    w.snapshot()
    return m
