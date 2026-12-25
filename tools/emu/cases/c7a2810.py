"""CNetworkWindow::ShutDown (exe 0x7A2810) - void thiscall(): a player leaves; what
his window has not delivered is handed to the host's window, then the window is
empty and ready for the next player.

  0x7A2853  this machine or the host without an id: an assert
  0x7A287D  the host's place in the player table
  0x7A28AB  every outstanding frame.  A bundle of several messages ("JM" at +0xA and
            longer than its first message, 0x7A2922) is cut into messages (0x7A2949);
            a single one ("MG", 0x7A2A5D, or "JM", 0x7A2AE4) goes as it is; other
            data is dropped (0x7A2AF3)
  0x7A29C1  each message is shown to the main object (virtual +0x88) without its
            header; the answer 1 puts it on the host window's outgoing list
            (+0x4A of that window, 0x7A29F9 / 0x7A2ABA / 0x7A2C09), another answer
            frees it.  Ours used to put them on this window's own lists, which the
            end of the function empties
  0x7A2B6B  the same for the window's own outgoing list, whose entries are removed
  0x7A2C51  RemoveFromAllQueues, then the start values of a window

Kept differences, not compared: the exe leaks a queued message that the main object
has consumed, ours frees it (`leaks` below).  Not measured: a bundle whose last piece
is cut short, or no memory (0x7A2CCC, 0x7A2B46), where the exe returns inside the
critical section; a host id outside the player table, where it indexes with -1; and
the host's own window with a message on it, where the exe appends to the list it walks
and never ends (ours frees the messages).
"""
import struct

import msg_model
import net_model

CASE = msg_model.message(
    0, 'CNetworkWindow::ShutDown', 'NetworkWindow-ShutDown', 0x7A2810,
    ('map', '?ShutDown@CNetworkWindow@@QAEXXZ'),
    {**net_model.extra('removeall', 'addtail', 'removeat'),
     'callback_ours': ('map', '?MessageCallback@CBaldurChitin@@UAEHPAEI@Z'),
     'vt_ours': ('map', '??_7CBaldurChitin@@6B@')})


def single(kind, body):
    """One message: 'MG' has a 12-byte header, 'JM' 16 with the length at +0xE."""
    if kind == b'JM':
        return b'0123456789' + b'JM\x01\x02' + struct.pack('>H', len(body)) + body
    return b'9876543210' + kind + body


def bundle(*bodies):
    return b''.join(single(b'JM', b) for b in bodies)


SETS = {
    'nothing': dict(),
    'single-mg': dict(out=single(b'MG', b'hello')),
    'single-mg-consumed': dict(out=single(b'MG', b'hello'), answers=[0]),
    'single-mg-answer-2': dict(out=single(b'MG', b'hello'), answers=[2]),
    'single-jm': dict(out=single(b'JM', b'one message')),
    'single-jm-consumed': dict(out=single(b'JM', b'one message'), answers=[0]),
    'unknown-kind': dict(out=single(b'XX', b'something longer')),
    'bundle-two': dict(out=bundle(b'first', b'second one')),
    'bundle-three-mixed': dict(out=bundle(b'a', b'bb', b'ccc'), answers=[1, 0, 1]),
    'bundle-long-body': dict(out=bundle(b'x' * 0x123, b'y')),
    'bundle-empty-bodies': dict(out=bundle(b'', b'')),
    'queued': dict(queue=[single(b'MG', b'one'), single(b'JM', b'two'), single(b'MG', b'three')]),
    'queued-unknown': dict(queue=[single(b'XX', b'junk'), single(b'MG', b'one')]),
    'queued-consumed': dict(queue=[single(b'MG', b'one'), single(b'JM', b'two')], answers=[0, 1],
                            leaks=(0,)),
    'both': dict(out=single(b'MG', b'frame'), queue=[single(b'MG', b'queued')]),
    'counter-wraps': dict(out=single(b'MG', b'frame'), first=0xFFFF, next=0),
    'host-is-player-0': dict(host=0, out=single(b'MG', b'frame')),
    'no-host': dict(host=0xFFFFFFFF),
    'not-in-a-session': dict(local=0),
    'clock-wraps': dict(ticks=(0xFFFFFFFF - 100, 0)),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import lib_model
    BLK_PTR[0] = BLK_LO
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0, [])
    lib = lib_model.Lib(m, side, addrs)
    w = net_model.Net(lib, pe, addrs, inp.get('ticks', (1000, 0)))
    m.this_addr = win = w.window(inp.get('player', 4))
    m.uc.mem_write(win, msg_model.pattern(0xE, 5))
    m.uc.mem_write(win + 0x66, msg_model.pattern(0x22, 6))
    if 'local' in inp:
        w.p32(w.net + 0x6FA, inp['local'])
    w.p32(w.net + 0x78E, inp.get('host', 2))
    out = inp.get('out')
    w.p16(win + 4, inp.get('first', 7))
    w.p16(win + 6, inp.get('next', 8) if out else inp.get('first', 7))
    w.p32(win + 0x16, w.data(out) if out else 0)
    w.p32(win + 0x1A, len(out or b''))
    for i, content in enumerate(inp.get('queue', ())):
        e = w.entry(0x909, 0x808, content)
        w.append(win + 0x4A, e)
        if i in inp.get('leaks', ()):
            lib.quiet.add(lib.u32(e + 8))
    answers = list(inp.get('answers', ()))

    def callback(_m, a):
        return answers.pop(0) if answers else 1, [w.name(a[0]), w.read(a[1], a[2])]

    vt = lib.big_block(0x140) if side == 'orig' else addrs['vt_ours']
    w.p32(w.chitin, vt)
    m.add_stub({'name': 'MessageCallback', 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'kind': 'iat' if side == 'orig' else 'code', 'action': callback,
                'addr': vt + 0x88 if side == 'orig' else addrs['callback_ours']})
    w.lists()
    w.stub('removeall')
    # The lists hold addresses; what is on them is recorded at the end.
    w.skip['chitin'] = {net_model.NET + net_model.WINDOW + 0x88 * i + at + k
                        for i in range(6) for at in (0x2E, 0x4A) for k in range(4, 12)}
    w.snapshot()
    return m
