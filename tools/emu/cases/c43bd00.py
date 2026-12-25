"""CBaldurMessage::VersionServer (exe 0x43BD00) - BOOLEAN thiscall(CString
player), the CString by value, ret 4: the host tells a joining player which
version he runs.

  0x43BD25  no session, or not hosting                       -> FALSE
  0x43BD6B  the player is the host himself (the local name, CChitin+0x1050)
                                                             -> FALSE
  0x43BDCE  sscanf(m_sVersionNumber 0x8FB940, "%d, %d", major, minor)
  0x43BDEF  "v%d.%d.%s" of major, minor and m_sBuildNumber (0x8FB938)
  0x43BE13  a buffer of (length & 0xFF) + 7 bytes: the static one up to 0x4000
  0x43BE9F  3 (the number of fields), length byte, the characters, 0 (no
            expansion), the frame rate (0x8B9E48)
  0x43BF0A  SendSpecificMessage(player, 0xA00 = guaranteed | joining players,
            0x56, 0x73, buffer, size)                        -> TRUE

The session bytes and the names are planted and read for real.  Strings and
sscanf run on lib_model; the send is stubbed and records the whole payload.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::VersionServer',
    'short': 'CBaldurMessage VersionServer',
    'exe': 0x43BD00,
    'ours': ('map', '?VersionServer@CBaldurMessage@@QAEEVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'build_orig': 0x8FB938, 'build_ours': ('map', '?m_sBuildNumber@CChitin@@2VCString@@A'),
        'version_orig': 0x8FB940, 'version_ours': ('map', '?m_sVersionNumber@CChitin@@2VCString@@A'),
        'rate_orig': 0x8B9E48, 'rate_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
        'send_orig': 0x7A84F0,
        'send_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        **lib_model.extra('cstring', 'crt_num', 'mem_ours', without=('c_strtol', 'c_memset')),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    net, is_open, hosting, local = 0x952, 0x6E0, 0x6E1, 0x6FE
    if side == 'ours':
        import layout
        net = layout.our_offsets(ctx['pdb'], 'CChitin')['cNetwork'][0]
        net_o = layout.our_offsets(ctx['pdb'], 'CNetwork')
        is_open, hosting, local = (net_o[n][0] for n in ('m_bConnectionEstablished', 'm_bIsHost',
                                                         'm_sLocalPlayerName'))
    this, chitin, arg = blk_alloc(0xF8), blk_alloc(0x1100), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('sPlayerName', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    m.set_arg('sPlayerName', 0, struct.pack('<I', lib.new_chars(inp.get('player', b'Ann'))))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + net + is_open, bytes([inp.get('open', 1)]))
    m.uc.mem_write(chitin + net + hosting, bytes([inp.get('host', 1)]))
    m.uc.mem_write(chitin + net + local, struct.pack('<I', lib.new_chars(inp.get('local', b'Host'))))
    for key, text in (('version', inp.get('version', b'2, 1')), ('build', inp.get('build', b'0615'))):
        m.uc.mem_write(addrs[f'{key}_{side}'], struct.pack('<I', lib.new_chars(text)))
    m.uc.mem_write(addrs['rate_' + side], struct.pack('<I', inp.get('rate', 30)))

    def send(mach, a):
        return 1, [a[0] == chitin + net, lib.get(a[1]), hex(a[2]), a[3] & 0xFF, a[4] & 0xFF,
                   bytes(mach.uc.mem_read(a[5], a[6])), a[6]]

    m.add_stub({'name': 'SendSpecificMessage', 'kind': 'code', 'addr': addrs['send_' + side],
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18, 'action': send})
    return m


SETS = {
    'no-session': dict(open=0),
    'client': dict(host=0),
    'the-host-himself': dict(player=b'Host'),
    'other-case': dict(player=b'host'),
    'sent': dict(),
    'other-version': dict(version=b'12, 34', build=b'1003', rate=60),
    'no-build': dict(build=b''),
    'nameless-player': dict(player=b''),
    'both-nameless': dict(player=b'', local=b''),
    'length-wraps': dict(build=b'0123456789' * 30),
}
