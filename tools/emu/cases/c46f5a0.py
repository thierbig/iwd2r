"""CGameArea::CanSaveGame (0x46F5A0) vs ours.

Flag arm: (m_header.m_flags & 1) != 0 -> *strError = 16502, FALSE
(exe 0x46f5ba mov eax,[esp+0x18]; 0x46f5c1 mov dword [eax],0x4076;
0x46f5c7 xor al,al; 0x46f5cb ret 4). Otherwise three back-to-front
walks of m_lVertSortFlight / m_lVertSort / m_lVertSortBack: the exe
inlines the CObList walk (tail pointer at list+8: 0x46f5ce [ebp+0x9d2]
flight, 0x46f62c [ebp+0x99a] sort, 0x46f68a [ebp+0x9b6] back), reads
the object id at node+8 and steps node->pPrev at node+4 -- the shared
VC6-MFC CNode {pNext+0, pPrev+4, data+8} layout of compat/mfc_list.h,
so one node chain seeds both sides. List tails are seeded per side at
each image's own list offsets (exe literals from the listing, ours read
live via layout.our_offsets).

Per node: GetShare(iObject, THREAD_ASYNCH, &pObject, INFINITE)
(0x46f5f3 call 0x599a50; loops 2/3 at 0x46f650/0x46f6b3). NO retry:
only SUCCESS ([0x85186c]==0) enters the body, every other code advances
with NO ReleaseShare and NO override call. On SUCCESS
pObject->CanSaveGame(strError) is dispatched virtually through vtable
slot +0x28 (exe 0x46f60b call [eax+0x28]; ours' CGameObject::CanSaveGame
is slot /* 0028 */), so the fake vtable seeds only that slot with the
per-side stub address (exe side 0x47C830, the constant strError=-1/TRUE
answer folded into ten vtables per docs/evidence/47C830.md). TRUE ->
ReleaseShare(iObject, THREAD_ASYNCH, INFINITE) (0x599e70; the -1 is
pushed before the branch at 0x46f610/0x46f66d/0x46f6d0); FALSE -> the
same ReleaseShare then return FALSE WITHOUT touching strError
(0x46f6fd..0x46f715 loop 1, 0x46f718..0x46f730 loops 2/3) -- the
override writes strError, the caller does not. All lists drained ->
*strError = -1 and TRUE (0x46f6e9 mov dword [eax],0xffffffff, 0x46f6f6
mov al,1; second copy at 0x46f733 for the empty-loop-3 skip).

Return is BOOLEAN (BYTE in AL, 0x46f6f6 mov al,1) compared with
returns='u8'. strError is a STRREF& -- a reference to a 4-byte block
whose final content the state diff compares (flag arm 16502, override
write, TRUE-tail -1).

No NULL-pObject set: the exe NULL-derefs pObject on a SUCCESS without
a store (0x46f600 mov ecx,[esp+0x10]; 0x46f608 mov eax,[ecx]); UB is
not reproduced.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::CanSaveGame',
    'short': 'c46f5a0',
    'exe': 0x46F5A0,
    'ours': 'CGameArea::CanSaveGame',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA00,  # covers m_pGame 0x234 and the sort lists 0x992..0x9E6
    'members': [],
    'field_mapped': False,
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'cansave_orig': 0x47C830,
        'cansave_ours': ('map', '?CanSaveGame@CGameObject@@UAEEAAI@Z'),
    },
    'returns': 'u8',
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'mpgame': 0x234,    # 0x46f5a6 mov esi,[ebp+0x234] (CGameArea::m_pGame)
    'flags': 0xC,       # 0x46f5ac mov al,[ebp+0xc] (m_header.m_flags)
    'flt': 0x9CA,       # m_lVertSortFlight (tail +8 loaded at 0x46f5ce)
    'srt': 0x992,       # m_lVertSort (tail +8 loaded at 0x46f62c)
    'bck': 0x9AE,       # m_lVertSortBack (tail +8 loaded at 0x46f68a)
}

_SETS_BASE = {
    'flags': 0,
    'flight': [201, 202],
    'sort': [101],
    'back': [301],
    'csret': 1,
    'cswrite': None,
    'gsrets': None,
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        off = {
            'mpgame': ga['m_pGame'][0],
            'flags': layout.nested_offset(pdb, 'CGameArea',
                                          ('m_header', 'm_flags')),
            'flt': ga['m_lVertSortFlight'][0],
            'srt': ga['m_lVertSort'][0],
            'bck': ga['m_lVertSortBack'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    # Fixed allocation order on both sides so recorded pointers normalize
    # equal: this, fake CInfGame, fake CGameObject, vtable, strError
    # block, then the two flight nodes, one sort node, one back node.
    this = blk_alloc(0xA00)
    game = blk_alloc(0x3740)    # fake CInfGame; GetShare this = game+0x372C
    pobj = blk_alloc(0x10)      # fake CGameObject: vptr only
    vtbl = blk_alloc(0x30)      # slot +0x28 -> CanSaveGame
    err = blk_alloc(4)
    nfa = blk_alloc(0x10)
    nfb = blk_alloc(0x10)
    ns = blk_alloc(0x10)
    nbk = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xA00,
                [('strError', err, 4, 'ref')])
    m.set_this(off['mpgame'], pack('<I', game))
    m.set_this(off['flags'], pack('<I', inp['flags']))
    m.uc.mem_write(err, pack('<I', 0x11223344))

    # Fake game object: vtable slot +0x28 = CanSaveGame.
    m.uc.mem_write(vtbl + 0x28, pack('<I', addrs['cansave_' + side]))
    m.uc.mem_write(pobj, pack('<I', vtbl))

    def chain(nodes, ids):
        # VC6-MFC CNode: pNext+0 / pPrev+4 / data+8; ids[len-1] is the
        # tail (visited first by GetTailPosition/GetPrev).
        for i, (na, ident) in enumerate(zip(nodes, ids)):
            nxt = nodes[i + 1] if i + 1 < len(ids) else 0
            prv = nodes[i - 1] if i > 0 else 0
            m.uc.mem_write(na, pack('<III', nxt, prv, ident))

    for key, field, nodes in (('flt', 'flight', (nfa, nfb)),
                              ('srt', 'sort', (ns,)),
                              ('bck', 'back', (nbk,))):
        ids = inp[field][:len(nodes)]
        if ids:
            chain(nodes, ids)
            m.set_this(off[key] + 8, pack('<I', nodes[len(ids) - 1]))

    ncalls = len(inp['flight']) + len(inp['sort']) + len(inp['back'])
    wcall = [(2, [(pobj, 4)])]  # slot 2 = &pObject (masked from the diff)
    # threadNum (arg slot 1) is masked on both stubs: it is a BYTE param,
    # so the pushed dword's upper 24 bits are ABI-undefined -- ours loads
    # it with mov cl,[const] leaving stale ECX upper bits, the exe clears
    # the register first (xor eax,eax; mov al,[0x851873] at 0x46f5d8,
    # 0x46f63e; xor ecx,ecx variants at 0x46f675/0x46f698/0x46f6d4). The
    # byte itself is the compiled-in constant THREAD_ASYNCH=0 on both
    # sides, so masking the dword hides no semantic difference.
    gs = {
        'name': 'CGameObjectArray::GetShare', 'kind': 'func',
        'addr': addrs['getshare_' + side], 'conv': 'thiscall', 'nargs': 4,
        'pop': 0x10, 'arg_masks': [None, None, 0, 0, 0],
        'default': {'ret': 0}, 'rets_writes': [wcall] * ncalls,
    }
    if inp['gsrets'] is not None:
        # Scripted failure: one node, one call, NO pObject store.
        assert ncalls == 1 and len(inp['gsrets']) == 1, inp
        gs['rets'] = list(inp['gsrets'])
        gs['rets_writes'] = [[] for _ in inp['gsrets']]
    m.add_stub(gs)

    m.add_stub({
        'name': 'CGameObjectArray::ReleaseShare', 'kind': 'func',
        'addr': addrs['release_' + side], 'conv': 'thiscall',
        'nargs': 3, 'pop': 0xC, 'arg_masks': [None, None, 0, 0],
        'default': {'ret': 0},
    })

    cs = {
        'name': 'CGameObject::CanSaveGame', 'kind': 'func',
        'addr': addrs['cansave_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
        'default': {'ret': inp['csret']},
    }
    if inp['cswrite'] is not None:
        # The override writes strError; the caller must not overwrite it.
        cs['rets_writes'] = [[(0, [(inp['cswrite'], 4)])]] * ncalls
    m.add_stub(cs)
    return m


SETS = {
    # Flag clear, four nodes: flight tail-first (202, 201), then sort
    # (101), then back (301); every GetShare SUCCESS, every override
    # TRUE, ReleaseShare per node, strError = -1, TRUE.
    'happy': dict(_SETS_BASE),
    # Flag set -> *strError = 16502 (0x4076), FALSE, zero stub calls.
    'flag-set': {**_SETS_BASE, 'flags': 1},
    # Override FALSE, writing strError via the stub: ReleaseShare then
    # FALSE, strError keeps the override's value (the caller does not
    # write it) -- the loop-1 FALSE arm at 0x46f6fd.
    'override-false': {**_SETS_BASE, 'flight': [201], 'sort': [], 'back': [],
                       'csret': 0, 'cswrite': 0x1234},
    # Override FALSE reached from the SORT loop's FALSE arm (0x46f718).
    'override-false-sort': {**_SETS_BASE, 'flight': [], 'sort': [101],
                            'back': [], 'csret': 0},
    # GetShare returns DENIED (5): advance with NO override call and NO
    # ReleaseShare; strError = -1, TRUE.
    'getshare-denied': {**_SETS_BASE, 'flight': [100], 'sort': [], 'back': [],
                        'gsrets': [5]},
    # GetShare returns SHARED (4): NO retry here (unlike CompressTime's
    # walk) -- only SUCCESS enters the body at all.
    'getshare-shared-no-retry': {**_SETS_BASE, 'flight': [100], 'sort': [],
                                 'back': [], 'gsrets': [4]},
    # All three lists empty -> strError = -1, TRUE, zero calls (the
    # empty-loop-3 skip epilogue at 0x46f733).
    'empty': {**_SETS_BASE, 'flight': [], 'sort': [], 'back': []},
}
