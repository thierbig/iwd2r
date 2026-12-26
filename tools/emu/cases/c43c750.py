"""CBaldurMessage::GetGameSpyQueryBasic (exe 0x43C750) - BOOLEAN thiscall(
CString& response), ret 4.

  0x43C78F  g_pChitin->GetGameSpyGameName(name)    virtual, slot 0xEC
  0x43C79E  version = CChitin::m_sBuildNumber (0x8FB938)
  0x43C7B9  g_pBaldurChitin->GetIniFileName()      virtual, slot 0xA0
  0x43C7E3  GetPrivateProfileStringA("GameSpy", "Location", "US", buffer of
            128, 128, the ini file)
  0x43C7EF  ReleaseBuffer(-1)
  0x43C80D  "\\gamename\\%s\\gamever\\%s\\location\\%s" -> TRUE

The two virtual calls go through a planted vtable on the exe side and through
CBaldurChitin's own on ours.  The profile read is recorded with every argument
by content, strings and the format run on lib_model, and the response text is
recorded by its store.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::GetGameSpyQueryBasic',
    'short': 'CBaldurMessage GetGameSpyQueryBasic',
    'exe': 0x43C750,
    'ours': ('map', '?GetGameSpyQueryBasic@CBaldurMessage@@QAEEAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'build_orig': 0x8FB938, 'build_ours': ('map', '?m_sBuildNumber@CChitin@@2VCString@@A'),
        'version_orig': 0x8FB940, 'version_ours': ('map', '?m_sVersionNumber@CChitin@@2VCString@@A'),
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'gamename_ours': ('map', '?GetGameSpyGameName@CBaldurChitin@@UAEXAAVCString@@@Z'),
        'ini_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'profile_orig': 0x84730C,
        'profile_ours': ('map', '?GetPrivateProfileStringA@@YAIPBD00PADI0@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    this, arg, vt = blk_alloc(0xF8), blk_alloc(4), blk_alloc(0x100)
    chitin, baldur = blk_alloc(0x10), blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('sResponse', arg, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    m.set_arg('sResponse', 0, struct.pack('<I', lib.new_chars(b'old')))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', baldur))
    for obj in (chitin, baldur):
        m.uc.mem_write(obj, struct.pack('<I', vt if side == 'orig' else addrs['vt_ours']))
    m.uc.mem_write(addrs['build_' + side], struct.pack('<I', lib.new_chars(inp['build'])))
    m.uc.mem_write(addrs['version_' + side], struct.pack('<I', lib.new_chars(b'2, 1')))
    ini = lib.new_chars(b'.\\icewind2.ini')

    def gamename(_m, a):
        lib.put(a[1], inp['game'])
        return 0, [a[0] == chitin]

    def profile(mach, a):
        app, key, default, out, size, path = a
        text = (lib.chars(default) if inp['ini'] is None else inp['ini'])[:size - 1]
        mach.uc.mem_write(out, text + b'\0')
        room = lib.u32(out - 4) >= size
        return len(text), [lib.chars(app), lib.chars(key), lib.chars(default), room, size, lib.chars(path)]

    for name, slot, nargs, action in (('GetGameSpyGameName', 0xEC, 1, gamename),
                                      ('GetIniFileName', 0xA0, 0, lambda _m, a: (ini, [a[0] == baldur]))):
        where = ({'kind': 'iat', 'addr': vt + slot} if side == 'orig' else
                 {'kind': 'code', 'addr': addrs['gamename_ours' if nargs else 'ini_ours']})
        m.add_stub({'name': name, **where, 'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                    'action': action})
    # WINAPI pops its arguments; our compat function is cdecl
    m.add_stub({'name': 'GetPrivateProfileStringA', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['profile_' + side], 'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 6, 'pop': 0x18 if side == 'orig' else 0, 'action': profile})
    return m


SETS = {
    'default': dict(game=b'icewind2', build=b'0615', ini=None),
    'set': dict(game=b'icewind2', build=b'0615', ini=b'CA'),
    'empty': dict(game=b'', build=b'', ini=b''),
    'long': dict(game=b'icewind2', build=b'0615', ini=b'x' * 200),
}
