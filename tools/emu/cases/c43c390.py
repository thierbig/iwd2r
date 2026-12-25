"""CBaldurMessage::PollSpecificMessageType (exe 0x43C390) - BYTE* thiscall(
BYTE type, BYTE subtype, INT& from, DWORD& size), ret 0x10.

Players 0..5 in order.  A player whose GetPlayerID (0x7A7220) is not 0 is asked
for by name (0x7A7240) and peeked at (0x7A81C0, `cmp al,1`); the first with a
message has it fetched (0x7A8060) and his number stored in `from`.  Nobody:
NULL, both references untouched.

The four CNetwork calls are stubbed and compared by content (player number,
name, type and subtype at their byte).  The exe fetches into a local and copies
it to `size` afterwards; ours passes the reference on.  The stub writes the size
through whichever it gets and the final value is compared.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::PollSpecificMessageType',
    'short': 'CBaldurMessage PollSpecificMessageType',
    'exe': 0x43C390,
    'ours': ('map', '?PollSpecificMessageType@CBaldurMessage@@QAEPAEEEAAHAAI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'id_orig': 0x7A7220, 'id_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'name_orig': 0x7A7240, 'name_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'peek_orig': 0x7A81C0,
        'peek_ours': ('map', '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
        'fetch_orig': 0x7A8060,
        'fetch_ours': ('map', '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    net = 0x952
    if side == 'ours':
        import layout
        net = layout.our_offsets(ctx['pdb'], 'CChitin')['cNetwork'][0]
    this, chitin = blk_alloc(0xF8), blk_alloc(0x1100)
    args = [(n, blk_alloc(4), 4, mode) for n, mode in
            (('type', 'val'), ('subtype', 'val'), ('from', 'ref'), ('size', 'ref'))]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, args)
    lib = lib_model.Lib(m, side, addrs)
    m.set_arg('type', 0, bytes([inp['type']]))
    m.set_arg('subtype', 0, bytes([inp['subtype']]))
    m.set_arg('from', 0, b'\xEE' * 4)
    m.set_arg('size', 0, b'\xDD' * 4)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    ids, peeks = inp['ids'], inp['peeks']

    def getid(_m, a):
        return ids[a[1]], [a[0] == chitin + net, a[1]]

    def getname(_m, a):
        lib.put(a[2], b'player %d' % a[1])
        return 0, [a[0] == chitin + net, a[1]]

    def peek(_m, a):
        name = lib.get(a[1])
        return 0xCC00 | peeks[int(name[-1:])], [a[0] == chitin + net, name, a[2] & 0xFF, a[3] & 0xFF]

    def fetch(mach, a):
        mach.uc.mem_write(a[4], struct.pack('<I', inp['size']))
        mach._rec_write(a[4], 4, inp['size'])
        return inp['data'], [a[0] == chitin + net, lib.get(a[1]), a[2] & 0xFF, a[3] & 0xFF]

    for name, key, nargs, action in (('GetPlayerID', 'id', 1, getid),
                                     ('GetPlayerName', 'name', 2, getname),
                                     ('PeekSpecificMessage', 'peek', 3, peek),
                                     ('FetchSpecificMessage', 'fetch', 4, fetch)):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    m.at_end.append(lambda: ['after', [m.uc.mem_read(args[2][1], 4).hex(),
                                       m.uc.mem_read(args[3][1], 4).hex()]])
    return m


ALL = [7, 8, 9, 10, 11, 12]
MSG = dict(type=0x4D, subtype=0x73, size=0x123, data=0x55667788)
SETS = {
    'nobody': dict(MSG, ids=[0] * 6, peeks=[1] * 6),
    'no-message': dict(MSG, ids=ALL, peeks=[0] * 6),
    'first': dict(MSG, ids=ALL, peeks=[1] * 6),
    'third': dict(MSG, ids=ALL, peeks=[0, 0, 1, 1, 0, 0]),
    'last': dict(MSG, ids=[7, 0, 0, 0, 0, 12], peeks=[0, 1, 1, 1, 1, 1]),
    'peek-other-value': dict(MSG, ids=ALL, peeks=[2, 0xFF, 0, 0, 1, 0]),
    'negative-id': dict(MSG, ids=[0xFFFFFFFF, 0, 0, 0, 0, 0], peeks=[1] * 6),
    'fetch-null': dict(MSG, ids=ALL, peeks=[0, 1, 1, 0, 0, 0], size=0, data=0),
    'high-type': dict(MSG, type=0xF0, subtype=0x81, ids=ALL, peeks=[0, 0, 0, 1, 0, 0]),
}
