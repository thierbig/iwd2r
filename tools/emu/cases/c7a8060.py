"""Case 0x7A8060 -- CNetwork::FetchSpecificMessage(const CString&, BYTE, BYTE,
DWORD&).

exe: the player is the slot with the name and flag == 1 (0x7A80A1), hidden
namesakes passed over, an empty name nobody (0x7A8084).  NULL unless its
window has m_bInitialized == 1 (0x7A80DA) and CheckIncomingQueueSpecific
(0x7A2370) answers 1.  RemoveFromIncomingQueueSpecific (0x7A3380) gets the
CALLER's dwSize (0x7A80F3 loads the argument, 0x7A8100 pushes it), and so does
UncompressMessage (0x7A812A), after which the packed block is freed.  The NULL
returns leave dwSize alone.

The three callees are scripted: they record the window, the message bytes and
where the size goes, and write a size of their own.
"""
import struct

import lib_model
import network_fixture

CASE = {
    'name': 'CNetwork::FetchSpecificMessage',
    'short': 'take one message of one type from one player, size to the caller',
    'exe': 0x7A8060,
    'ours': ('map', '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_psPlayerName', 'm_pbPlayerVisible', 'm_pSlidingWindow'),
    'field_mapped': False,
    'extra': {
        'check_orig': 0x7A2370,
        'check_ours': ('map', '?CheckIncomingQueueSpecific@CNetworkWindow@@QAEEEE@Z'),
        'remove_orig': 0x7A3380,
        'remove_ours': ('map', '?RemoveFromIncomingQueueSpecific@CNetworkWindow@@QAEPAEEEAAI00AAE@Z'),
        'unpack_orig': 0x7A86E0,
        'unpack_ours': ('map', '?UncompressMessage@CNetwork@@QAEPAEPAEAAI@Z'),
        **lib_model.extra('cstring', 'mem'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    state = {k: network_fixture.TABLE[k] for k in ('m_psPlayerName', 'm_pbPlayerVisible')}
    m, lib = network_fixture.machine(side, pe, addrs, ctx, CASE, state,
                                     [('sPlayerName', 'str', inp['name']),
                                      ('nSpecMsgType', 'val', 0x4D),
                                      ('nSpecMsgSubType', 'val', 0x73),
                                      ('dwSize', 'ref', struct.pack('<I', 0xA5A5))])
    size_at = m.arg_blocks[3][1]
    packed, unpacked = m._bump(0x20), m._bump(0x20)
    lib.blocks.update({packed: 'packed', unpacked: 'unpacked'})
    window = {}
    for i in range(network_fixture.PLAYERS):
        addr = m.this_addr + ctx['off'][side]['m_pSlidingWindow'] + i * network_fixture.WINDOW
        window[addr] = i
        m.uc.mem_write(addr, bytes([inp.get('ready', 1)]))

    def check(_m, a):
        return inp.get('answer', 1), [window[a[0]], a[1] & 0xFF, a[2] & 0xFF]

    def remove(mach, a):
        mach.uc.mem_write(a[5], struct.pack('<I', 0x111))
        mach.uc.mem_write(a[6], bytes([inp.get('packed', 0)]))
        return packed, [window[a[0]], a[1] & 0xFF, a[2] & 0xFF, mach._norm(a[5])]

    m.add_stub({'name': 'CheckIncomingQueueSpecific', 'kind': 'code',
                'addr': addrs['check_' + side], 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': check})
    m.add_stub({'name': 'RemoveFromIncomingQueueSpecific', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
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
    'plain': dict(name=b'Drizzt'),
    'packed': dict(name=b'Drizzt', packed=1),
    'packed-2': dict(name=b'Drizzt', packed=2),
    'twice-hidden-first': dict(name=b'Bruenor'),
    'hidden': dict(name=b'Wulfgar'),
    'flag-2': dict(name=b'Regis'),
    'nothing': dict(name=b'Drizzt', answer=0),
    'answer-2-is-no': dict(name=b'Drizzt', answer=2),
    'not-ready': dict(name=b'Drizzt', ready=0),
    'ready-2': dict(name=b'Drizzt', ready=2),
    'unknown': dict(name=b'Catti-brie'),
    'empty': dict(name=b''),
}
