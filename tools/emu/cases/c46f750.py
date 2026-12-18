"""CGameArea::CompressTime (0x46F750) vs ours.

Walks m_lVertSortFlight / m_lVertSort / m_lVertSortBack back-to-front
(GetTailPosition/GetPrev). Exe reads each list's tail pointer at
list+8 (m_pNodeTail: 0x46f768 mov ebx,[esi+0x9d2] flight 0x9CA+8,
0x46f7f0 mov ebx,[esi+0x99a] sort 0x992+8, back 0x9b6 = 0x9AE+8),
advances via node->pPrev at node+4 (0x46f800 mov ebx,[ebx+4]) and
reads the object id at node+8 (0x46f803 mov edi,[eax+8]) -- the shared
VC6-MFC CNode {pNext+0, pPrev+4, data+8} layout of compat/mfc_list.h,
so one node chain seeds both sides. List tails are seeded per side at
each image's own list offsets (exe literals from the listing, ours read
live via layout.our_offsets).

Per node: GetDeny(iObject, THREAD_ASYNCH, &pObject, INFINITE)
(0x46f81d call 0x599c70) retrying ONLY on SHARED (exe 0x46f792 /
0x46f827 cmp al,[0x851870]==4 je retry; SUCCESS [0x85186c]==0 enters
the body at 0x46f837, every other code advances with NO body and NO
ReleaseDeny). On SUCCESS the CompressTime call is gated by an inlined
InControl (exe: [g_pChitin+0x96e] == 0 -> unconditional call, else
[g_pChitin+0x104c] == [pObject+0x62]; ours calls the real
CGameObject::InControl over the fake chitin blob), then ReleaseDeny
(0x59a010) regardless of the gate.

The InControl offsets line up across images: ours CChitin::cNetwork +
CNetwork::m_nServiceProvider / m_idLocalPlayer are read live; the exe
literals 0x96e / 0x104c come from the listing; CGameObject
m_remotePlayerID 0x62 likewise. CompressTime is dispatched virtually
through pObject's vtable slot +0x2C on both sides (exe 0x46f85e
call [eax+0x2c]; ours' CGameObject::CompressTime is slot /* 002C */),
so the fake vtable seeds only that slot with the per-side stub address.

No NULL-pObject set: the exe NULL-derefs pObject on a SUCCESS without
a store (0x46f85a calls through [eax]); UB is not reproduced.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::CompressTime',
    'short': 'c46f750',
    'exe': 0x46F750,
    'ours': 'CGameArea::CompressTime',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA00,  # covers m_pGame 0x234 and the sort lists 0x992..0x9E6
    'members': [],
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'compress_orig': 0x4C7C50,
        'compress_ours': ('map', '?CompressTime@CGameObject@@UAEEI@Z'),
    },
    'returns': 'void',
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'mpgame': 0x234,    # 0x46f780 mov ecx,[esi+0x234] (CGameArea::m_pGame)
    'flt': 0x9CA,       # m_lVertSortFlight (tail +8 loaded at 0x46f768)
    'srt': 0x992,       # m_lVertSort (tail +8 loaded at 0x46f7f0)
    'bck': 0x9AE,       # m_lVertSortBack (tail +8 loaded at 0x46f885 region)
    'servprov': 0x96E,  # g_pChitin-relative: 0x46f83c mov ecx,[eax+0x96e]
    'lpid': 0x104C,     # 0x46f84d mov edx,[eax+0x104c]
    'rpid': 0x62,       # pObject-relative: 0x46f854 cmp edx,[ecx+0x62]
}

_SETS_BASE = {
    'flight': [201, 202],
    'sort': [101],
    'back': [301],
    'servprov': 0,
    'local': 0x1111,
    'remote': 0x2222,
    'rets': None,
    'delta': 61000,
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        go = layout.our_offsets(pdb, 'CGameObject')
        off = {
            'mpgame': ga['m_pGame'][0],
            'flt': ga['m_lVertSortFlight'][0],
            'srt': ga['m_lVertSort'][0],
            'bck': ga['m_lVertSortBack'][0],
            'servprov': layout.nested_offset(pdb, 'CChitin',
                                             ('cNetwork', 'm_nServiceProvider')),
            'lpid': layout.nested_offset(pdb, 'CChitin',
                                         ('cNetwork', 'm_idLocalPlayer')),
            'rpid': go['m_remotePlayerID'][0],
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
    # equal: this, fake CInfGame, fake CChitin, fake CGameObject, vtable,
    # then the two flight nodes, one sort node, one back node.
    this = blk_alloc(0xA00)
    game = blk_alloc(0x3740)    # fake CInfGame; receiver is game+0x372C
    chitin = blk_alloc(0x1100)  # fake CChitin (cNetwork fields live-seeded)
    pobj = blk_alloc(0x80)      # fake CGameObject: vptr + m_remotePlayerID
    vtbl = blk_alloc(0x30)      # slot +0x2C -> CompressTime
    nfa = blk_alloc(0x10)
    nfb = blk_alloc(0x10)
    ns = blk_alloc(0x10)
    nbk = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xA00,
                [('delta', blk_alloc(4), 4, 'val')])
    m.set_this(off['mpgame'], pack('<I', game))

    # Fake chitin: CNetwork::m_nServiceProvider / m_idLocalPlayer.
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['servprov'], pack('<I', inp['servprov']))
    m.uc.mem_write(chitin + off['lpid'], pack('<I', inp['local']))

    # Fake game object: vtable slot +0x2C = CompressTime, remote id.
    m.uc.mem_write(vtbl + 0x2C, pack('<I', addrs['compress_' + side]))
    m.uc.mem_write(pobj, pack('<I', vtbl))
    m.uc.mem_write(pobj + off['rpid'], pack('<I', inp['remote']))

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
    # it with mov cl,[const] leaving stale ECX upper bits (ours 0052a70d
    # mov cl,byte ptr [0xc58a9f] after mov ecx,[m_pGame]), the exe clears
    # EAX first (xor eax,eax; mov al,[0x851873] at 0x46f80f/0x46f812). The
    # byte itself is the compiled-in constant THREAD_ASYNCH=0 on both
    # sides (exe [0x851873]=0, ours CGameObjectArray.cpp:32), so masking
    # the dword hides no semantic difference.
    gd = {
        'name': 'CGameObjectArray::GetDeny', 'kind': 'func',
        'addr': addrs['getdeny_' + side], 'conv': 'thiscall', 'nargs': 4,
        'pop': 0x10, 'arg_masks': [None, None, 0, 0, 0],
        'default': {'ret': 0}, 'rets_writes': [wcall] * ncalls,
    }
    if inp['rets'] is not None:
        # Scripted retry: one node, len(rets) calls; only the last (SUCCESS)
        # call stores pObject.
        assert ncalls == 1 and len(inp['rets']) >= 2, inp
        gd['rets'] = list(inp['rets'])
        gd['rets_writes'] = [[] for _ in inp['rets']]
        gd['rets_writes'][-1] = wcall
    m.add_stub(gd)

    m.add_stub({
        'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'func',
        'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
        'nargs': 3, 'pop': 0xC, 'arg_masks': [None, None, 0, 0],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameObject::CompressTime', 'kind': 'func',
        'addr': addrs['compress_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
        'default': {'ret': 0},
    })
    return m


SETS = {
    # servprov == 0 (SERV_PROV_NULL) -> InControl TRUE -> all four nodes
    # call CompressTime and ReleaseDeny (flight tail 202 first, then 201,
    # then sort 101, then back 301).
    'happy': dict(_SETS_BASE),
    # servprov != 0, m_remotePlayerID != m_idLocalPlayer -> gate FALSE:
    # ReleaseDeny still called, CompressTime not.
    'incontrol-false': {**_SETS_BASE, 'servprov': 3},
    # servprov != 0 but the ids match -> gate TRUE -> CompressTime called.
    'incontrol-match': {**_SETS_BASE, 'servprov': 3, 'remote': 0x1111},
    # One flight node: GetDeny returns SHARED once then SUCCESS -> one
    # retry, then body. Exe retry condition is SHARED only (0x46f792).
    'shared-retry': {**_SETS_BASE, 'flight': [100], 'sort': [], 'back': [],
                     'rets': [4, 0]},
    # GetDeny returns DENIED (5) then SUCCESS: exe advances with NO body
    # and NO ReleaseDeny (0x46f79a jne skips the SUCCESS arm). Pre-fix
    # ours retried on DENIED too and then ran the body -- the finding set.
    'denied-advance': {**_SETS_BASE, 'flight': [100], 'sort': [], 'back': [],
                       'rets': [5, 0]},
    # All three lists empty -> zero calls at all.
    'empty': {**_SETS_BASE, 'flight': [], 'sort': [], 'back': []},
}
