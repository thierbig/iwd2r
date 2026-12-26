"""CBaldurMessage::DemandCharacterSlot (exe 0x42F100) - BOOLEAN thiscall(SHORT slot,
BOOLEAN from host, SHORT player): asks another machine for a character.

  0x42F130  no session: 0
  0x42F144  "from host" is exactly 1: the host's name, 0 on the host itself; any
            other value: the name of the player (0x42F1A8)
  0x42F1B7  an empty name: 0
  0x42F221  the slot as a word, sent guaranteed with the bytes 0x84CF9F / 0x84CFA2
  0x42F269  "from host" not 0: wait for the reply 0x84CFA3, taking the messages that
            block others, marking the screen stale and sleeping 60 ms each round; a
            session that ends meanwhile gives 0
  0x42F347  the reply goes to OnDemandCharacterSlotReply with the player's number,
            and is freed; 1
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0x10, 'CBaldurMessage::DemandCharacterSlot', 'DemandCharacterSlot', 0x42F100,
    ('map', '?DemandCharacterSlot@CBaldurMessage@@QAEEFEF@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), **msg_model.STATIC,
     **msg_model.extra('send', 'peek', 'fetch', 'playername', 'blocking', 'demandreply'),
     'sleep_orig': 0x84733C, 'sleep_ours': ('map', '?SleepEx@@YAIIH@Z')}, returns='u8')

SETS = {
    'closed': dict(from_host=1, open_=0),
    'host-asks-itself': dict(from_host=1, host=1),
    'client-reply-there': dict(from_host=1),
    'client-waits': dict(from_host=1, peeks=[0, 0, 0, 1]),
    'client-session-ends': dict(from_host=1, peeks=[0, 0, 0], ends=2),
    'client-ends-first-round': dict(from_host=1, peeks=[0], ends=1),
    'client-no-host': dict(from_host=1, hostname=None),
    'player': dict(from_host=0),
    'player-on-host': dict(from_host=0, host=1),
    'player-unknown': dict(from_host=0, name=b''),
    'player-negative': dict(from_host=0, player=-1),
    'other-byte': dict(from_host=2, host=1, peeks=[0, 1]),
    'slot-negative': dict(from_host=1, slot=-3, player=0x7FFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    args = ('slot', 'from_host', 'player')
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10,
                [(n, blk_alloc(4), 4, 'val') for n in args])
    # the exe reads the byte and the words only: something is in the upper bits
    m.set_arg('slot', 0, struct.pack('<hH', inp.get('slot', 4), 0x5A5A))
    m.set_arg('from_host', 0, struct.pack('<I', 0x330000 | inp['from_host']))
    m.set_arg('player', 0, struct.pack('<hH', inp.get('player', 5), 0x5A5A))
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    w.session(**{k: inp[k] for k in ('open_', 'host', 'hostname') if k in inp})
    w.names[m.this_addr] = 'this'
    w.send()
    peeks, rounds = list(inp.get('peeks', [1])), []
    text = lambda a: [a[0] == w.chitin + 0x952, lib.get(a[1]), hex(a[2] & 0xFF), hex(a[3] & 0xFF)]
    w.stub('peek', lambda a: peeks.pop(0) if peeks else 0, text)

    def fetch(a):
        reply = lib.m_new(m, [8])[0]
        w.names[reply] = 'reply'
        w.p32(a[4], 0x1234)
        return reply

    def playername(a):
        lib.put(a[2], inp.get('name', b'PLAYER'))
        return 0

    def sleep(_m, a):
        rounds.append(1)
        if len(rounds) == inp.get('ends'):
            w.p8(w.chitin + 0x1032, 0)
        return 0, [a[0], a[1]]

    w.stub('fetch', fetch, text)
    w.stub('playername', playername, lambda a: [a[0] == w.chitin + 0x952, hex(a[1])])
    w.stub('blocking')
    w.stub('demandreply', 1, lambda a: [hex(a[1]), w.name(a[2]), hex(a[3])])
    m.add_stub({'name': 'SleepEx', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep_' + side], 'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0, 'action': sleep})
    w.snapshot()
    return m
