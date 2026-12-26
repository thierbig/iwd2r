"""CVidBitmap::Render3d (exe 0x7C6B80) - thiscall(x, y, const CRect& rClip,
DWORD dwFlags, BOOLEAN bDemanded), ret 0x14, BOOL.

Draws a bitmap in 512x512 texture tiles, bottom row of the file first.

- 0x7C6B99 / 0x7C6BAA FALSE without a resource or with an empty clip rectangle.
- 0x7C6BB8 demands the bitmap unless the caller did; 8 and 24 bits only
  (0x7C6C13), anything else releases it again and returns FALSE.
- 0x7C6C07 the size comes from the resource, with m_bDoubleSize.
- 0x7C6C36 rows are padded to 4 bytes.
- 0x7C6C3E-0x7C6D3E texture 2 with nearest filtering; its number is remembered
  in cVideo.field_13E.
- per tile: 0x7C6D84 flag 1 clears the buffer first; the pitch is a full 512
  pixels when cVideo.field_13A is set (0x7C6E08), else the tile's width; the
  copy starts at the last row.
- 0x7C6E55 a 24-bit tile goes through the tinting copy (0x7CD870) when any of
  the flags 0xFFFF0000 is set, or when the brightness setting changes middle
  grey; otherwise through the plain one (0x7CD690).
- 0x7C6EFA a failed copy ends with FALSE, releasing what was demanded here
  (0x7C703A).
- 0x7C6F1B uploads the whole texture (field_13A) or the tile, then
  RenderTexture at (x + xOffset, y + height - tile height - yOffset).
- 0x7C7019 releases the bitmap, returns TRUE.

Stubbed and compared as calls: the resource's functions, the three copies,
FXClear, RenderTexture, OpenGL and the brightness function.
"""
import struct

import gl_model
import lib_model

