"""0x7C5A00 CVidMosaic::Render3d(x, y, rMosaic, rClip, dwFlags, bDemanded)

Draws the tiles of a mosaic rectangle through one scratch texture.  The tile
decoder (0x7CC9D0, its own case) is stubbed and records its tile number, pitch
and rectangle by content; RenderTexture (0x7C56C0) runs for real, so the GL
calls show where every tile lands.

Read from the exe:
  0x7c5a11  no resource: FALSE, nothing done
  0x7c5a5a  first tile from GetTileNumber, columns from ceil(width / tile)
  0x7c5c49  rows end at the first one at or below the clip bottom
  0x7c5c98  the pointer (vtable +0xFC) once per tile, before the size and clip
  0x7c5cb5  the last column and row are cut to the mosaic; no pixels left ends
            the row
  0x7c5d8a  clip test on whole tiles: < left, >= right, < top
  0x7c5dc9  pitch 512 texels when the driver needs whole textures (+0x924),
            else the tile width; then glTexImage2D or glTexSubImage2D
  0x7c5df7  a failed decode releases the resource and returns FALSE

The tile range stays inside the mosaic in every set: the exe has no bounds
there and ours keeps its own.
"""

import struct

from vid_small import (GL, gl_extra, gl_stubs, object_case, p32, plant_mode, side_addr,
                       small)

NAMES = tuple(GL)

CASE = small('CVidMosaic::Render3d', 0x7C5A00,
             '?Render3d@CVidMosaic@@QAEHHHABVCRect@@0IH@Z', 'CVidMosaic', 0xB4, 'u32',
             extra={
                 **gl_extra(NAMES),
                 'demand': 0x780560, 'demand_ours': ('map', '?Demand@CResMosaic@@QAEPAXXZ'),
                 'release': 0x7805A0, 'release_ours': ('map', '?Release@CResMosaic@@QAEHXZ'),
                 'blt': 0x7CC9D0,
                 'blt_ours': ('map', '?BltMos8To32@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
                 'texels': 0x907B20,
                 'texels_ours': ('map', '?texImageData@CVideo3d@@2PAIA'),
                 'setrect': 0x8474CC,
             })


def fixture(m, side, inp, addrs, this, alloc):
    chitin, mode, off = plant_mode(m, side, addrs, alloc)
    gl_stubs(m, side, addrs, NAMES)
    m.sents['texImageData'] = side_addr(addrs, side, 'texels')
    m.uc.mem_write(chitin + off['3d'], p32(1))
    m.uc.mem_write(chitin + off['whole'], p32(inp.get('whole', 0)))
    # the mode's vtable, one slot: RenderPointer()
    vtable = alloc(0x120)
    m.uc.mem_write(mode, p32(vtable))
    m.uc.mem_write(vtable + 0xFC, p32(vtable))
    m.add_stub({'name': 'CVidMode::RenderPointer', 'kind': 'code', 'addr': vtable,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [None], 'ret': 1})
    res, header = alloc(0x60), alloc(0x20)
    m.uc.mem_write(res + 0x50, p32(header))
    w, h, ts = inp['mosaic']
    m.uc.mem_write(header + 8, struct.pack('<5H', w, h, -(-w // ts), -(-h // ts), ts))
    m.set_this(0xA4, p32(res if inp.get('res', 1) else 0))
    m.set_this(0xB0, p32(inp.get('double', 0)))
    for key in ('range', 'clip'):
        rect = alloc(16)
        m.uc.mem_write(rect, struct.pack('<4i', *inp[key]))
        m.set_arg(key, 0, p32(rect))
    for key, name in (('demand', 'CResMosaic::Demand'), ('release', 'CResMosaic::Release')):
        m.add_stub({'name': name, 'kind': 'code', 'addr': side_addr(addrs, side, key),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    results = list(inp.get('decode', ()))

    def decode(mach, a):
        rect = struct.unpack('<4i', mach.uc.mem_read(a[4], 16))
        assert a[0] == this and a[1] == side_addr(addrs, side, 'texels')
        return (results.pop(0) if results else 1), [struct.unpack('<i', p32(a[2]))[0], a[3],
                                                    rect, a[5]]

    m.add_stub({'name': 'CVidMosaic::BltMos8To32', 'kind': 'code',
                'addr': side_addr(addrs, side, 'blt'), 'conv': 'thiscall', 'nargs': 5,
                'pop': 20, 'action': decode})
    if side == 'orig':
        def setrect(mach, a):
            mach.uc.mem_write(a[0], struct.pack('<4I', *a[1:5]))
            return 1, None
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': addrs['setrect'],
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20, 'action': setrect})


build = object_case(0xB4, args=('x', 'y', 'range', 'clip', 'flags', 'demanded'),
                    fixture=fixture)

SCREEN = (0, 0, 800, 600)


def draw(x=0, y=0, mosaic=(200, 150, 64), area=None, clip=SCREEN, demanded=0, **more):
    return dict(x=x, y=y, mosaic=mosaic, range=area or (0, 0) + mosaic[:2], clip=clip,
                flags=0x20, demanded=demanded, **more)


SETS = {
    'no-resource': draw(res=0),
    'whole-mosaic': draw(10, 20),
    'demanded': draw(10, 20, demanded=1),
    'whole-textures': draw(10, 20, whole=1),
    'exact-tiles': draw(mosaic=(128, 64, 64)),
    'inner-area': draw(5, 5, area=(70, 65, 130, 100)),
    'area-past-end': draw(5, 5, area=(0, 0, 256, 192)),
    'double-size': draw(3, 4, mosaic=(100, 40, 32), area=(0, 0, 200, 80), double=1),
    'clip-inner': draw(0, 0, clip=(70, 70, 120, 120)),
    # a tile whose far edge touches the clip is drawn, one that starts on the
    # right or bottom edge is not
    'clip-on-edges': draw(0, 0, mosaic=(256, 256, 64), clip=(64, 64, 128, 128)),
    # the cut last column ends left of the clip, its whole tile does not
    'cut-column-left': draw(0, 0, mosaic=(80, 40, 64), clip=(90, 0, 200, 100)),
    'cut-row-above': draw(0, 0, mosaic=(80, 70, 64), clip=(0, 80, 200, 100)),
    'below-clip': draw(0, 700),
    'left-of-screen': draw(-100, -70),
    'decode-fails': draw(decode=[1, 0]),
    'decode-fails-demanded': draw(decode=[0], demanded=1),
}
