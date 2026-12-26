"""Case 0x7A81C0 -- CNetwork::PeekSpecificMessage(const CString&, BYTE, BYTE).

exe: an empty name returns 0 (0x7A81D2, 0x7A81DC).  The first slot with the
name AND the flag == 1 (0x7A81F8) is the player; a hidden slot of the same
name is passed over.  Its window (+0x79A + n * 0x88) must have m_bInitialized
== 1 (0x7A822E) and CheckIncomingQueueSpecific(type, subtype) (0x7A2370, type
pushed last) must answer exactly 1; no later slot is tried.

The window check is scripted; the calls compare with the window and the two
message bytes.
"""
import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::PeekSpecificMessage',
    'short': 'a waiting message of one type from one visible player',
    'exe': 0x7A81C0,
    'ours': ('map', '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pbPlayerVisible', 'm_pSlidingWindow'),
    'field_mapped': False,
    'extra': {
        'check_orig': 0x7A2370,
        'check_ours': ('map', '?CheckIncomingQueueSpecific@CNetworkWindow@@QAEEEE@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    state = {k: network_fixture.TABLE[k] for k in ('m_psPlayerName', 'm_pbPlayerVisible')}
    m, _lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                      [('sPlayerName', 'str', inp['name']),
                                       ('nSpecMsgType', 'val', 0x4D),
                                       ('nSpecMsgSubType', 'val', 0x73)])
    window = {}
    for i in range(network_fixture.PLAYERS):
        addr = m.this_addr + ctx['off'][side]['m_pSlidingWindow'] + i * network_fixture.WINDOW
        window[addr] = i
        m.uc.mem_write(addr, bytes([inp.get('ready', 1)]))
    m.add_stub({'name': 'CheckIncomingQueueSpecific', 'kind': 'code',
                'addr': addrs['check_' + side], 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': lambda _m, a: (inp.get('answer', 1),
                                         [window[a[0]], a[1] & 0xFF, a[2] & 0xFF])})
    return m


SETS = {
    'waiting': dict(name=b'Drizzt'),
    'nothing': dict(name=b'Drizzt', answer=0),
    'answer-2-is-no': dict(name=b'Drizzt', answer=2),
    # the first Bruenor (slot 1) is not visible, the second (slot 4) is
    'twice-hidden-first': dict(name=b'Bruenor'),
    'hidden': dict(name=b'Wulfgar'),
    'flag-2': dict(name=b'Regis'),
    'not-ready': dict(name=b'Drizzt', ready=0),
    'ready-2': dict(name=b'Drizzt', ready=2),
    'unknown': dict(name=b'Catti-brie'),
    'empty': dict(name=b''),
}
