"""CVidBitmap::RenderTexture (exe 0x7C6800) - thiscall(x, y, const CSize&,
const CRect& rClip, DWORD dwFlags), ret 0x14, void.

Draws the uploaded texture tile as one quad, clipped to rClip.

- 0x7C68AD-0x7C68EC nothing when the tile lies wholly outside (strict tests, a
  tile that only touches an edge is still drawn).
- 0x7C68F2-0x7C6988 each side that sticks out is moved to the clip edge and its
  texture coordinate with it; coordinates are size / 512 (0x85DE54, 0x85DE50).
- 0x7C698C glTexEnvf(TEXTURE_ENV, MODE, MODULATE), 0x7C69BF white,
  0x7C6A05 flag 1 turns alpha blending on, and off again at the end.
- 0x7C6A60 a triangle strip: (x1,y1) (x1,y2) (x2,y1) (x2,y2), each + the
  sub-pixel shift 0x848398.
- a CheckResults3d after every call.

Every OpenGL call is compared with the bits of its floats.
"""
import struct

import gl_model

CASE = {
    'name': 'CVidBitmap::RenderTexture', 'short': 'CVidBitmap::RenderTexture',
    'exe': 0x7C6800, 'ours': ('map', '?RenderTexture@CVidBitmap@@QAEXHHABVCSize@@ABVCRect@@I@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xBA, 'members': (),
    'field_mapped': False, 'returns': 'void', 'extra': gl_model.extra(),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, vals, size, clip = blk_alloc(0xC0), blk_alloc(0x10), blk_alloc(8), blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xBA,
                [('x', vals, 4, 'val'), ('y', vals + 4, 4, 'val'), ('size', size, 8, 'ref'),
                 ('clip', clip, 16, 'ref'), ('flags', vals + 8, 4, 'val')])
    m.uc.mem_write(vals, struct.pack('<iiI', *inp['at'], inp.get('flags', 0)))
    m.uc.mem_write(size, struct.pack('<ii', *inp.get('size', (100, 60))))
    m.uc.mem_write(clip, struct.pack('<iiii', *inp.get('clip', (10, 20, 300, 200))))
    gl_model.plant(m, side, addrs, blk_alloc(0x940))
    return m


SETS = {
    'inside': dict(at=(50, 40)), 'blend': dict(at=(50, 40), flags=1),
    'other-flags': dict(at=(50, 40), flags=0xFFFFFFFE),
    'cut-left': dict(at=(-20, 40)), 'cut-top': dict(at=(50, -5)),
    'cut-right': dict(at=(250, 40)), 'cut-bottom': dict(at=(50, 170)),
    'cut-all': dict(at=(-7, -9), size=(512, 512), flags=1),
    'cut-corner': dict(at=(290, 190)),
    'small-tile': dict(at=(50, 40), size=(1, 1)), 'no-size': dict(at=(50, 40), size=(0, 0)),
    'far': dict(at=(1500, 1100), size=(333, 77), clip=(1501, 1101, 1700, 1150)),
    # touching an edge still draws, one pixel further does not
    'touch-left': dict(at=(-90, 40)), 'off-left': dict(at=(-91, 40)),
    'touch-right': dict(at=(300, 40)), 'off-right': dict(at=(301, 40)),
    'touch-top': dict(at=(50, -40)), 'off-top': dict(at=(50, -41)),
    'touch-bottom': dict(at=(50, 200)), 'off-bottom': dict(at=(50, 201)),
}
