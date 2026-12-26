"""CNetwork inside msg_model's main object, for cases that run its bodies.

The network object and its seven windows sit at the exe's offsets on both sides
(CChitin +0x952, windows at +0x79A, 0x88 bytes each, the system window at +0xACA),
so every change to them is recorded with the block 'chitin'.  The clock, the
critical sections and the MFC pointer lists are answered here; a list entry is
compared by content, a data block by the order it was planted in.
"""
import struct

import lib_model
import msg_model

T, S, C = msg_model.T, msg_model.S, msg_model.C
NET, WINDOW, SYSTEM = 0x952, 0x79A, 0xACA
IDS = (0x101, 0x202, 0x303, 0x404, 0x505, 0x606)

FUNCS = {
    'addincoming': (0x7A1F50, '?AddToIncomingQueue@CNetworkWindow@@QAEXIIPAEI@Z', T, 4),
    'framesend': (0x7A2590, '?FrameSend@CNetworkWindow@@QAEXEG@Z', T, 2, (0xFF, 0xFFFF)),
    'checkin': (0x7A2100, '?CheckIncomingQueue@CNetworkWindow@@QAEEXZ', T, 0),
    'removein': (0x7A2DE0, '?RemoveFromIncomingQueue@CNetworkWindow@@QAEPAEAAI00AAE@Z', T, 4),
    'checkspec': (0x7A2370, '?CheckIncomingQueueSpecific@CNetworkWindow@@QAEEEE@Z', T, 2,
                  (0xFF, 0xFF)),
    'removespec': (0x7A3380,
                   '?RemoveFromIncomingQueueSpecific@CNetworkWindow@@QAEPAEEEAAI00AAE@Z', T, 6),
    'uncompress': (0x7A86E0, '?UncompressMessage@CNetwork@@QAEPAEPAEAAI@Z', T, 2),
    'removeall': (0x7A2D10, '?RemoveFromAllQueues@CNetworkWindow@@QAEXXZ', T, 0),
    'timeoutcall': (0x7A3DF0, '?TimeoutCall@CNetworkWindow@@QAEXXZ', T, 0),
    'kick': (0x7A6D10, '?KickPlayer@CNetwork@@QAEEIE@Z', T, 2, (None, 0xFF)),
    'closesession': (0x7A5A60, '?OnCloseSession@CNetwork@@QAEXXZ', T, 0),
    'addtail': (0x7FBE4E, '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z', T, 1),
    'removeat': (0x7FB3E3, '?RemoveAt@CPtrList@@QAEXPAU__POSITION@@@Z', T, 1),
}
msg_model.FUNCS.update(FUNCS)
WIN32 = {'tick': (0x847300, '?GetTickCount@@YAIXZ', 0),
         'enter': (0x8472CC, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 1),
         'leave': (0x8472C8, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 1),
         'sleep': (0x84733C, '?SleepEx@@YAIIH@Z', 2)}


def extra(*keys):
    out = {**lib_model.extra('cstring', 'mem', 'mem_ours'), **msg_model.extra('assert', *keys),
           'new1_ours': ('map', '??2@YAPAXI@Z'), 'maxtick_orig': 0x8FB9C4,
           'mg_orig': 0x8FB9CC, 'jm_orig': 0x8FB9D0,
           'mg_ours': ('map', '?MG@CNetwork@@2VCString@@B'),
           'jm_ours': ('map', '?JM@CNetwork@@2VCString@@B')}
    for key, (iat, sym, _n) in WIN32.items():
        out[key + '_orig'], out[key + '_ours'] = iat, ('map', sym)
    out.pop('removeat_ours', None)           # inlined
    return out


