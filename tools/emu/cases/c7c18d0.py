"""0x7C18D0 CVidPoly::SetPoly(CVIDPOLY_VERTEX* pVertices, WORD nVertices).

Two stores, no calls (vanilla: movsx edx,WORD [esp+0x8] -- the count is
SIGN-extended into m_nVertices at +8, then m_pVertices at +4 = param_1;
ours src/CVidPoly.cpp:637 the static_cast<SHORT> fix, stores in source
order +4 then +8).  CVidPoly has no vtable and sizeof 0x18 both sides, so
offsets stay literal.  The set table is built around the extension edge:
counts under 0x8000 agree under both extensions, 0x8000..0xFFFF land
negative through movsx.

Returns 'void' -- EAX is not part of the contract.
"""

CASE = {
    'name': 'CVidPoly::SetPoly',
    'short': 'VidPoly::SetPoly',
    'exe': 0x7C18D0,
    # the CVIDPOLY_VERTEX overload -- the WORD* sibling (0x7C18B0,
    # ?SetPoly@CVidPoly@@QAEXPAGG@Z) zero-extends and is a different row
    'ours': ('map', '?SetPoly@CVidPoly@@QAEXPAUCVIDPOLY_VERTEX@@G@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import struct
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    verts = blk_alloc(inp['nVerts'] * 8)          # CVIDPOLY_VERTEX = 2 dwords
    pcount = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pVertices', verts, inp['nVerts'] * 8, 'ref'),
                 ('nVertices', pcount, 4, 'val')])
    m.set_arg('nVertices', 0, struct.pack('<I', inp['nVertices']))
    return m


SETS = {
    # empty polygon
    'set1-zero': dict(nVertices=0, nVerts=1),
    # one vertex
    'set2-one': dict(nVertices=1, nVerts=4),
    # just under the extension boundary: 0x7FFF both extensions agree
    'set3-boundary': dict(nVertices=0x7FFF, nVerts=1),
    # 0x8000: movsx -> -32768, zero-extend would give 32768
    'set4-sign-edge': dict(nVertices=0x8000, nVerts=1),
    # 0xFFFF: movsx -> -1
    'set5-all-ones': dict(nVertices=0xFFFF, nVerts=1),
}
