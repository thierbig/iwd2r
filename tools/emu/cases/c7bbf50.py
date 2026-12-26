"""CVideo::SetPixelFormat (0x7BBF50): fills a PIXELFORMATDESCRIPTOR,
chooses and sets the format on the device context; each failure loads its own
string, shows it under the game's name and returns FALSE.

The descriptor's 40 bytes are compared at both calls (32 colour bits, or 16
with g_pChitin->field_2F4 set).  The two string ids come from different
virtuals (+0x14, +0x18), and the message box shows the text loaded for the id.
Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVideo::SetPixelFormat',
    'short': 'CVideo::SetPixelFormat',
    'exe': 0x7BBF50,
    'ours': ('map', '?SetPixelFormat@CVideo@@QAEHPAUHDC__@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x168,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gch_orig': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # the pointer cells 0x7D8E80 fills after GetProcAddress/from gdi32
        'choose_orig': 0xA0E188,
        'choose_ours': ('map', '?ChoosePixelFormat@CChitin3d@@2P6GHPAUHDC__@@PBUPIXELFORMATDESCRIPTOR@@@ZA'),
        'set_orig': 0xA0E184,
        'set_ours': ('map', '?SetPixelFormat@CChitin3d@@2P6GHPAUHDC__@@HPBUPIXELFORMATDESCRIPTOR@@@ZA'),
        'gamename_orig': 0x8FB944,
        'gamename_ours': ('map', '?m_sGameName@CChitin@@2VCString@@A'),
        'loadstr_orig': 0x800599,
        'loadstr_ours': ('map', '?LoadStringA@CString@@QAEHI@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'MessageBoxA_ours': ('map', '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'colour32': {'bpp': 32, 'f2f4': 0, 'choose': 7, 'set': 1},
    'colour16': {'bpp': 32, 'f2f4': 1, 'choose': 7, 'set': 1},
    'any_flag': {'bpp': 16, 'f2f4': 0x80000000, 'choose': -1, 'set': 5},
    'no_format': {'bpp': 16, 'f2f4': 0, 'choose': 0, 'set': 1},
    'set_fails': {'bpp': 16, 'f2f4': 1, 'choose': 3, 'set': 0},
}
HDC = 0x5150


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', CASE['this_size'],
               [('hDC', HDC, 'val')])
    gch = r.block(0xA00)
    r.poke(r.a('gch'), gch)
    r.poke(gch + r.off(0x2F4, 'CChitin', 'field_2F4'), inp['f2f4'])
    r.vtable(gch, {
        0x14: ('CChitin::GetIDSChoosePixelFormat', 0, 0x141),
        0x18: ('CChitin::GetIDSSetPixelFormat', 0, 0x181),
        0xB4: ('CChitin::GetSavedBitsPerPixel', 0, inp['bpp'])})

    def pfd(at):
        def action(m, raw):
            rec = [m._norm(v) for v in raw]
            rec[at] = bytes(m.uc.mem_read(raw[at], 40)).hex()
            return inp['set' if at == 2 else 'choose'], rec
        return action
    r.stub('ChoosePixelFormat', r.a('choose'), 'stdcall', 2, kind='iat', action=pfd(1))
    r.stub('SetPixelFormat', r.a('set'), 'stdcall', 3, kind='iat', action=pfd(2))

    # CString: one character pointer on both sides
    r.poke(r.a('gamename'), r.block(8, b'title'))

    def load(m, raw):
        r.poke(raw[0], r.block(16, b'string %x' % raw[1]))
        return 1, [raw[1]]

    def box(m, raw):
        return 1, [raw[0], m._cstr_at(raw[1]), m._cstr_at(raw[2]), raw[3]]
    r.stub('CString::LoadStringA', r.a('loadstr'), 'thiscall', 1, action=load)
    r.stub('CString::~CString', r.a('dtor'), 'thiscall', 0)
    r.m.stubs[r.a('dtor')]['inline_ok'] = True
    r.user32('MessageBoxA', 0x8474E8, 4, action=box)
    return r.m
