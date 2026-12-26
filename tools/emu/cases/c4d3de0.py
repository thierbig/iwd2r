"""0x4D3DE0 CUIManager::AddPanel(UI_PANELHEADER*) -- late panel add.

exe (0x4D3DE0, thiscall ret 0x4): SEH frame (handler 0x81480b), guard
`mov eax,[edi+4]; test eax,eax; je ret` on m_bInitialized (nonzero
test -- fInit proved the same field at this+4); reads panelInfo
(esi = arg) and checks nHeight (word +0xA) BEFORE nWidth (word +0x8) --
ours' source tests nWidth first; the conjunction is the same and only
the outcome is compared (the zero-flip sets prove each half separately,
and the distinct 640/480 planting proves ours reads the same two words
at the same offsets as the exe's UI_PanelHeader_st).  Happy path:
operator new(0x12a) (exe 0x7fc95b / ours ??2@YAPAXI@Z -- the size arg
is left UNMASKED so ours' sizeof(CUIPanel) is proven by the call list),
NULL -> `xor eax,eax` early-out; else CUIPanel ctor (exe 0x4d2750 /
ours ??0CUIPanel@@QAE@PAVCUIManager@@PAUUI_PanelHeader_st@@@Z) with
(this, panelInfo) -- stubbed on both sides with NO masks (receiver =
the new block and panelInfo both come from the deterministic preseed
heap, identical numeric addresses per side, so the call list proves
the wiring), returning the block; then
m_lPanels.AddTail(pPanel) with the list embedded at [this+0xAE]
(object end 0xCA = 0xAE + 0x1C MFC CObList: vptr, head+4, tail+8,
count+0xC, free+0x10, blocks+0x14, blockSize+0x18).

AddTail is STUBBED on both sides (exe CObList::AddTail 0x7fbe4e / ours
compat ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z 0x907d80): the
node-source strategy inside AddTail deliberately differs -- the exe's
MFC NewNode pops a free list (m_pNodeFree, fed by CPlex blocks; first
AddTail on an empty list allocates a plex block), while ours' compat
forwards to the header's inline CList::AddTail which news each 0xC
node (compat/mfc_list.cpp keeps AddTail out of line ON PURPOSE to
match the exe's call shape; compat/mfc_list.h:314).  Running them real
against a pre-fed free node diffs exactly that internal strategy
(exe writes m_pNodeFree + the free node; ours writes a fresh node and
never touches m_pNodeFree), which is compat-shim territory, not
AddPanel behaviour -- per the COMPAT RULE ours stays as-is and the
case compares AddPanel's own contract at the AddTail CALL level:
receiver (normalizes to this+0xae on both sides) and pPanel (the
deterministic new-block address).  The stubbed AddTail is what the
'newnull' set flips around: ret 0 from operator new drops both the
ctor and the AddTail call on both sides.

Sets: 'go' full path (w=640 h=480); 'notinit' guard skip (no calls);
'zerow'/'zeroh' prove each half of the width/height conjunction;
'newnull' flips operator new's ret to 0 (no ctor, no AddTail);
'poison' full path from an 0xAA-filled this+8..+0xA8 (guard and list
replanted after the poison).
"""

import struct

CASE = {
    'name': 'CUIManager::AddPanel',
    'short': 'AddPanel: init guard + nWidth/nHeight gate + new/ctor/AddTail',
    'exe': 0x4D3DE0,
    'ours': ('map', '?AddPanel@CUIManager@@QAEXPAUUI_PanelHeader_st@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bInitialized', 'm_lPanels'),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x4D2750,
        'ctor_ours': ('map',
                      '??0CUIPanel@@QAE@PAVCUIManager@@PAUUI_PanelHeader_st@@@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Guard state: 1 = initialized (full path), 0 = skip.
    m.uc.mem_write(this + 4, struct.pack('<I', inp.get('init', 0)))
    if inp.get('poison'):
        # Poison the interior but keep the guard (+4) and the list
        # (+0xAE..+0xCA) seedable below.
        m.uc.mem_write(this + 8, bytes([0xAA]) * (0xA8 - 8))

    # panelInfo fixture: full UI_PanelHeader_st (0x1C bytes) with the
    # distinctive 640x480 words at +8/+0xA the exe (and ours) test.
    w = inp.get('w', 640)
    h = inp.get('h', 480)
    pinfo = m.preseed_heap(0x1C, struct.pack(
        '<I I I I 8s H H',
        0x00515024,                       # nPanelID
        0x00020001,                       # x=1, y=2
        (h << 16) | (w & 0xFFFF),         # nWidth, nHeight
        0x00040003,                       # nType=3, nControls=4
        b'mosaic!\x00',                   # RESREF refMosaic
        5,                                # nFirstControl
        2), 0)                            # wFlags
    # 'val' arg mode pushes the DWORD AT the given address, so the arg
    # cell is a separate holder planted with the pinfo pointer (the
    # c4d3b80 pwarp pattern).
    hold = m.preseed_heap(4, struct.pack('<I', pinfo), 0)
    m.arg_blocks = [('pinfo', hold, 4, 'val')]
    for n, a, s, _md in m.arg_blocks:
        m.block_init[n] = bytes(m.uc.mem_read(a, s))

    # The block operator new hands back (content unread: the ctor is
    # stubbed, AddPanel only tests it for NULL and lists it).
    pnew = blk_alloc(0x12A)

    # m_lPanels at this+0xAE (0x1C bytes, ends at this+0xCA = object
    # end): empty-list state.  AddTail is stubbed on both sides, so the
    # node bookkeeping (m_pNodeFree / plex) stays out of the compare.
    m.uc.mem_write(this + 0xAE, struct.pack(
        '<7I', 0xDDDDDDDD, 0, 0, 0, 0, 0, 0x10))

    # operator new -- stubbed on both sides (exe CRT 0x7fc95b vs ours
    # ??2@YAPAXI@Z would race real heaps); the size arg stays unmasked
    # so the 0x12a sizeof(CUIPanel) is in the compared call list.  The
    # 'newnull' set flips the ret to 0 (exe `test eax,eax` early-out).
    m.add_stub({'name': 'operator new',
                'kind': 'code', 'addr': addrs['new_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'default': {'ret': 0 if inp.get('newnull') else pnew}})

    # CUIPanel ctor -- stubbed both sides; AddPanel only consumes the
    # returned this.  No masks: receiver (pnew) and panelInfo are
    # deterministic preseed addresses, identical per side.
    m.add_stub({'name': 'CUIPanel::CUIPanel',
                'kind': 'code', 'addr': addrs['ctor_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': pnew}})

    # AddTail -- stubbed both sides, NO masks: receiver normalizes to
    # this+0xae and pPanel is the deterministic pnew address, so the
    # call list proves the wiring; the node-source divergence inside
    # (exe free-list vs ours new-per-node) is documented compat shape.
    m.add_stub({'name': 'CPtrList::AddTail',
                'kind': 'code', 'addr': addrs['at_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})

    return m


SETS = {
    'go': {'init': 1, 'w': 640, 'h': 480},
    'notinit': {'init': 0, 'w': 640, 'h': 480},
    'zerow': {'init': 1, 'w': 0, 'h': 480},
    'zeroh': {'init': 1, 'w': 640, 'h': 0},
    'newnull': {'init': 1, 'w': 640, 'h': 480, 'newnull': 1},
    'poison': {'init': 1, 'w': 640, 'h': 480, 'poison': 0xAA},
}
