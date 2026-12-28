"""0x4C7F60 CGameObject::RemoveFromArea(void), emulated against our port
of the same method (src/CGameObject.cpp CGameObject::RemoveFromArea).

Shape (exe 0x4C7F60..0x4C7FA3, listing this case's recon; ours
?RemoveFromArea@CGameObject@@UAEXXZ 0x596050): detach the object from
its area.  m_pArea NULL (exe 0x4C7F63 test / je 0x4C7FA2) returns with
NO writes on both sides.  Otherwise CGameArea::RemoveObject is called
with (m_posVertList, listType, m_id) -- exe push order 0x4C7F74 (id)
/ 0x4C7F7A (listType, zero-extended byte) / 0x4C7F7B (vertList) into
0x477550; ours 0x596061 / 0x596068 (movzx byte) / 0x596069 into ILT
0x41564A -> 0x5323C0 -- then the object fields are cleared.

Waivers, all listing-verified:
1.  Write ORDER differs by one swap: the exe clears m_posVertList
    (0x4C7F81), then m_pos.x (0x4C7F8E), m_pArea (0x4C7F91), m_pos.y
    (0x4C7F98), m_posZ (0x4C7F9B); ours clears m_posVertList
    (0x59606F), m_pArea (0x596076), m_pos.x (0x59607D), m_pos.y
    (0x596084), m_posZ (0x59608B).  Same final state on both sides
    (x=y=-1, z=0, m_pArea=0, m_posVertList=0), so the call-path sets
    land EQUAL(state) -- the documented ceiling for a reordered write
    sequence; the no-area set has zero writes and lands strict EQUAL.
2.  The exe's x/y clears are `or eax/ecx, 0xffffffff` (0x4C7F88/
    0x4C7F8B) where eax holds the vertList-or-stub-return register and
    ecx the area pointer -- the OR makes both unconditionally -1, so
    the stub return value cannot leak into the state; ours stores the
    immediates 0xFFFFFFFF (0x59607D / 0x596084).  Same final values.
3.  ours reaches RemoveObject through the ILT thunk 0x41564A (real
    body 0x5323C0); the exe calls 0x477550 directly.  The stubs are
    name-matched at each side's real address so the call compares
    ((vertList, listType, id) all identical: same deterministic block
    addresses, both sides zero-extend the listType byte).
4.  ours-side offsets are read live from the build PDB via layout
    (CGameObject m_pArea / m_posVertList / m_listType / m_id / m_pos /
    m_posZ); the exe-side offsets are frozen listing literals (0x12 /
    0x16 / 0x1A / 0x5C / 6 / 0xA / 0xE).  Each side plants only its
    own offsets; the body reads and the cleared values are compared.

5.  DEVIATION: with an area but no m_posVertList ours takes the object out
    of the area's add queues (CGameArea::WithdrawObject, not in the exe).
    Stubbed on our side and left out of the compared calls (inline_ok);
    the fields end the same.

Undriven: nothing reachable is left out -- the NULL-area early return,
the NULL-vertList skip (skips the RemoveObject call AND the
m_posVertList store on both sides, exe je 0x4C7F88 / ours je
0x596076) and the full detach path are driven.  Neither side faults on
any input here.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObject::RemoveFromArea',
    'short': 'detach from the area: RemoveObject(vertList, listType, '
             'id) then clear vertList/pos/area',
    'exe': 0x4C7F60,
    'ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        'ro_orig': 0x477550,
        'ro_ours': ('map', '?RemoveObject@CGameArea@@QAEXPAU__POSITION@@EH@Z'),
        'wo_ours': ('map', '?WithdrawObject@CGameArea@@QAEXJ@Z'),
    },
}

# exe-side seams, frozen listing literals
EXE_AREA = 0x12       # CGameObject m_pArea
EXE_VLIST = 0x16      # CGameObject m_posVertList (POSITION*)
EXE_LISTTYPE = 0x1A   # CGameObject m_listType (BYTE)
EXE_ID = 0x5C         # CGameObject m_id
EXE_POS = 0x6         # CGameObject m_pos (CPoint: x +0, y +4)
EXE_POSZ = 0xE        # CGameObject m_posZ


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x100)   # receiver of the RemoveObject call
    vlist = blk_alloc(0x100)  # m_posVertList (never dereferenced here)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        area_rel = go['m_pArea'][0]
        vlist_rel = go['m_posVertList'][0]
        lt_rel = go['m_listType'][0]
        id_rel = go['m_id'][0]
        pos_rel = go['m_pos'][0]
        z_rel = go['m_posZ'][0]
    else:
        area_rel, vlist_rel = EXE_AREA, EXE_VLIST
        lt_rel, id_rel = EXE_LISTTYPE, EXE_ID
        pos_rel, z_rel = EXE_POS, EXE_POSZ

    area_ptr = area if inp['has_area'] else 0
    vlist_ptr = vlist if inp['has_vl'] else 0
    m.uc.mem_write(this + area_rel, pack('<I', area_ptr))
    m.uc.mem_write(this + vlist_rel, pack('<I', vlist_ptr))
    m.uc.mem_write(this + lt_rel, bytes([inp['lt']]))
    m.uc.mem_write(this + id_rel, pack('<I', inp['id']))
    m.uc.mem_write(this + pos_rel, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(this + z_rel, pack('<i', inp['z']))

    m.add_stub({'name': 'CGameArea::RemoveObject', 'kind': 'code',
                'addr': addrs['ro_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                # vertList (same blk address), listType (zero-extended
                # byte both sides), id -- all compare for real
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CGameArea::WithdrawObject', 'kind': 'code',
                    'addr': addrs['wo_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})

    return m


W = {'has_area': True, 'has_vl': True, 'lt': 2, 'id': 0x1234,
     'x': -2, 'y': -3, 'z': 5}

SETS = {
    # m_pArea NULL: both sides return with ZERO writes (strict EQUAL)
    'noarea': dict(W, has_area=False),
    # m_posVertList NULL: RemoveObject skipped AND the vertList
    # store skipped on both sides; remaining clears reordered
    # (waiver 1) -> EQUAL(state)
    'areanovl': dict(W, has_vl=False),
    # full detach: RemoveObject compares, clears reordered
    # (waiver 1) -> EQUAL(state)
    'full': dict(W),
}
