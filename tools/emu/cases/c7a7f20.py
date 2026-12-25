"""Case 0x7A7F20 -- CNetwork::FetchMessage(INT&, INT&, DWORD&).

exe: the system window (+0xACA) first, then the players' windows in slot
order, each only with m_bInitialized == 1 (0x7A7F35, 0x7A7FBF) and an answer
of 1 from CheckIncomingQueue (0x7A2100), a player's only when the slot has an
id (0x7A7FB9).  RemoveFromIncomingQueue (0x7A2DE0) and, for a packed message,
UncompressMessage (0x7A86E0) both write the caller's dwSize; the packed block
is freed.  nMsgFrom becomes -1 for the system window (0x7A7F69) or the slot
(0x7A801B), nMsgTo m_nLocalPlayer (+0x78A).  With no message it returns NULL
and leaves all three outputs alone.

The three callees are scripted: they record the window and where the size
goes, and write a size of their own.
"""
import struct

import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::FetchMessage',
    'short': 'take the next message: system window first, then the players',
    'exe': 0x7A7F20,
    'ours': ('map', '?FetchMessage@CNetwork@@QAEPAEAAH0AAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_pPlayerID', 'm_nLocalPlayer', 'm_pSlidingWindow', 'm_SystemWindow'),
    'field_mapped': False,
    'extra': {
        'check_orig': 0x7A2100,
        'check_ours': ('map', '?CheckIncomingQueue@CNetworkWindow@@QAEEXZ'),
        'remove_orig': 0x7A2DE0,
        'remove_ours': ('map', '?RemoveFromIncomingQueue@CNetworkWindow@@QAEPAEAAI00AAE@Z'),
        'unpack_orig': 0x7A86E0,
        'unpack_ours': ('map', '?UncompressMessage@CNetwork@@QAEPAEPAEAAI@Z'),
        **lib_model.extra('mem'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    state = dict(m_pPlayerID=inp.get('ids', [0x11, 0x22, 0x33, 0x44, 0x55, 0x66]),
                 m_nLocalPlayer=3)
    m, lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                     [(n, 'ref', struct.pack('<I', 0xA5A5))
                                      for n in ('nMsgFrom', 'nMsgTo', 'dwSize')])
    size_at = m.arg_blocks[2][1]
    packed, unpacked = m._bump(0x20), m._bump(0x20)
    lib.blocks.update({packed: 'packed', unpacked: 'unpacked'})
    off = ctx['off'][side]
    window = {m.this_addr + off['m_SystemWindow']: 'system'}
    for i in range(network_fixture.PLAYERS):
        window[m.this_addr + off['m_pSlidingWindow'] + i * network_fixture.WINDOW] = i
    ready = inp.get('ready', {})
    for addr, who in window.items():
        m.uc.mem_write(addr, bytes([ready.get(who, 1)]))

    def check(_m, a):
        return inp['answer'].get(window[a[0]], 0), [window[a[0]]]

    def remove(mach, a):
        mach.uc.mem_write(a[3], struct.pack('<I', 0x111))
        mach.uc.mem_write(a[4], bytes([inp.get('packed', 0)]))
        return packed, [window[a[0]], mach._norm(a[3])]

    m.add_stub({'name': 'CheckIncomingQueue', 'kind': 'code', 'addr': addrs['check_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': check})
    m.add_stub({'name': 'RemoveFromIncomingQueue', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'action': remove})

    def unpack(mach, a):
        size = lib.u32(a[2])
        mach.uc.mem_write(a[2], struct.pack('<I', 0x222))
        return unpacked, [mach._norm(a[0]), lib.blocks[a[1]], mach._norm(a[2]), size]

    m.add_stub({'name': 'UncompressMessage', 'kind': 'code', 'addr': addrs['unpack_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': unpack})
    m.at_end.append(lambda: ['after', [lib.blocks.get(m.ret, m.ret), lib.u32(size_at)]])
    return m


SETS = {
    'nothing': dict(answer={}),
    'system': dict(answer={'system': 1, 0: 1}),
    'system-packed': dict(answer={'system': 1}, packed=1),
    'system-not-ready': dict(ready={'system': 0}, answer={'system': 1, 2: 1}),
    'player': dict(answer={0: 1, 1: 1}),
    'last-player-packed': dict(answer={5: 1}, packed=1),
    'answer-2-is-no': dict(answer={'system': 2, 1: 2, 4: 1}),
    'no-id-skipped': dict(ids=[0, 0x22, 0, 0x44, 0, 0], answer={0: 1, 2: 1, 3: 1}),
    'not-ready-skipped': dict(ready={0: 0, 1: 2}, answer={0: 1, 1: 1, 4: 1}),
}
