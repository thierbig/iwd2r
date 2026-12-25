"""CVidBitmap::RenderDirect3d (exe 0x7C7070) - thiscall(x, y, const CRect&, DWORD,
BOOLEAN), ret 0x14, BOOL.

Hands its five arguments on to Render3d (0x7C6B80, stubbed) in the same order
and returns its result.
"""
import struct

CASE = {
    'name': 'CVidBitmap::RenderDirect3d', 'short': 'CVidBitmap::RenderDirect3d',
    'exe': 0x7C7070, 'ours': ('map', '?RenderDirect3d@CVidBitmap@@QAEHHHABVCRect@@IE@Z'),
    'convention': 'thiscall', 'this_class': None, 'this_size': 0xBA, 'members': (),
    'field_mapped': False, 'returns': 'u32',
    'extra': {'draw_orig': 0x7C6B80,
              'draw_ours': ('map', '?Render3d@CVidBitmap@@QAEHHHABVCRect@@IE@Z')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, vals, clip = blk_alloc(0xC0), blk_alloc(0x10), blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xBA,
                [('x', vals, 4, 'val'), ('y', vals + 4, 4, 'val'), ('clip', clip, 16, 'ref'),
                 ('flags', vals + 8, 4, 'val'), ('demanded', vals + 12, 4, 'val')])
    m.uc.mem_write(vals, struct.pack('<iiII', 31, -47, 0x20005, inp['demanded']))
    m.add_stub({'name': 'Render3d', 'kind': 'code', 'addr': addrs['draw_' + side],
                'conv': 'thiscall', 'nargs': 5, 'pop': 20, 'ret': inp['ret'],
                'arg_masks': [None, None, None, None, None, 0xFF]})
    return m


SETS = {'true': dict(ret=1, demanded=0), 'false': dict(ret=0, demanded=0),
        'demanded': dict(ret=1, demanded=1)}
