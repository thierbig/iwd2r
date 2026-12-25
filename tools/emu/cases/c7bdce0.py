"""CVidInf::SetDisplayMode() -- exe 0x7BDCE0, static.

Picks the display mode with the requested depth (16 when CChitin +0x2F4 is set,
else 32) and screen size and the highest frequency not above CVideo::FPS (a tie
takes the later one), then tries to set it four times: as enumerated, with
size and depth only, size only (skipped when the full-screen metrics already
match) and depth only (skipped when the desktop depth matches).  A failed third
try shows the resolution message; a failed fourth first restores the desktop,
ChangeDisplaySettings(NULL, 0), then shows the bit depth message.

DEVMODE is compared field by field; dmSize is not, it is the size of the SDK's
own structure (0x94 in the exe, 0x9C today).
"""
import struct

import lib_model
from vid3d_fixture import Fixture, draw_case

NAMES = ('EnumDisplaySettingsA', 'ChangeDisplaySettingsA', 'GetSystemMetrics', 'GetCurrentBitsPerPixels',
         'MessageBoxA', 'UtilAssert')
CASE = draw_case(0x7BDCE0, 'CVidInf::SetDisplayMode', '?SetDisplayMode@CVidInf@@SAHXZ', 'cdecl', NAMES, 'u32',
                 data=('gchitin', 'scrw', 'scrh', 'fps'),
                 extra={**lib_model.extra('cstring'),
                        'loadstring_orig': 0x800599, 'loadstring_ours': ('map', '?LoadStringA@CString@@QAEHI@Z'),
                        'game_orig': 0x8FB944, 'game_ours': ('map', '?m_sGameName@CChitin@@2VCString@@A')},
                 image=[{'name': 'FPS', 'orig': 0x8BA318, 'ours': ('map', '?FPS@CVideo@@2IA'), 'size': 4}])

# bits per pixel, width, height, frequency
MODES = [(16, 800, 600, 60), (32, 640, 480, 60), (32, 800, 600, 50), (32, 800, 600, 60), (32, 800, 600, 85),
         (32, 800, 600, 60), (32, 800, 600, 43), (32, 1024, 600, 60), (16, 800, 600, 56)]
SETS = {
    'first_try': {'change': [0]},
    'depth_16': {'change': [0], 'f2f4': 1},
    'no_match': {'change': [0], 'modes': MODES[:2]},
    'zero_frequency': {'change': [0], 'modes': MODES[:2] + [(32, 800, 600, 0)]},
    'fps_85': {'change': [0], 'fps': 85},
    'wide_screen': {'change': [0], 'screen': (1024, 600)},
    'second_try': {'change': [-1, 0]},
    'third_try': {'change': [-1, -2, 0], 'metrics': (1920, 1080), 'depth': 32},
    'height_only': {'change': [-1, -2, 0], 'metrics': (800, 1080), 'depth': 32},
    'metrics_match': {'change': [-1, -2], 'depth': 32},
    'fourth_try': {'change': [-1, -2, 0, 0], 'metrics': (1920, 1080), 'depth': 16},
    'size_message': {'change': [-1, -2, -3], 'metrics': (1920, 1080), 'depth': 16},
    'depth_message': {'change': [-1, -2, 0, -4], 'metrics': (1920, 1080), 'depth': 16},
    'depth_message_no_size': {'change': [-1, 1, -4], 'depth': 16},
    'depth_message_16': {'change': [-1, 1, -4], 'depth': 32, 'f2f4': 1},
    'no_modes_asserts': {'change': [0], 'modes': []},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, (), 'cdecl')
    lib = lib_model.Lib(f.m, side, addrs)
    modes, change = inp.get('modes', MODES), list(inp['change'])
    metrics = inp.get('metrics', (800, 600))

    def enum(_f, a):
        ok = a[1] < len(modes)
        if ok:
            bpp, w, h, hz = modes[a[1]]
            f.put(a[2] + 0x28, '<I', 0x5C0000)
            f.put(a[2] + 0x68, '<5I', bpp, w, h, 0, hz)
        return int(ok), [a[0], a[1]]

    def set_mode(_f, a):
        if not a[0]:
            return 0, ['NULL', a[1]]
        fields, (bpp, w, h, flags, hz) = f.get(a[0] + 0x28), f.get(a[0] + 0x68, '<5I')
        return change.pop(0), [hex(fields), bpp, w, h, flags, hz, hex(a[1])]

    f.stub('EnumDisplaySettingsA', action=enum)
    f.stub('ChangeDisplaySettingsA', action=set_mode)
    f.stub('GetSystemMetrics', action=lambda _f, a: ({0x10: metrics[0], 0x11: metrics[1]}[a[0]], [a[0]]))
    f.stub('GetCurrentBitsPerPixels', ret=inp.get('depth', 0))
    f.stub('MessageBoxA', action=lambda _f, a: (1, [a[0], lib.chars(a[1]), lib.chars(a[2]), a[3]]))
    f.stub('UtilAssert', noreturn=True)

    def load_string(_m, a):
        lib.put(a[0], b'string %d' % a[1])
        return 1, [a[1]]
    f.m.add_stub({'name': 'LoadString', 'kind': 'code', 'addr': f.cell('loadstring'), 'conv': 'thiscall',
                  'nargs': 1, 'pop': 4, 'action': load_string})
    vt = f.vtable(f.chitin)
    f.slot(vt, 0xB4, 'GetSavedBitsPerPixel', 0, ret=24)
    f.slot(vt, 0x1C, 'GetIDSSetGameResolution', 0, ret=1001)
    f.slot(vt, 0x20, 'GetIDSSetGameBitDepth', 0, ret=1002)
    if side == 'orig':
        f.put(0x8C1758, '<I', lib.empty)                 # afxEmptyString, copied by the inline constructor
    f.put(f.cell('game'), '<I', lib.new_chars(b'Icewind Dale II'))
    f.put(f.ch('field_2F4'), '<I', inp.get('f2f4', 0))
    f.put(f.cell('scrw'), '<H', inp.get('screen', (800, 600))[0])
    f.put(f.cell('scrh'), '<H', inp.get('screen', (800, 600))[1])
    f.put(f.cell('fps'), '<I', inp.get('fps', 60))
    return f.m
