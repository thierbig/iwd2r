"""0x4C6A90 CGameJournal::UpdateTextDisplay(INT nChapter,
CUIControlTextDisplay* pText) -> void.

exe 0x4C6A90 (thiscall, ret 8): clamp nChapter to [0,6] (branchy
cmp/test pairs; ours: cmov max(min())), assert 0x246 = 582 (pText !=
NULL), pText->RemoveAll 0x4E2B50, assert 0x248 = 584
(m_aChapters[nChapter] != NULL), bControlled = al from
CInfGame::GetCharactersControlled 0x5C1090 -- exe INLINES the chain
([[0x8CF6DC]+0x1C54] then call, 0x4C6AFB), ours makes TWO real calls
GetObjectGame 0x48D420 + GetCharactersControlled 0x637AF0 through ILT
thunks -- then a CPtrList walk: head = [list+4], entry = [node+8],
next = [node+0]; `test byte [entry+0xE], bl` -- m_bCharacter &
bControlled != 0 -> entry->UpdateTextDisplay(pText) 0x4C5FC0; after
the walk pText->ScrollToBottom 0x4E3D60.  NO stores anywhere -- the
only observables are the recorded stub call stream (rmall / entryupd
per hit / scroll + the noreturn ua tripwire).

ours (src/CGameJournal.cpp:289) identical shape: same clamp, same
asserts (582/584 -- same __LINE__ numbers), same walk, same
m_bCharacter BYTE at entry+0xE.

Stubbing:
  rmall/scroll : display methods stubbed both sides (real bodies are
                 Bart-lane CUIControlTextDisplay internals, irrelevant
                 here); receivers are the SAME shared pText fixture;
                 recorded -- the stream pins order.
  entryupd     : CGameJournalEntry::UpdateTextDisplay stubbed both
                 sides, RECORDED with arg_masks [None, None] -- the
                 entry fixtures and pText live at identical addresses
                 on both sides, so the per-hit call stream pins which
                 entries matched (the m_bCharacter bit test) and the
                 walk order.
  gcc          : GetCharactersControlled stubbed both sides,
                 inline_ok -- exe calls it ONCE, ours only after a
                 GetObjectGame call, so the raw call streams differ by
                 construction; the bControlled VALUE is pinned by data
                 flow into the recorded entryupd hit/miss instead.
  getog        : ours-only stub (exe has no GetObjectGame call -- its
                 chain is inlined), inline_ok, default ret = the
                 shared inf-game fixture.
  ua           : UtilAssert noreturn tripwire, expr cstr (arg 2)
                 compared by content; exe arms are in-line, ours are
                 out-of-line past the ret (0x595044 = 582, 0x59505A =
                 584); line numbers match ours __LINE__ and are
                 masked anyway.

m_aChapters: exe m_pData at this+4 (EXE_PD_OFF); ours computed live
via layout (nested CArray m_pData) -- no ours-side offset literals.
Chitin global written per side: exe 0x8CF6DC, ours map
?g_pBaldurChitin@@3PAVCBaldurChitin@@A; exe chain field 0x1C54 is an
exe-side literal.

No UB arm: the clamp covers every nChapter; an empty list (head NULL)
is a clean no-walk; both asserts are driven as sets.

Sets:
  set1-walk-mixed  : chapter 2, entries m_bCharacter [0x01, 0xFA],
                     bControlled 0x05 -> first hits (entryupd once),
                     second missed; pins the bit test both ways + order
  set2-clamp-neg   : nChapter -3 -> clamped to slot 0, entry 0x05 -> hit
  set3-clamp-high  : nChapter 9 -> clamped to slot 6, entry 0x04 -> hit
  set4-empty-list  : chapter 3, empty list -> rmall + scroll only
  set5-null-display: pText NULL -> assert 582 noreturn both sides
  set6-null-slot   : chapter 1 slot NULL -> assert 584 noreturn
                     (fires after rmall, before the chitin chain)
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>
EXE_CHITIN_CHAIN = 0x1C54      # chitin+0x1C54 = the CInfGame ptr

BVAL = 0x05                    # bControlled stubbed return (both sides)

SETS = {
    'set1-walk-mixed':   dict(chapter=2, entries=[0x01, 0xFA]),
    'set2-clamp-neg':    dict(chapter=-3, entries=[0x05], slot=0),
    'set3-clamp-high':   dict(chapter=9, entries=[0x04], slot=6),
    'set4-empty-list':   dict(chapter=3, entries=[]),
    'set5-null-display': dict(chapter=1, entries=[0x05], ptext_null=True),
    'set6-null-slot':    dict(chapter=1, entries=[0x05], null_slot=True),
}

CASE = {
    'name': 'CGameJournal::UpdateTextDisplay',
    'short': 'CGameJournal-UpdateTextDisplay',
    'exe': 0x4C6A90,
    'ours': ('map', '?UpdateTextDisplay@CGameJournal@@QAEXHPAV'
                    'CUIControlTextDisplay@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': EXE_VT_LIST,
        'vt_ours': ('map',
                    '??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@'
                    '@@6B@'),
        'rmall_orig': 0x4E2B50,
        'rmall_ours': ('map', '?RemoveAll@CUIControlTextDisplay@@QAEXXZ'),
        'scroll_orig': 0x4E3D60,
        'scroll_ours': ('map', '?ScrollToBottom@CUIControlTextDisplay@@'
                               'QAEXXZ'),
        'entryupd_orig': 0x4C5FC0,
        'entryupd_ours': ('map', '?UpdateTextDisplay@CGameJournalEntry@@'
                                 'QAEXPAVCUIControlTextDisplay@@@Z'),
        'gcc_orig': 0x5C1090,
        'gcc_ours': ('map', '?GetCharactersControlled@CInfGame@@QAEEXZ'),
        'getog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame'
                              '@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    c_ch = blk_alloc(4)
    c_pt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('nChapter', c_ch, 4, 'val'), ('pText', c_pt, 4, 'val')])
    m.set_arg('nChapter', 0, struct.pack('<i', inp['chapter']))

    if side == 'orig':
        off_pd = EXE_PD_OFF
        chain = EXE_CHITIN_CHAIN
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array
        chain = None

    w = m.uc.mem_write

    # display fixture: never dereffed (rmall/scroll stubbed); its
    # address is the pText arg -> identical on both sides
    disp = blk_alloc(4)
    ptext = 0 if inp.get('ptext_null') else disp
    m.set_arg('pText', 1, struct.pack('<I', ptext))

    # chitin global -> inf game (exe reads chitin+0x1C54 directly;
    # ours gets the same fixture from the getog stub's default ret)
    chitin = blk_alloc(0x1D00)
    j_obj = blk_alloc(4)
    w(addrs['chitin_' + side], struct.pack('<I', chitin))
    if chain is not None:
        w(chitin + chain, struct.pack('<I', j_obj))

    # 7 chapter slots (slot NULL for set6); each list carries a node
    # chain; entries hold m_bCharacter (BYTE) at +0xE -- read-only walk
    active = inp.get('slot', max(min(inp['chapter'], 6), 0))
    slots = blk_alloc(7 * 4)
    for i in range(7):
        if i == active and inp.get('null_slot'):
            w(slots + i * 4, struct.pack('<I', 0))   # NULL slot -> 584
            continue
        lst = blk_alloc(0x1C)
        w(lst, struct.pack('<I', addrs['vt_' + side]))   # vptr
        n = len(inp['entries'])
        prev = 0
        for k in range(n - 1, -1, -1):           # build tail -> head
            node = blk_alloc(0xC)
            ent = blk_alloc(0x10)
            w(ent + 0xE, struct.pack('<B', inp['entries'][k]))
            w(ent + 0xF, struct.pack('<B', 0))
            w(node + 0x0, struct.pack('<I', prev))   # pNext
            w(node + 0x4, struct.pack('<I', 0))      # pPrev
            w(node + 0x8, struct.pack('<I', ent))    # data
            prev = node
        w(lst + 0x4, struct.pack('<I', prev))        # m_pNodeHead
        w(lst + 0x8, struct.pack('<I', prev))        # m_pNodeTail
        w(lst + 0xC, struct.pack('<i', n))           # m_nCount
        w(slots + i * 4, struct.pack('<I', lst))
    w(this + off_pd, struct.pack('<I', slots))

    # UtilAssert noreturn tripwire; expr cstr (arg 2) compared by content
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # display methods: recorded both sides (same shared receiver fixture)
    for nm in ('rmall', 'scroll'):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[nm + '_' + side],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0}})
    # per-entry display call: RECORDED -- pins the m_bCharacter hit set
    m.add_stub({'name': 'entryupd', 'kind': 'code',
                'addr': addrs['entryupd_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    # GetCharactersControlled: exe 1 call, ours after GetObjectGame ->
    # inline_ok both sides; the VALUE flows into the entryupd stream
    m.add_stub({'name': 'gcc', 'kind': 'code',
                'addr': addrs['gcc_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': BVAL}})
    # ours-only GetObjectGame (exe chain is inlined): invisible
    if side == 'ours':
        m.add_stub({'name': 'getog', 'kind': 'code',
                    'addr': addrs['getog_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': j_obj}})
    return m
