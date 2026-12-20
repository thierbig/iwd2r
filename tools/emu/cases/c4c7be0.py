"""0x4C7BE0 CGameObject::AddToArea(CGameArea*, const CPoint&, LONG, BYTE),
emulated against our port of the same method (src/CGameObject.cpp
CGameObject::AddToArea, built ?AddToArea@CGameObject@@UAEXPAVCGameArea@@
ABVCPoint@@HE@Z 0x595700).

Shape (exe 0x4C7BE0..0x4C7C40, listing this case's recon): thiscall,
four stack args (area @esp+0xc, pt @esp+0x10 -- deref [pt]=x [pt+4]=y,
posZ @esp+0x14, listType @esp+0x18), `ret 0x10`.  area==NULL enters the
assert arm; otherwise the guards test m_posVertList [+0x16] then
m_pArea [+0x12] -- either nonzero skips the whole body (exe
0x4c7c04/0x4c7c0b, ours 0x59570d/0x595713, same order, same offsets).
Success path stores the member fields then thiscalls
CGameArea::AddObject(m_id, listType) with receiver=area: exe
`call 0x46a360` (0x4c7c39), ours `call ILT 0x40fbd2` -> 0x5277d0
(0x59573c).

Waivers, all listing-verified:
1.  write-ORDER swap in the success path: exe stores x [+6]
    (0x4c7c18) -> posZ [+0xe] (0x4c7c25) -> y [+0xa] (0x4c7c30) ->
    area [+0x12] (0x4c7c33) -> listType byte [+0x1a] (0x4c7c36);
    ours stores y (0x595721) -> posZ (0x595727) -> x (0x595731) ->
    area (0x595736) -> listType (0x595739) -- the CPoint copy lowers
    to opposite per-member orders (ours copies the CPoint temp in one
    pass, the exe interleaves).  Same five writes, same final state,
    different sequence -> the 'full' set carries the EQUAL(state)
    ceiling (c4c7f60 precedent).
2.  Assert arm NOT driven (area nonzero in every set): exe's release
    UtilAssert 0x780c00 (0x4c7bfc, args 0xaf/0x8ab240/0x8ab270/area)
    RETURNS and falls through to the guards at 0x4c7c04; ours'
    UTIL_ASSERT expands fatal (push 0x9c; call ILT 0x4069ec at
    0x595757, then int3 at 0x59575c -- never returns).  Established
    UTIL_ASSERT macro-parity divergence (ours keeps asserts fatal;
    never copy UB / keep the guard), so the NULL-area arm is left
    undriven on purpose.
3.  The CGameArea::AddObject seam is stubbed COMPARED (exe 0x46a360 /
    ours ?AddObject@CGameArea@@QAEXHE@Z 0x5277d0), receiver+2 args
    compared (area, m_id, listType) -- the same seam class case
    c4c7f60 stubbed for RemoveObject.
4.  ours-side offsets are read live from the build PDB via layout
    (CGameObject m_pArea / m_posVertList / m_listType / m_id / m_pos /
    m_posZ); the exe-side offsets are frozen listing literals
    (0x12 / 0x16 / 0x1A / 0x5C / 6 / 0xA / 0xE).
5.  Return width 'void': the source is void and neither body sets a
    return value (`ret 0x10` with no eax contract).  On the
    guard-skip exits the exe's eax holds the guard load (the 0x77
    prefill at [+0x16]/[+0x12]) while ours' eax holds its entry
    value -- comparing full EAX would compare dead registers, so the
    case declares 'void' (row 9 c4c7f60 precedent).

Undriven: the NULL-area assert arm only (waiver 2).  Driven in both
sides: the full success path (guards pass, five stores, AddObject
fires) and both guard-skip arms (m_pArea set / m_posVertList set).

Fixture: arg_blocks -- area / posZ / listType as 4-byte 'val' cells
(the dword in the cell is pushed by value), pt as an 8-byte 'ref'
cell (its address is pushed; the body derefs x at +0 and y at +4).
"""
import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CGameObject::AddToArea',
    'short': 'addarea: attach to an area via guards + CGameArea::AddObject',
    'exe': 0x4C7BE0,
    'ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@'
             'ABVCPoint@@HE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        'ao_orig': 0x46A360,
        'ao_ours': ('map', '?AddObject@CGameArea@@QAEXHE@Z'),
    },
}

W = {'has_area': False, 'has_vl': False, 'x': -2, 'y': -3, 'z': 5,
     'lt': 2, 'id': 0x1234}

SETS = {
    # guards pass: five stores + the AddObject seam (write-order swap
    # per waiver 1 -> EQUAL(state)).
    'full': dict(W),
    # m_pArea already set: whole body skipped, zero writes -> EQUAL.
    'hasarea': dict(W, has_area=True),
    # m_posVertList already set: whole body skipped, zero writes -> EQUAL.
    'hasvl': dict(W, has_vl=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    obj = blk_alloc(size)
    ab = blk_alloc(4)
    ptb = blk_alloc(8)
    zb = blk_alloc(4)
    lb = blk_alloc(4)
    area = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', obj, CASE['this_size'],
                [])
    m.arg_blocks = [('area', ab, 4, 'val'), ('pt', ptb, 8, 'ref'),
                    ('posZ', zb, 4, 'val'), ('lt', lb, 4, 'val')]

    if side == 'orig':
        go = {'m_pArea': 0x12, 'm_posVertList': 0x16, 'm_listType': 0x1A,
              'm_id': 0x5C, 'm_pos': 6, 'm_posZ': 0xE}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        eo = layout.our_offsets(pdb, 'CGameObject')
        go = {k: eo[k][0] for k in ('m_pArea', 'm_posVertList',
                                    'm_listType', 'm_id', 'm_pos', 'm_posZ')}

    # prefill the object, then plant exactly what the set asks for.
    m.uc.mem_write(obj, b'\x77' * size)
    m.uc.mem_write(obj + go['m_pArea'],
                   pack('<I', area if inp['has_area'] else 0))
    m.uc.mem_write(obj + go['m_posVertList'],
                   pack('<I', area if inp['has_vl'] else 0))
    m.uc.mem_write(obj + go['m_id'], pack('<I', inp['id']))
    m.uc.mem_write(ab, pack('<I', area))
    m.uc.mem_write(ptb, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(zb, pack('<i', inp['z']))
    m.uc.mem_write(lb, pack('<I', inp['lt']))

    # the AddObject seam (waiver 3).
    m.add_stub({'name': 'CGameArea::AddObject', 'kind': 'code',
                'addr': addrs['ao_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    return m
