"""Case 0x7A8150 -- CNetwork::PeekMessage_().

exe: 0 without a session (0x7A815B); then the system window (+0xACA), then the
six player windows (+0x79A, 0x88 apart), each asked through
CNetworkWindow::CheckIncomingQueue (0x7A2100) only when its first byte
(m_bInitialized) is 1, a player window only when the slot has an id
(0x7A818C).  The first window that answers exactly 1 ends the search.

CheckIncomingQueue is scripted by window; the calls compare with the window
they were made on, so order, offsets and the skipped windows are all checked.
"""
import network_fixture

CASE = {
    'name': 'CNetwork::PeekMessage_',
    'short': 'any window with a message waiting: system first, then the players',
    'exe': 0x7A8150,
    'ours': ('map', '?PeekMessage_@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished', 'm_pPlayerID', 'm_pSlidingWindow', 'm_SystemWindow'),
    'field_mapped': False,
    'extra': {
        'check_orig': 0x7A2100,
        'check_ours': ('map', '?CheckIncomingQueue@CNetworkWindow@@QAEEXZ'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    state = dict(m_bConnectionEstablished=inp.get('open', 1),
                 m_pPlayerID=inp.get('ids', [0x11, 0x22, 0x33, 0x44, 0x55, 0x66]))
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state)
    off = ctx['off'][side]
    window = {m.this_addr + off['m_SystemWindow']: 'system'}
    for i in range(network_fixture.PLAYERS):
        window[m.this_addr + off['m_pSlidingWindow'] + i * network_fixture.WINDOW] = i
    ready = inp.get('ready', {})
    for addr, who in window.items():
        m.uc.mem_write(addr, bytes([ready.get(who, 1)]))
    m.add_stub({'name': 'CheckIncomingQueue', 'kind': 'code', 'addr': addrs['check_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': lambda _m, a: (inp['answer'].get(window[a[0]], 0), [window[a[0]]])})
    return m


SETS = {
    'no-session': dict(open=0, answer={'system': 1}),
    'nothing': dict(answer={}),
    'system': dict(answer={'system': 1, 0: 1}),
    'system-not-ready': dict(ready={'system': 0}, answer={'system': 1, 2: 1}),
    'first-player': dict(answer={0: 1}),
    'last-player': dict(answer={5: 1}),
    'answer-2-is-no': dict(answer={'system': 2, 1: 2, 3: 1}),
    'no-id-skipped': dict(ids=[0, 0x22, 0, 0x44, 0, 0], answer={0: 1, 2: 1, 5: 1}),
    'not-ready-skipped': dict(ready={0: 0, 1: 2}, answer={0: 1, 1: 1, 4: 1}),
    'session-flag-2': dict(open=2, answer={4: 1}),
}
