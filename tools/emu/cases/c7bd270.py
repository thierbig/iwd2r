"""CVidMode::RenderTint3d(COLORREF, const CRect&) -- exe 0x7BD270, static.

Area lighting over the view: a glBlendFunc(DST_COLOR, SRC_COLOR) quad whose
colour is the tint after the active mode's brightness (+0xA8) and gamma (+0xA9)
corrections, each byte over 512.  Brightness works on byte complements
(0x7BD2C8..0x7BD2FF); gamma multiplies by 8 + correction, divides by 8 and
clamps at 255.
"""
import struct

from vid3d_fixture import GL_DRAW, Fixture, draw_case

CASE = draw_case(0x7BD270, 'CVidMode::RenderTint3d', '?RenderTint3d@CVidMode@@SAXIABVCRect@@@Z')

VIEW = (0, 0, 800, 433)
SETS = {
    'plain': {'rgb': (1, 128, 255), 'r': VIEW},
    'bright_10': {'rgb': (0, 100, 255), 'r': VIEW, 'bright': 10},
    'bright_40': {'rgb': (90, 30, 200), 'r': (7, -9, 1023, 767), 'bright': 40},
    'bright_max': {'rgb': (48, 32, 16), 'r': VIEW, 'bright': 255},
    'gamma_1': {'rgb': (255, 228, 227), 'r': VIEW, 'gamma': 1},
    'gamma_5': {'rgb': (158, 157, 100), 'r': VIEW, 'gamma': 5},
    'gamma_max': {'rgb': (1, 7, 0), 'r': VIEW, 'gamma': 255},
    'both': {'rgb': (20, 50, 80, 255), 'r': VIEW, 'bright': 25, 'gamma': 3},
    'large_rect': {'rgb': (128, 128, 128), 'r': (33554433, -33554435, 2147483647, -2147483648)},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, GL_DRAW, 'cdecl',
                args=[('rgbTint', bytes(inp['rgb']).ljust(4, b'\0'), 'val'),
                      ('rClip', struct.pack('<4i', *inp['r']), 'ref')])
    f.put(f.vm + f.o('CVidMode', 'm_nBrightnessCorrection'), '<B', inp.get('bright', 0))
    f.put(f.vm + f.o('CVidMode', 'm_nGammaCorrection'), '<B', inp.get('gamma', 0))
    return f.m
