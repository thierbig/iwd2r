"""0x4C7560 CGameJournal::DeleteEntry(STRREF strRef) -> void.

exe 0x4C7560 (thiscall, ret 4): scan all 7 chapter lists of
m_aChapters (count gate [list+0xC] then head gate [list+4]), walk the
CPtrList nodes (entry = [node+8], next = [node+0]) comparing
[entry+0] NUMERICALLY against strRef (the m_strText slot as a plain
dword -- `cmp [ebp],edx`); on the FIRST match call MFC
CPtrList::RemoveAt 0x7FB3E3 (stdcall ret 4) on that node, then a
gated tail: byte [g_pChitin+0x1032] == 1 (session open) AND
[g_pBaldurChitin+0x3C4] == [g_pBaldurChitin+0x1C6C] (GetActiveEngine
inlined, active engine == m_pEngineJournal) AND nChapter ==
m_pEngineJournal->m_nChapter ([j+0x442]) -> pText =
[j->vtbl+0xCC](2,1)->GetPanel 0x4D4000->GetControl 0x4D2CA0 chain and
UpdateTextDisplay(m_nChapter, pText) 0x4C6A90 (ret 8).  Return after
the first match (later matches untouched).

ours (src/CGameJournal.cpp:597) identical shape with two inlining
drifts: (a) the exe CALLS MFC RemoveAt while ours INLINES the same
unlink fixups (prev->pNext / next->pPrev / head / tail) + operator
delete(node, 0xC) + m_nCount--; (b) ours' tail walks REAL calls
cNetwork.GetSessionOpen + CBaldurChitin::GetActiveEngine + GetPanel +
GetControl (the exe has the session byte and active-engine compare
inlined, and folds GetPanel(2)+GetControl(1) into the one slot-0xCC
virtual that takes (2,1)); the final UpdateTextDisplay args are
IDENTICAL on both sides.

Stubbing:
  rmat   : exe-only stub AT the real RemoveAt 0x7FB3E3 with the new
           machine.py 'remove_at' action -- performs the same four
           recorded unlink stores ours makes natively, so the state
           lanes compare (head/tail/both-neighbour branches all
           driven); inline_ok (the exe free of the node happens
           inside the real RemoveAt, ours' is the separate free stub
           -- both invisible).
  free   : ours-only operator delete stub, action 'free', inline_ok.
  sess   : ours-only CNetwork::GetSessionOpen stub, inline_ok,
           scripted ret 1/0 per set (exe reads byte [g_pChitin
           +0x1032] inline instead -- planted per set).
  acteng : ours-only CBaldurChitin::GetActiveEngine stub, inline_ok,
           scripted ret = journal / decoy per set (exe compares
           [g_pBaldurChitin+0x3C4] inline instead -- planted per
           set).
  spanel/sctl : GetPanel/GetControl stubbed both sides, inline_ok --
           the exe inlines them into the (2,1)-arg slot-0xCC virtual
           while ours calls them separately (decomposition drift);
           the RESULT is pinned by data flow into upd's recorded
           args (pText identical address both sides).
  upd    : CGameJournal::UpdateTextDisplay stubbed both sides,
           RECORDED with NO masks -- raw args are (journal this,
           nChapter value, pText) and are identical by construction,
           pinning that both sides read m_nChapter from their own
           layout (exe [j+0x442] vs ours layout offset) and pass the
           same display pointer.
  slot 0xCC virtual: exe-side STUBBED at 0x427850 (stdcall ret 8 --
           the caller pushes (2,1) and expects the callee to clean
           them; returning the value the real lea-getter shape
           produces, j_obj+0x30); ours dispatches through its REAL
           CScreenJournal vtable (slot 0xCC -> ILT thunk -> 0x4911F0
           `lea eax,[ecx+0x30]; ret`, zero args) which runs real and
           returns the same j_obj+0x30.  inline_ok: the call exists
           on the exe side only.

The slotcc stub pops 8, keeping the exe stack balanced into the
pop x4 + ret 4 epilogue (first run with a plain-ret body proved the
callee MUST clean the (2,1) args: the epilogue then retpopped saved
ebp as EIP).  Ours self-heals with mov esp,ebp.  No UB arm beyond
NULL fixtures: an unmatched strRef walks all 7 lists and returns; a
NULL chapter slot faults on the count read on both sides (no assert
in this function -- no set).

Sets:
  set1-found-active  : match is the MIDDLE node of chapter 2 (both
                       neighbour fixups), nChapter == m_nChapter == 2,
                       session open, right engine -> rmat + upd
  set2-head-tail-node: single-node list (node is head AND tail ->
                       [list+4]=0 / [list+8]=0 branches), but
                       nChapter=1 != m_nChapter=0 -> rmat only (the
                       m_nChapter gate alone kills the tail)
  set3-not-found     : 7 x [0x1111], no match -> full walk, no
                       stores, no tail
  set4-sess-closed   : match in chapter 1, everything aligned, but
                       session byte 0 / sess stub ret 0 -> rmat only
  set5-wrong-engine  : same but active engine == decoy -> rmat only
  set6-multi-first   : MATCH in chapter 0 AND chapter 5 -> only
                       chapter 0 is removed (chapter 5 count stays 1
                       in the final state -- first-match return),
                       tail ON with nChapter 0
  set7-head-of-two   : match is the HEAD node of a 2-node list
                       (node != tail -> nxt->pPrev = prv fixup store,
                       head branch [list+4] = nxt), tail ON
  set8-tail-of-two   : match is the TAIL node of a 2-node list
                       (node != head -> prv->pNext = nxt fixup store,
                       tail branch [list+8] = prv), tail ON
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>
EXE_SESS_OFF = 0x1032          # g_pChitin: cNetwork session-open BYTE
EXE_JOURN_OFF = 0x1C6C         # g_pBaldurChitin: m_pEngineJournal
EXE_ACTENG_OFF = 0x3C4         # g_pBaldurChitin: pActiveEngine
EXE_MNCH_OFF = 0x442           # CScreenJournal: m_nChapter
EXE_GETMGR = 0x427850          # slot-0xCC body: lea eax,[ecx+0x30]; ret
EXE_RMAT = 0x7FB3E3            # MFC CPtrList::RemoveAt (ret 4)
EXE_SPANEL = 0x4D4000          # CUIManager::GetPanel (folded in exe)
EXE_SCTL = 0x4D2CA0            # CUIPanel::GetControl (folded in exe)
EXE_UPD = 0x4C6A90             # CGameJournal::UpdateTextDisplay (ret 8)

SETS = {
    'set1-found-active':   dict(chaps={0: [0x1111], 1: [0x2222],
                                       2: [0x1111, 0xBEEF, 0x3333]},
                                nchapter=2, mnchapter=2),
    'set2-head-tail-node': dict(chaps={2: [0xBEEF]},
                                nchapter=1, mnchapter=0),
    'set3-not-found':      dict(chaps={i: [0x1111] for i in range(7)},
                                nchapter=3, mnchapter=3),
    'set4-sess-closed':    dict(chaps={1: [0xBEEF]},
                                nchapter=1, mnchapter=1, sess=False),
    'set5-wrong-engine':   dict(chaps={1: [0xBEEF]},
                                nchapter=1, mnchapter=1, eng_ok=False),
    'set6-multi-first':    dict(chaps={0: [0xBEEF], 5: [0xBEEF]},
                                nchapter=0, mnchapter=0),
    'set7-head-of-two':    dict(chaps={2: [0xBEEF, 0x1111]},
                                nchapter=2, mnchapter=2),
    'set8-tail-of-two':    dict(chaps={2: [0x1111, 0xBEEF]},
                                nchapter=2, mnchapter=2),
}

CASE = {
    'name': 'CGameJournal::DeleteEntry',
    'short': 'CGameJournal-DeleteEntry',
    'exe': 0x4C7560,
    'ours': ('map', '?DeleteEntry@CGameJournal@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'chiting_orig': 0x8CF6D8,
        'chiting_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': EXE_VT_LIST,
        'vt_ours': ('map',
                    '??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@'
                    '@@6B@'),
        'vtj_ours': ('map', '??_7CScreenJournal@@6B@'),
        'slotcc_orig': EXE_GETMGR,
        'rmat_orig': EXE_RMAT,
        'free_ours': ('map', '??3@YAXPAXI@Z'),
        'sess_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'acteng_ours': ('map', '?GetActiveEngine@CBaldurChitin@@QAEPAVC'
                               'BaldurEngine@@XZ'),
        'spanel_orig': EXE_SPANEL,
        'spanel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
        'sctl_orig': EXE_SCTL,
        'sctl_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@'
                             '@I@Z'),
        'upd_orig': EXE_UPD,
        'upd_ours': ('map', '?UpdateTextDisplay@CGameJournal@@QAEXHPAV'
                            'CUIControlTextDisplay@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    c_sr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('strRef', c_sr, 4, 'val')])
    m.set_arg('strRef', 0, struct.pack('<I', 0xBEEF))

    if side == 'orig':
        off_pd = EXE_PD_OFF
        journ_off = EXE_JOURN_OFF
        mnch_off = EXE_MNCH_OFF
        sess_off = EXE_SESS_OFF
        acteng_off = EXE_ACTENG_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array
        journ_off = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineJournal'][0]
        mnch_off = layout.our_offsets(pdb, 'CScreenJournal')['m_nChapter'][0]
        sess_off = None          # ours: scripted sess stub, no byte read
        acteng_off = None        # ours: scripted acteng stub, no field

    w = m.uc.mem_write

    # fixtures: control + display dummies (addresses only -- spanel/sctl
    # are inline_ok and upd receives disp as a RECORDED arg value)
    ctl = blk_alloc(4)
    disp = blk_alloc(4)
    decoy = blk_alloc(4)

    # one chitin-shaped fixture serves BOTH globals (fields don't collide)
    chitin = blk_alloc(0x1D00)
    # journal screen object: vptr +0, GetManager returns this+0x30,
    # m_nChapter at the per-side layout offset
    j_obj = blk_alloc(0x450)
    w(addrs['chiting_' + side], struct.pack('<I', chitin))
    w(addrs['chitin_' + side], struct.pack('<I', chitin))
    w(chitin + journ_off, struct.pack('<I', j_obj))
    w(j_obj + mnch_off, struct.pack('<i', inp['mnchapter']))
    if sess_off is not None:
        w(chitin + sess_off, struct.pack('<B', 1 if inp.get('sess', True)
                                         else 0))
    if acteng_off is not None:
        w(chitin + acteng_off,
          struct.pack('<I', j_obj if inp.get('eng_ok', True) else decoy))

    # slot-0xCC virtual: exe-side STUBBED at 0x427850 (stdcall ret 8 --
    # the caller pushes (2,1) and expects the callee to clean them, so a
    # plain-ret body would desync the epilogue); returns j_obj+0x30, the
    # value the real lea-getter shape produces.  inline_ok: exe-only
    # call, ours has no counterpart (ours dispatches through its real
    # CScreenJournal vtable: slot 0xCC -> ILT -> 0x4911F0 lea+ret, which
    # runs REAL and returns the same j_obj+0x30).
    if side == 'orig':
        v = blk_alloc(0x100)
        w(v + 0xCC, struct.pack('<I', EXE_GETMGR))
        w(j_obj, struct.pack('<I', v))
    else:
        w(j_obj, struct.pack('<I', addrs['vtj_ours']))

    # 7 chapter slots; each list a fully-linked CPtrList (node: pNext +0,
    # pPrev +4, data +8; list: head +4, tail +8, count +0xC); entry+0
    # holds the dword compared against strRef
    slots = blk_alloc(7 * 4)
    for i in range(7):
        values = inp['chaps'].get(i, [])
        lst = blk_alloc(0x1C)
        w(lst, struct.pack('<I', addrs['vt_' + side]))
        nodes = []
        for val in values:
            node = blk_alloc(0xC)
            ent = blk_alloc(0x10)
            w(ent + 0, struct.pack('<I', val))
            nodes.append((node, ent))
        for k, (node, _ent) in enumerate(nodes):
            nxt = nodes[k + 1][0] if k + 1 < len(nodes) else 0
            prv = nodes[k - 1][0] if k > 0 else 0
            w(node + 0, struct.pack('<I', nxt))
            w(node + 4, struct.pack('<I', prv))
            w(node + 8, struct.pack('<I', _ent))
        head = nodes[0][0] if nodes else 0
        tail = nodes[-1][0] if nodes else 0
        w(lst + 0x4, struct.pack('<I', head))
        w(lst + 0x8, struct.pack('<I', tail))
        w(lst + 0xC, struct.pack('<i', len(nodes)))
        w(slots + i * 4, struct.pack('<I', lst))
    w(this + off_pd, struct.pack('<I', slots))

    # exe-only: MFC RemoveAt at its real address -- the 'remove_at'
    # action performs the recorded unlink stores ours makes natively;
    # inline_ok keeps the (one-sided) call out of the streams
    if side == 'orig':
        m.add_stub({'name': 'rmat', 'kind': 'code',
                    'addr': addrs['rmat_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'action': 'remove_at', 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        # ours inlines the unlink + calls operator delete(node, 0xC)
        m.add_stub({'name': 'free', 'kind': 'code',
                    'addr': addrs['free_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'action': 'free', 'inline_ok': True,
                    'default': {'ret': 0}})
        # session-open gate: ours calls the real getter (scripted ret)
        m.add_stub({'name': 'sess', 'kind': 'code',
                    'addr': addrs['sess_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 1 if inp.get('sess', True) else 0}})
        # active-engine gate: ours calls the real getter (scripted ret)
        m.add_stub({'name': 'acteng', 'kind': 'code',
                    'addr': addrs['acteng_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': j_obj if inp.get('eng_ok', True)
                                else decoy}})
    # GetPanel/GetControl: stubbed both sides, inline_ok (the exe folds
    # them into the (2,1)-arg slot-0xCC virtual; ours calls them with
    # (2)/(1)) -- decomposition drift; the pText RESULT is pinned by
    # data flow into upd's recorded args
    m.add_stub({'name': 'spanel', 'kind': 'code',
                'addr': addrs['spanel_' + side],
                'conv': 'thiscall',
                'nargs': 0 if side == 'orig' else 1,
                'pop': 0 if side == 'orig' else 4,
                'arg_masks': [None] if side == 'orig' else [None, None],
                'inline_ok': True, 'default': {'ret': ctl}})
    m.add_stub({'name': 'sctl', 'kind': 'code',
                'addr': addrs['sctl_' + side],
                'conv': 'thiscall',
                'nargs': 0 if side == 'orig' else 1,
                'pop': 0 if side == 'orig' else 4,
                'arg_masks': [None] if side == 'orig' else [None, None],
                'inline_ok': True, 'default': {'ret': disp}})
    # exe-only slot-0xCC virtual (see fixture comment above)
    if side == 'orig':
        m.add_stub({'name': 'slotcc', 'kind': 'code',
                    'addr': addrs['slotcc_orig'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None, None],
                    'inline_ok': True, 'default': {'ret': j_obj + 0x30}})
    # UpdateTextDisplay: RECORDED, NO masks -- raw args (journal this,
    # nChapter, pText) are identical by construction and pin the
    # m_nChapter read and the display pointer end to end
    m.add_stub({'name': 'upd', 'kind': 'code',
                'addr': addrs['upd_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0}})
    return m
