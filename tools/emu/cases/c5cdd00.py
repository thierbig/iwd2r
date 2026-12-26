"""0x5CDD00 CInfinity::DarkenRect(const CRect& rSquare) (evidence
docs/evidence/5CDD00.md).

thiscall, ret 4; the sibling of DrawHighlightRect 0x5CDDC0 (c5cddc0),
without its minimum size of one and without a colour.  The square is
normalized in a local (0x802641, real code on both sides), moved to the
screen (viewport corner less nCurrentX/Y), and handed to the video mode's
vtable slot 0xAC with the viewport less one pixel at the right and bottom.
The virtual is a compared stub that reads both rects.
"""

import struct

CASE = {
    'name': 'CInfinity::DarkenRect',
    'short': 'CInfinity::DarkenRect',
    'exe': 0x5CDD00,
    'ours': ('map', '?DarkenRect@CInfinity@@QAEXABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': ('rViewPort', 'nCurrentX', 'nCurrentY', 'pVidMode'),
    'field_mapped': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    vm = blk_alloc(0x10)
    vt = blk_alloc(0x140)
    rblk = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('rsquare', rblk, 0x10, 'ref')])
    m.uc.mem_write(rblk, p('<4i', *inp['square']))
    m.set_this(off['rViewPort'], p('<4i', *inp['view']))
    m.set_this(off['nCurrentX'], p('<2i', *inp['curr']))
    m.set_this(off['pVidMode'], p('<I', vm))
    m.uc.mem_write(vm, p('<I', vt))

    m.add_stub({'name': 'CVidMode::DarkenRect', 'kind': 'iat',
                'addr': vt + 0xAC, 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_cstr': [None, True, None, True],
                'default': {'ret': 1}})
    return m


def _s(square, view=(0x01010101, 0x01010101, 0x02020202, 0x00020202),  # lint: ok rect values, not addresses
       curr=(0x00110203, 0x16010101)):  # lint: ok scroll values, not addresses
    return dict(square=square, view=view, curr=curr)


# arg_cstr reads a rect up to its first zero byte, so the only zero byte of
# each compared rect is the last one of its bottom edge: all four edges
# count and the read stops inside the rect.
SETS = {
    'inside': _s((0x01020304, 0x05060708, 0x11121314, 0x15161718)),
    'unnormalized': _s((0x11121314, 0x15161718, 0x01020304, 0x05060708)),
    'scrolled': _s((0x01020304, 0x05060708, 0x11121314, 0x15161718),
                   curr=(0x02110203, 0x16021314)),
    'no-width': _s((0x01020304, 0x05060708, 0x01020304, 0x15161718)),
}
