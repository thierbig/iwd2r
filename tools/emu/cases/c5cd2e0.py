"""0x5CD2E0 CInfinity::CancelRequestRect(BYTE) -- differential emu case.

exe: thiscall, ret 4, one BYTE stack arg.  Listing /tmp/task113/5CD2E0.asm;
ours src/CInfinity.cpp `// 0x5CD2E0`.  Shape:

  gate:    [this+0x68] field_68 < 0 -> `xor eax/ret 4` 0x5cd2ee-0x5cd2f7
           (return FALSE, nothing else).  Set C.
  scroll:  [this+0x196] field_196 nonzero -> ScrollingCancelRequestRect(a1)
           0x5cd302-0x5cd309 (raw arg compare pins the a1 passthrough).
           Sets B/E.
  clamp:   the four request-rect fields (+0x68 minX, +0x6C minY, +0x70
           maxX, +0x74 maxY) clamped to [0, dim-1] against nTilesX
           [+0x38] / nTilesY [+0x3C] -- ours' eight ifs are the exe's
           same eight jge/jl pairs 0x5cd31c-0x5cd36c (sets D/E).
  loops:   y outer [minY..maxY], x inner [minX..maxX] -- the `jg` guards
           at 0x5cd36e (minY > maxY skips ALL calls, set G) and 0x5cd376
           (minX > maxX skips per row, set H) -- calling
           CancelRequestTile(x, y, a1) 0x5d07b0 with the a1 dword read
           straight off the caller's stack slot [esp+0x1c]=E+4
           (0x5cd378).  Stubbed thiscall nargs 3 pop 12 RAW compare:
           the (x, y, a1) call sequence IS the loop-order check.
  tail:    all four fields reset to -1 (0x5cd39d-0x5cd3a6, write lane),
           return 1.

Fixture: planted members + one value arg a1 (0..255; set I drives 200
to pin the unsigned-char passthrough).
"""

CASE = {
    'name': 'CInfinity::CancelRequestRect',
    'short': 'request-rect cancel: gate, scroll hook, clamps, tile loop',
    'exe': 0x5CD2E0,
    'ours': 'CInfinity::CancelRequestRect',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('field_68', 'field_6C', 'field_70', 'field_74',
                'field_196', 'nTilesX', 'nTilesY'),
    'field_mapped': True,
    'extra': {
        'crt_orig': 0x5CD3C0,
        'crt_ours': ('map', '?ScrollingCancelRequestRect@CInfinity@@QAEHE@Z'),
        'crtile_orig': 0x5D07B0,
        'crtile_ours': ('map', '?CancelRequestTile@CInfinity@@QAEXHHE@Z'),
    },
    'returns': 'u32',
}

TILES = (10, 8)   # nTilesX, nTilesY


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    a1cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('a1', a1cell, 4, 'val')])
    m.set_arg('a1', 0, p('<I', inp.get('a1', 0)))

    mn_x, mn_y, mx_x, mx_y = inp['rect']
    m.uc.mem_write(inf + off['field_68'], p('<i', mn_x))
    m.uc.mem_write(inf + off['field_6C'], p('<i', mn_y))
    m.uc.mem_write(inf + off['field_70'], p('<i', mx_x))
    m.uc.mem_write(inf + off['field_74'], p('<i', mx_y))
    m.uc.mem_write(inf + off['field_196'], p('<i', inp.get('scr', 0)))
    m.uc.mem_write(inf + off['nTilesX'], p('<i', TILES[0]))
    m.uc.mem_write(inf + off['nTilesY'], p('<i', TILES[1]))

    # ScrollingCancelRequestRect(BYTE): raw arg compare pins the a1
    # passthrough (both sides see the caller's stack dword).
    m.add_stub({'name': 'CInfinity::ScrollingCancelRequestRect',
                'kind': 'code', 'addr': addrs['crt_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    # CancelRequestTile(x, y, BYTE): the (x, y, a1) call sequence IS the
    # loop-order/clamp check -- raw compare, no masks.
    m.add_stub({'name': 'CInfinity::CancelRequestTile',
                'kind': 'code', 'addr': addrs['crtile_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'default': {'ret': 0}})
    return m


SETS = {
    # rect inside bounds: y 7..12, x 5..14 -> 60 calls (5,7)..(14,12)
    'A-plain': dict(rect=(5, 7, 14, 12)),
    # field_196=1 -> ScrollingCancelRequestRect(0) first, then A's loop
    'B-scrolling': dict(rect=(5, 7, 14, 12), scr=1),
    # field_68 = -1 -> gate at 0x5cd2ee: ret 0, no calls, no writes
    'C-gate-neg': dict(rect=(-1, -1, -1, -1)),
    # everything clamps: (-5,-7,30,40) -> (0,0,9,7) -> 80 calls
    'D-clamp-all': dict(rect=(-5, -7, 30, 40)),
    # mixed clamp (only maxX) + scroll hook + nonzero a1 passthrough:
    # (3,2,25,5) -> (3,2,9,5), Scrolling(3), 28 calls with a1=3
    'E-clamp-mix': dict(rect=(3, 2, 25, 5), scr=1, a1=3),
    # 1x1 rect -> exactly one call (2, 3, a1)
    'F-single': dict(rect=(2, 3, 2, 3)),
    # minY > maxY -> outer guard 0x5cd36e skips every call; fields
    # still reset, ret 1
    'G-y-inverted': dict(rect=(2, 5, 6, 3)),
    # minX > maxX -> inner guard 0x5cd376 skips per row; y loop runs,
    # no calls
    'H-x-inverted': dict(rect=(5, 2, 3, 4)),
    # a1 = 200 pins the unsigned-char passthrough (no sign-extension
    # difference between the sides)
    'I-byte-high': dict(rect=(2, 3, 2, 3), a1=200),
}
