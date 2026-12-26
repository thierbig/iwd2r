"""Emulation case for exe CGameArea::ClearInput 0x46FE30.

Resets pick state and cancels the group move.  Listing
(tmp/t122/46FE30.txt):

- `mov ecx,[esi+0x234]` 0x46fe33 loads m_pGame.
- `mov dword [esi+0x252],0` 0x46fe39 clears m_nToolTip.
- `mov eax,[0x851878]` 0x46fe43 / `mov [esi+0x246],eax` 0x46fe48 --
  m_iPicked = the CGameObjectArray::INVALID_INDEX constant global
  (0xFFFFFFFF, verified in the image data).
- `mov byte [ecx+0x1ba1],0` 0x46fe4e -- m_pGame->m_tempCursor = 0.
- receiver `mov ecx,[esi+0x234]; add ecx,0x3884` 0x46fe55/0x46fe5b,
  call CAIGroup::GroupCancelMove 0x408660 at 0x46fe61 (GetGroup is
  inlined: the CAIGroup subobject sits at CInfGame+0x3884).
- `mov byte [edx+0x1ba1],4` 0x46fe6c -- m_tempCursor = 4.
- `or eax,0xffffffff` 0x46fe73 (eax was already the 0xFFFFFFFF
  constant -- the selectSquare fills reuse it);
  `mov [esi+0x3f6],0` 0x46fe76 clears m_groupMove; the four CRect
  dwords all get 0xFFFFFFFF: left 0x3dc 0x46fe80, right 0x3e4
  0x46fe86, top 0x3e0 0x46fe8c, bottom 0x3e8 0x46fe92.  The exe's
  store order within the rect is left/right/top/bottom; ours' is
  left/top/right/bottom -- same final state, which the oracle accepts
  as EQUAL(state).

Conventions:
1.  Fields: exe literals m_pGame 0x234, m_nToolTip 0x252, m_iPicked
    0x246, m_groupMove 0x3F6, m_selectSquare 0x3DC, CInfGame
    m_tempCursor 0x1BA1, CAIGroup subobject 0x3884; ours' live PDB
    offsets asserted equal to each (CGameArea src/CGameArea.h 0234/
    0252/0246/03F6/03DC, CInfGame src/CInfGame.h 1BA1/3884).
2.  GroupCancelMove seam: stubbed code-patched at each side's own
    address (exe 0x408660, ours' map ?GroupCancelMove@CAIGroup@@QAEXXZ)
    with this compared unmasked -- the compared receiver pins that
    both sides pass game+0x3884 (same m_pGame load, same group
    offset).  Its cancel-everything body is out of scope.
3.  The INVALID_INDEX global is read from each image's own data (exe
    [0x851878], ours' CGameObjectArray::INVALID_INDEX = -1,
    src/CGameObjectArray.cpp:43); no stub -- the compared stored value
    pins both.

Sets vary the pre-state (zeroed vs poisoned touched fields) and slide
the planted m_pGame by 0x100 (alt-game) to prove both sides address
m_tempCursor/group through the loaded pointer rather than a constant.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/46FE30.txt)
EXE_PGAME = 0x234
EXE_TOOLTIP = 0x252
EXE_PICKED = 0x246
EXE_GROUPMOVE = 0x3F6
EXE_SELECT = 0x3DC
EXE_TEMPCUR = 0x1BA1
EXE_GROUP = 0x3884

CASE = {
    'name': 'CGameArea::ClearInput',
    'short': 'ClearInput resets pick state and cancels the group move',
    'exe': 0x46FE30,
    'ours': 'CGameArea::ClearInput',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gcm_orig': 0x408660,
        'gcm_ours': ('map', '?GroupCancelMove@CAIGroup@@QAEXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    game = blk_alloc(0x5000) + inp['slide']   # CInfGame blob
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ao = layout.our_offsets(pdb, 'CGameArea')
        io = layout.our_offsets(pdb, 'CInfGame')
        pg = ao['m_pGame'][0]
        tt = ao['m_nToolTip'][0]
        pk = ao['m_iPicked'][0]
        gm = ao['m_groupMove'][0]
        se = ao['m_selectSquare'][0]
        tc = io['m_tempCursor'][0]
        gr = layout.nested_offset(pdb, 'CInfGame', ('m_group',))
        assert (pg, tt, pk, gm, se) == (EXE_PGAME, EXE_TOOLTIP, EXE_PICKED,
                                        EXE_GROUPMOVE, EXE_SELECT), \
            (pg, tt, pk, gm, se)
        assert (tc, gr) == (EXE_TEMPCUR, EXE_GROUP), (tc, gr)
    else:
        pg, tt, pk, gm, se = EXE_PGAME, EXE_TOOLTIP, EXE_PICKED, \
            EXE_GROUPMOVE, EXE_SELECT
        tc, gr = EXE_TEMPCUR, EXE_GROUP

    m.uc.mem_write(this + pg, pack('<I', game))
    if inp['poison']:
        for off in (tt, pk, gm):
            m.uc.mem_write(this + off, pack('<I', 0xDEADBEEF))
        for k in range(4):
            m.uc.mem_write(this + se + 4 * k, pack('<I', 0x76543210))
        m.uc.mem_write(game + tc, pack('<B', 0x77))

    m.add_stub({'name': 'CAIGroup::GroupCancelMove', 'kind': 'code',
                'addr': addrs['gcm_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': 0}})
    return m


W = dict(poison=False, slide=0)

SETS = {
    # zeroed pre-state: all stores unconditional
    'plain': dict(W),
    # poisoned touched fields: every one of them overwritten
    'poisoned': dict(W, poison=True),
    # m_pGame slid 0x100: tempCursor/group addresses follow the pointer
    'alt-game': dict(W, poison=True, slide=0x100),
}