CASE = {
    'name': 'CVidBitmap::Render3d', 'short': 'CVidBitmap::Render3d',
    'exe': 0x7C6B80, 'ours': ('map', '?Render3d@CVidBitmap@@QAEHHHABVCRect@@IE@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xBA, 'members': (),
    'field_mapped': False, 'returns': 'u32',
    'extra': {
        **gl_model.extra(), **lib_model.extra('mem_ours'),
        'empty_orig': 0x8474C0,
        'demand_orig': 0x77EC60, 'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'release_orig': 0x77F190, 'release_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
        'data_orig': 0x77ECF0, 'data_ours': ('map', '?GetImageData@CResBitmap@@QAEPAEH@Z'),
        'depth_orig': 0x77ECA0, 'depth_ours': ('map', '?GetBitDepth@CResBitmap@@QAEHXZ'),
        'dims_orig': 0x77EF70,
        'dims_ours': ('map', '?GetImageDimensions@CResBitmap@@QAEXAAVCSize@@H@Z'),
        'clear_orig': 0x79D030, 'clear_ours': ('map', '?FXClear@CVidInf@@SAXPAXH@Z'),
        'bright_orig': 0x795E00, 'bright_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'blt8_orig': 0x7CD5E0, 'blt8_ours': ('map', '?BltBmp8To32@CVidBitmap@@QAEHPAIHPAEABVCSize@@HI@Z'),
        'blt24_orig': 0x7CD690, 'blt24_ours': ('map', '?BltBmp24To32@CVidBitmap@@QAEHPAIHPAEABVCSize@@HI@Z'),
        'tint_orig': 0x7CD870, 'tint_ours': ('map', '?BltBmp24To32Tint@CVidBitmap@@QAEHPAIHPAEABVCSize@@HI@Z'),
        'texture_orig': 0x7C6800,
        'texture_ours': ('map', '?RenderTexture@CVidBitmap@@QAEXHHABVCSize@@ABVCRect@@I@Z'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    video = 0x924, 0x928
    if side == 'ours':
        import layout
        pdb = ctx['pdb']
        off = layout.our_offsets(pdb, 'CVidBitmap')
        assert [off[n][0] for n in ('pRes', 'm_nBitCount', 'm_bDoubleSize')] == [0xA4, 0xB0, 0xB6]
        video = tuple(layout.nested_offset(pdb, 'CChitin', ('cVideo', f))
                      for f in ('field_13A', 'field_13E'))
    this, vals, clip = blk_alloc(0xC0), blk_alloc(0x10), blk_alloc(16)
    res, chitin = blk_alloc(0x100), blk_alloc(0x940)
    data = 0x20000000                        # never read: the copies are stubs
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xBA,
                [('x', vals, 4, 'val'), ('y', vals + 4, 4, 'val'), ('clip', clip, 16, 'ref'),
                 ('flags', vals + 8, 4, 'val'), ('demanded', vals + 12, 4, 'val')])
    lib_model.Lib(m, side, addrs)
    m.uc.mem_write(vals, struct.pack('<iiII', 31, 47, inp.get('flags', 0), inp.get('demanded', 0)))
    rect = inp.get('clip', (0, 0, 800, 600))
    m.uc.mem_write(clip, struct.pack('<iiii', *rect))
    m.uc.mem_write(this + 0xA4, struct.pack('<I', 0 if inp.get('no_res') else res))
    m.uc.mem_write(this + 0xB6, struct.pack('<I', inp.get('double', 0)))
    mode = gl_model.plant(m, side, addrs, chitin)
    m.uc.mem_write(chitin + video[0], struct.pack('<I', inp.get('full', 1)))
    image = addrs['image_' + side]
    w, h = inp.get('size', (100, 60))
    fails = list(inp.get('blt', ()))

    def ints(a, n=4):
        return list(struct.unpack(f'<{n}i', m.uc.mem_read(a, 4 * n)))

    def stub(name, key, nargs, act, conv='thiscall', pop=None, kind='code'):
        m.add_stub({'name': name, 'kind': kind, 'addr': addrs[f'{key}_{side}'], 'conv': conv,
                    'nargs': nargs, 'pop': 4 * nargs if pop is None else pop, 'action': act})
    own = lambda a: 'bitmap' if a == res else hex(a)
    if side == 'orig':
        stub('IsRectEmpty', 'empty', 1, lambda _m, a: (
            int(ints(a[0])[0] >= ints(a[0])[2] or ints(a[0])[1] >= ints(a[0])[3]), None),
            'stdcall', kind='iat')
    stub('Demand', 'demand', 0, lambda _m, a: (1, [own(a[0])]))
    stub('Release', 'release', 0, lambda _m, a: (0, [own(a[0])]))
    stub('GetImageData', 'data', 1, lambda _m, a: (data, [own(a[0]), a[1]]))
    stub('GetBitDepth', 'depth', 0, lambda _m, a: (inp['bits'], [own(a[0])]))

    def dims(_m, a):
        m.uc.mem_write(a[1], struct.pack('<ii', w, h))
        return 0, [own(a[0]), a[2]]
    stub('GetImageDimensions', 'dims', 2, dims)
    stub('FXClear', 'clear', 2, lambda _m, a: (0, ['image' if a[0] == image else hex(a[0]), a[1]]),
         'stdcall', 8 if side == 'orig' else 0)
    stub('ApplyBrightnessContrast', 'bright', 1,
         lambda _m, a: (inp.get('grey', 0x808080), ['mode' if a[0] == mode else hex(a[0]), hex(a[1])]))

    def blt(_m, a):
        return (fails.pop(0) if fails else 1), [
            a[0] == this, a[1] - image, a[2], a[3] - data, ints(a[4], 2), a[5], hex(a[6])]
    for name, key in (('BltBmp8To32', 'blt8'), ('BltBmp24To32', 'blt24'),
                      ('BltBmp24To32Tint', 'tint')):
        stub(name, key, 6, blt)
    stub('RenderTexture', 'texture', 5, lambda _m, a: (
        0, [a[0] == this, a[1], a[2], ints(a[3], 2), ints(a[4]), hex(a[5])]))
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True, 'arg_masks': [0] * 4})
    m.at_end.append(lambda: ['members', [bytes(m.uc.mem_read(this + 0xB0, 2)).hex(),
                                         ints(chitin + video[1], 1)]])
    return m


SETS = {
    '8-bit': dict(bits=8), '24-bit': dict(bits=24), '24-bit-clear': dict(bits=24, flags=1),
    '24-bit-keyed-shadow': dict(bits=24, flags=5),
    # which copy: a tint flag or the brightness setting is enough
    'tint': dict(bits=24, flags=0x10000), 'tint-high': dict(bits=24, flags=0x80000000),
    'tint-low-flags': dict(bits=24, flags=0xFFFF),
    'bright': dict(bits=24, grey=0x909090), 'bright-tint': dict(bits=24, flags=0x20000, grey=1),
    'bright-8-bit': dict(bits=8, flags=0x20000, grey=1),
    # sizes: padding, tile edges, several tiles, both pitches
    'pad-1': dict(bits=24, size=(101, 3)), 'pad-2': dict(bits=24, size=(102, 3)),
    'pad-3': dict(bits=8, size=(103, 3)),
    'exact-tile': dict(bits=24, size=(512, 512)), 'one-more': dict(bits=24, size=(513, 513), flags=1),
    'screen': dict(bits=24, size=(800, 600)), 'wide-8-bit': dict(bits=8, size=(1027, 40)),
    'screen-part': dict(bits=24, size=(800, 600), full=0),
    'part': dict(bits=8, size=(101, 7), full=0),
    'no-width': dict(bits=24, size=(0, 9)), 'no-height': dict(bits=24, size=(9, 0)),
    # nothing to draw, and who releases
    'no-res': dict(bits=24, no_res=1), 'empty-clip': dict(bits=24, clip=(5, 5, 5, 9)),
    'demanded': dict(bits=24, demanded=1),
    'double-size': dict(bits=24, double=1), 'double-size-256': dict(bits=8, double=0x100),
    '16-bit': dict(bits=16), '16-bit-demanded': dict(bits=16, demanded=1),
    'copy-fails': dict(bits=24, blt=(0,)), 'copy-fails-demanded': dict(bits=24, blt=(0,), demanded=1),
    'second-copy-fails': dict(bits=8, size=(800, 60), blt=(1, 0)),
}
