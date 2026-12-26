"""CBaldurMessage::OnDemandSettingsNightmareMode (exe 0x43D810) - BOOL
thiscall(INT nMsgFrom), ret 4.

  0x43D83D  no session (CChitin+0x1032 zero)  -> FALSE
  0x43D84F  not hosting (CChitin+0x1033 zero) -> FALSE
  0x43D863  CNetwork::GetPlayerName(nMsgFrom, name)
  0x43D86F  SendSettingsNightmareMode(name) of the same object, its result
            dropped                           -> TRUE

The two session bytes are planted and read for real on both sides.  Both callees
are stubbed and compared by content: the name GetPlayerName gives is the one
that must reach the send.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::OnDemandSettingsNightmareMode',
    'short': 'CBaldurMessage OnDemandSettingsNightmareMode',
    'exe': 0x43D810,
    'ours': ('map', '?OnDemandSettingsNightmareMode@CBaldurMessage@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'name_orig': 0x7A7240, 'name_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'send_orig': 0x43D3D0,
        'send_ours': ('map', '?SendSettingsNightmareMode@CBaldurMessage@@QAEHABVCString@@@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    net, is_open, hosting = 0x952, 0x6E0, 0x6E1
    if side == 'ours':
        import layout
        net = layout.our_offsets(ctx['pdb'], 'CChitin')['cNetwork'][0]
        net_o = layout.our_offsets(ctx['pdb'], 'CNetwork')
        is_open, hosting = net_o['m_bConnectionEstablished'][0], net_o['m_bIsHost'][0]
    this, chitin, arg = blk_alloc(0xF8), blk_alloc(0x1100), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('nMsgFrom', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['sender']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + net + is_open, bytes([inp['open']]))
    m.uc.mem_write(chitin + net + hosting, bytes([inp['host']]))

    def getname(_m, a):
        lib.put(a[2], inp['name'])
        return 0, [a[0] == chitin + net, lib_model._signed(a[1])]

    def send(_m, a):
        return inp.get('sent', 1), [a[0] == this, lib.get(a[1])]

    for name, key, nargs, action in (('GetPlayerName', 'name', 2, getname),
                                     ('SendSettingsNightmareMode', 'send', 1, send)):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    return m


SETS = {
    'no-session': dict(open=0, host=1, sender=1, name=b'Ann'),
    'client': dict(open=1, host=0, sender=1, name=b'Ann'),
    'host': dict(open=1, host=1, sender=1, name=b'Ann'),
    'host-other-byte': dict(open=2, host=2, sender=5, name=b'Bob'),
    'send-fails': dict(open=1, host=1, sender=0, name=b'Ann', sent=0),
    'no-name': dict(open=1, host=1, sender=3, name=b''),
}
