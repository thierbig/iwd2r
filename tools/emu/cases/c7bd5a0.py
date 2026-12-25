"""CVidMode::RenderFlash3d(COLORREF, const CRect&) -- exe 0x7BD5A0, static.

Opaque quad over the clip rectangle: glDisable(TEXTURE_2D), one glColor4f with
each byte over 255 (0x84EDF4), four vertices, glEnd.  Blending is neither
enabled nor disabled.
"""
import struct

from vid3d_fixture import Fixture, draw_case

NAMES = ('glDisable', 'glBegin', 'glColor4f', 'glVertex3f', 'glEnd', 'CheckResults3d')
CASE = draw_case(0x7BD5A0, 'CVidMode::RenderFlash3d', '?RenderFlash3d@CVidMode@@SAXIABVCRect@@@Z', names=NAMES)

SCREEN = (0, 0, 800, 600)
SETS = {
    'white': {'rgb': 0x00FFFFFF, 'r': SCREEN},
    'mixed': {'rgb': 0x0010807F, 'r': (3, 5, 641, 477)},
    'high_byte': {'rgb': 0xAB03C801, 'r': (-20, -7, 13, 9)},
    'large': {'rgb': 0, 'r': (33554433, -33554435, 2147483647, -2147483648)},
    'no_engine': {'rgb': 0x00204060, 'r': SCREEN, 'engine': False},
}


def build(side, inp, pe, addrs, ctx):
    return Fixture(side, pe, addrs, NAMES, 'cdecl',
                   args=[('rgbTint', struct.pack('<I', inp['rgb']), 'val'),
                         ('rClip', struct.pack('<4i', *inp['r']), 'ref')],
                   engine=inp.get('engine', True)).m