class Net(msg_model.World):
    def __init__(self, lib, pe, addrs, ticks=(1000, 10)):
        super().__init__(lib, pe, addrs)
        self.net = self.chitin + NET
        self.clock = list(ticks)
        for i, player in enumerate(IDS):
            self.p32(self.net + 0x74E + 4 * i, player)
        self.p32(self.net + 0x6FA, IDS[1])
        if self.side == 'orig':              # set by a static constructor
            self.p32(addrs['maxtick_orig'], 0xFFFFFFFF - 1024)
        for cell in ('mg_', 'jm_'):
            self.p32(addrs[cell + self.side], lib.new_chars(cell[:2].upper().encode()))
        if self.side == 'ours':
            self.m.add_stub({'name': 'm_new', 'kind': 'code', 'addr': addrs['new1_ours'],
                             'conv': C, 'nargs': 1, 'pop': 0, 'action': lib.m_new})
        for key, (_iat, _sym, nargs) in WIN32.items():
            self.m.add_stub({'name': key, 'addr': addrs[f'{key}_{self.side}'], 'nargs': nargs,
                             'kind': 'iat' if self.side == 'orig' else 'code',
                             'conv': S if self.side == 'orig' else C,
                             'pop': 4 * nargs if self.side == 'orig' else 0,
                             'action': getattr(self, key)})

    def tick(self, _m, _a):
        now = self.clock[0]
        self.clock[0] = (now + self.clock[1]) & 0xFFFFFFFF
        return now, None

    def enter(self, _m, a):
        return 0, [self.name(a[0])]

    leave = enter

    def sleep(self, _m, a):
        return 0, [a[0], a[1]]

    def window(self, i):
        """Window i, or the system window for None."""
        return self.net + (SYSTEM if i is None else WINDOW + 0x88 * i)

    def data(self, content):
        """A message that the code may free: a block of the memory model."""
        ptr = self.lib.m_new(self.m, [max(len(content), 1)])[0]
        self.m.uc.mem_write(ptr, content)
        self.names[ptr] = f'data {self.lib.blocks[ptr]}'
        return ptr

    # -- pointer lists: {next, prev, data} from head +4 / tail +8, count +0xC ---
    def entry(self, idfrom, idto, content):
        e = self.lib.m_new(self.m, [0x10])[0]
        for i, v in enumerate((idfrom, idto, self.data(content), len(content))):
            self.p32(e + 4 * i, v)
        return e

    def append(self, lst, value):
        node, u32 = self.lib.big_block(12), self.lib.u32
        self.lib.quiet.add(node)
        tail = u32(lst + 8)
        for i, v in enumerate((0, tail, value)):
            self.p32(node + 4 * i, v)
        self.p32(tail if tail else lst + 4, node)
        self.p32(lst + 8, node)
        self.p32(lst + 0xC, u32(lst + 0xC) + 1)
        return node

    def remove(self, lst, node):
        u32 = self.lib.u32
        after, before = u32(node), u32(node + 4)
        self.p32(before if before else lst + 4, after)
        self.p32(after + 4 if after else lst + 8, before)
        self.p32(lst + 0xC, u32(lst + 0xC) - 1)
        self.m.uc.mem_write(node, b'\xDD' * 12)

    def lists(self):
        """Working lists: AddTail and the exe's RemoveAt answered here, the contents
        of all windows' lists recorded at the end."""
        self.stub('addtail', lambda a: self.append(a[0], a[1]),
                  lambda a: [self.name(a[0]), self.read_entry(a[1])])
        if self.side == 'orig':              # inlined in ours, which frees the node itself
            self.stub('removeat', lambda a: self.remove(a[0], a[1]) or 0, False)

        def contents():
            out = []
            for i in (*range(6), None):
                for at in (0x2E, 0x4A):
                    node, prev = self.lib.u32(self.window(i) + at + 4), 0
                    while node:
                        assert self.lib.u32(node + 4) == prev, 'broken list'
                        out.append((i, hex(at), self.read_entry(self.lib.u32(node + 8))))
                        prev, node = node, self.lib.u32(node)
                    assert self.lib.u32(self.window(i) + at + 8) == prev, 'broken tail'
            return ['on the lists', out]

        self.m.at_end.append(contents)

    def read_entry(self, e):
        u32 = self.lib.u32
        ptr, size = u32(e + 8), u32(e + 0xC)
        return [hex(u32(e)), hex(u32(e + 4)), self.read(ptr, size) if ptr else None, size]
