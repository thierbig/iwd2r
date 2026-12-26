"""0x7C56C0 CVidMosaic::RenderTexture(x, y, blitSize, rClip, dwFlags)

Draws one mosaic tile as a triangle strip.  Every GL call is recorded with its
raw arguments: the environment (modulate), colour, blend function, then four
corners.  A corner the clip cuts moves to the clip edge and its texture
coordinate by the same pixels over 512 (0x7c5772, 0x7c57a5, 0x7c57d2,
0x7c5803); every corner gets SUB_PIXEL_SHIFT (0x7c5906).  dwFlags is not read.
"""

import struct

from vid_small import gl_extra, gl_stubs, object_case, p32, plant_mode, small

NAMES = ('glTexEnvf', 'glColor4f', 'glEnable', 'glBlendFunc', 'glBegin', 'glTexCoord2f',
         'glVertex3f', 'glEnd', 'glDisable')

CASE = small('CVidMosaic::RenderTexture', 0x7C56C0,
             '?RenderTexture@CVidMosaic@@QAEXHHABVCSize@@ABVCRect@@I@Z',
             'CVidMosaic', 0xB4, 'void', extra=gl_extra(NAMES))


def fixture(m, side, inp, addrs, this, alloc):
    plant_mode(m, side, addrs, alloc)
    gl_stubs(m, side, addrs, NAMES)
    size, clip = alloc(8), alloc(16)
    m.uc.mem_write(size, struct.pack('<2i', *inp['size']))
    m.uc.mem_write(clip, struct.pack('<4i', *inp['clip']))
    m.set_arg('size', 0, p32(size))
    m.set_arg('clip', 0, p32(clip))


build = object_case(0xB4, args=('x', 'y', 'size', 'clip', 'flags'), fixture=fixture)

SCREEN = (0, 0, 800, 600)


def tile(x, y, size=(64, 64), clip=SCREEN, flags=0):
    return dict(x=x, y=y, size=size, clip=clip, flags=flags)


SETS = {
    'inside': tile(100, 200),
    'odd-size': tile(3, 7, (37, 11), flags=0x20),
    'left': tile(-13, 50),
    'top': tile(50, -21),
    'right': tile(770, 50),
    'bottom': tile(50, 563),
    'all-sides': tile(90, 80, clip=(100, 101, 139, 133)),
    'edges-exact': tile(100, 100, clip=(100, 100, 164, 164)),
    'past-the-clip': tile(10, 10, (20, 20), clip=(40, 0, 800, 600)),
}
