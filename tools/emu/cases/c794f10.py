"""0x794F10 EnumDisplayModesCallback(lpDDSD, lpContext)

Notes the colour depths of the modes of the game's own size and the highest
refresh rate up to CVideo::FPS of each.  Exe: width [+0xC] and height [+8]
against SCREENWIDTH and SCREENHEIGHT (0x794f29, 0x794f3d), depth [+0x54]
0x10/0x18/0x20, flags at +4/+5/+6, rates at +0x108/+0x10C/+0x110 by unsigned
compares (0x794f63, 0x794f6b).  Always returns 1 (DDENUMRET_OK).
"""

import struct

CASE = {
    'name': 'EnumDisplayModesCallback',
    'short': 'EnumDisplayModesCallback',
    'exe': 0x794F10,
    'ours': ('map', '?EnumDisplayModesCallback@@YGHPAUDDSURFACEDESC@@PAX@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'w': 0x8BA31C, 'w_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'h': 0x8BA31E, 'h_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
        'fps': 0x8BA318, 'fps_ours': ('map', '?FPS@CVideo@@2IA'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this, desc, video = blk_alloc(4), blk_alloc(0x6C), blk_alloc(0x168)
    m = Machine(side, pe, addrs[side], 'stdcall', this, 4,
                [('lpDDSD', desc, 0x6C, 'ref'), ('lpContext', video, 0x168, 'ref')])
    m.uc.mem_write(a('w'), struct.pack('<H', 1024))
    m.uc.mem_write(a('h'), struct.pack('<H', 768))
    m.uc.mem_write(a('fps'), struct.pack('<I', inp.get('fps', 75)))
    w, h = inp.get('size', (1024, 768))
    m.set_arg('lpDDSD', 8, struct.pack('<2I', h, w))
    m.set_arg('lpDDSD', 0x18, struct.pack('<I', inp['rate']))
    m.set_arg('lpDDSD', 0x54, struct.pack('<I', inp['bpp']))
    m.set_arg('lpContext', 0x108, struct.pack('<3I', *inp.get('old', (0, 0, 0))))
    return m


SETS = {
    **{f'{bpp}-bpp': dict(bpp=bpp, rate=60) for bpp in (8, 16, 24, 32)},
    **{f'{bpp}-lower-rate': dict(bpp=bpp, rate=60, old=(70, 70, 70)) for bpp in (16, 24, 32)},
    **{f'{bpp}-at-the-limit': dict(bpp=bpp, rate=75, old=(70, 70, 70)) for bpp in (16, 24, 32)},
    **{f'{bpp}-over-the-limit': dict(bpp=bpp, rate=76) for bpp in (16, 24, 32)},
    'unsigned-rate': dict(bpp=32, rate=0x80000000),
    'other-width': dict(bpp=32, rate=60, size=(800, 768)),
    'other-height': dict(bpp=32, rate=60, size=(1024, 600)),
    'swapped': dict(bpp=32, rate=60, size=(768, 1024)),
}
