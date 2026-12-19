"""Emulation case for exe CGameArea::AddObject 0x46A360.

Files an object id onto one of the three vert-sort add lists.  Listing
(tmp/t122/46A360.txt):

- `mov eax,[esp+8]; and eax,0xff` 0x46a360/0x46a364 reads listType
  (byte-masked), then a 3-way switch: `sub eax,0; je 0x46a3b6`
  0x46a36c (listType 0), `dec eax; je 0x46a3a3` 0x46a36f (1),
  `dec eax; je 0x46a390` 0x46a372 (2).
- listType 0 -> receiver `add ecx,0x9e6` 0x46a3bb (m_lVertSortAdd),
  listType 1 -> `add ecx,0xa02` 0x46a3a8 (m_lVertSortBackAdd),
  listType 2 -> `add ecx,0xa1e` 0x46a395 (m_lVertSortFlightAdd);
  each arm pushes the id ([esp+4], 0x46a3ba/0x46a3a7/0x46a394) and
  tail-calls CPtrList::AddTail 0x7FBE4E (0x46a3c1/0x46a3ae/0x46a39b),
  `ret 8`.
- default: pushes line 0x166, the file string 0x8a817c and "FALSE"
  0x8a636c and calls CUtil::UtilAssert 0x780C00 at 0x46a385, then
  `add esp,0x10; ret 8` 0x46a38a/0x46a38d.  UtilAssert never returns
  (0x780C00 tail-calls FUN_007e9bb9 = __exit(3), see case 0x46A2E0),
  so that fallthrough is unreachable dead code -- see Undriven below.

Conventions:
1.  Lists: exe literals 0x9E6 / 0xA02 / 0xA1E; ours' live PDB offsets
    asserted equal (CGameArea m_lVertSortAdd, m_lVertSortBackAdd,
    m_lVertSortFlightAdd -- src/CGameArea.h 09E6/0A02/0A1E; the
    CTypedPtrList wrapper is layout-neutral over the CPtrList base).
2.  AddTail seam: stubbed code-patched at each side's own address
    (exe 0x7FBE4E, ours' map ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z)
    with receiver and id compared unmasked -- the compared receiver
    pins the per-listType list choice, the compared arg pins that the
    raw id is handed through (int* disguised, src/CGameArea.cpp:206).
    Node allocation/linkage lives inside the seam on both sides.
3.  listType byte-mask: the exe masks the pushed dword to a byte
    (0x46a364) before switching; listType 0x102 must land on the
    flight list.  ours' signature takes BYTE, so a full-dword switch
    would diverge to the assert -- this set pins the ABI.

Undriven: the default arm fires UtilAssert, which terminates the
process on both sides (exe __exit(3) via FUN_007e9bb9; ours'
__declspec(noreturn) abort, src/CUtil.h:12), so no EQUAL kept-write
trace exists for it.  The UtilAssert seam is still stubbed at each
side's own address (exe 0x780C00, ours' map ?UtilAssert@CUtil@@SAXHPBD00@Z)
so a stray entry stays legible; ours' build emits no fallthrough, so a
fired assert would fault (as in case 0x46A2E0).  Not a divergence; no fix.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/46A360.txt)
EXE_VERT_ADD = 0x9E6     # m_lVertSortAdd
EXE_VERT_BACK = 0xA02    # m_lVertSortBackAdd
EXE_VERT_FLIGHT = 0xA1E  # m_lVertSortFlightAdd

CASE = {
    'name': 'CGameArea::AddObject',
    'short': 'AddObject files an id onto a vert-sort add list',
    'exe': 0x46A360,
    'ours': 'CGameArea::AddObject',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    b1 = blk_alloc(4)           # id (val)
    b2 = blk_alloc(4)           # listType (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id', b1, 4, 'val'), ('listType', b2, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameArea')
        va = oo['m_lVertSortAdd'][0]
        vb = oo['m_lVertSortBackAdd'][0]
        vf = oo['m_lVertSortFlightAdd'][0]
        assert (va, vb, vf) == (EXE_VERT_ADD, EXE_VERT_BACK, EXE_VERT_FLIGHT), \
            (va, vb, vf)
    # (exe side uses the frozen literals directly; lists untouched in
    # memory -- AddTail is stubbed, the compared receiver is the pin.)

    m.uc.mem_write(b1, pack('<I', inp['id'] & 0xFFFFFFFF))
    m.uc.mem_write(b2, pack('<I', inp['listType'] & 0xFFFFFFFF))

    # nargs counts PUSHED slots for thiscall (machine reads ecx + nargs
    # slots): 1 here.  Declaring 2 would over-capture the slot above the
    # pushed id and leak the frame shapes (exe frameless vs ours' push
    # ebp prologue, 0x5277c0) into the call record.
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    return m


W = dict(id=0, listType=0)

SETS = {
    # listType 0 -> m_lVertSortAdd
    'front': dict(W, id=0x1234),
    # listType 1 -> m_lVertSortBackAdd
    'back': dict(W, id=0x2222, listType=1),
    # listType 2 -> m_lVertSortFlightAdd
    'flight': dict(W, id=0x3333, listType=2),
    # id 0 is a legal payload (no deref on this path)
    'front-zero-id': dict(W, id=0),
    # byte mask: 0x102 must land on the flight list, not the assert
    'byte-mask': dict(W, id=0x4444, listType=0x102),
}
