"""0x517210 CMoveList::CheckLoad(CGameArea* pArea).

Exe decode (thiscall, ret 4; ebx=this, ebp=[esp+0x18]=pArea after
sub esp,0xC / push ebx / push ebp):
  0x517219  resref dwords [ebp+0x1F0]/[ebp+0x1F4] -> scratch [esp+0x10]/[esp+0x14]
  0x517228  edi = [ebx+4] (CTypedPtrList head); pos slot [esp+0x1C] = edi
  walk: esi = [node+8] (entry data); 0x517249 cmp [esi+4],dword1 /
        0x517258 cmp [esi+8],dword2 (CResRef::operator== inlined as two
        dword compares; ours calls pure ??8CResRef); 0x51724C edi = [node]
        (pos advance BEFORE the body)
  match arm 0x517261: mov ecx,[0x8CF6DC] (g_pBaldurChitin);
        mov eax,[ecx+0x1C54] (GetObjectGame inlined);
        mov cl,[0x851873] (THREAD_ASYNCH byte const = 0);
        push -1; lea edx,[esp+0x14] (&pSprite out-slot); push edx;
        mov edx,[esi] (m_nSpriteId); push ecx; push edx;
        lea ecx,[eax+0x372C] (GetObjectArray inlined as lea -- ours calls
        the real getter, body `lea eax,[ecx+0x372C]; ret` at 0x639290,
        the same token); call 0x599C70 CGameObjectArray::GetDeny
        (thiscall, 4 stack args, callee-pops 0x10)
  0x51728B retry while al==[0x851870] (SHARED=4) or al==[0x851871]
        (DENIED=5); 0x51729B proceed only when al==[0x85186C] (SUCCESS=0),
        else 0x5172EC skips the arms
  arms: call 0x766380 CGameSprite::MoveOntoArea(receiver = the
        uninitialized pSprite out-slot, pArea, &pt=[entry+0xC],
        m_nFacing=[entry+0x14], pop 0xC); call 0x59A010
        CGameObjectArray::ReleaseDeny(-1, THREAD_ASYNCH, [entry+0],
        pop 0xC); 0x5172DC mov edx,[esp+0x1C] (the CURRENT node's
        position); push edx; mov ecx,ebx; call 0x7FB3E3 -- MFC
        CPtrList::RemoveAt helper: the matched entry is CONSUMED by a
        successful move (head/tail member fixups + neighbour cross-links
        + m_nCount-- + free of the 0xC-byte node).

FINDING (fixed in src/CMoveList.cpp, commit ed8f6b51c): ours walked the
list, moved the sprite and released the deny but never removed the matched
entry -- the exe unlinks it at 0x5172DC -> 0x7FB3E3.  Ours now calls
CTypedPtrList::RemoveAt(cur), which MSVC inlines as the same unlink
(0x6a86xx: head/tail fixups against the list at this+4/+8, neighbour
cross-links, `dec [this+0xC]`, operator delete(node)) -- the exe's free and
ours' operator delete stay unrecorded on both sides, so the state lanes
compare on the list/node stores alone.

Fixture: node 0xC {pNext +0, pPrev +4, data +8}; entry 0x20 {m_nSpriteId
+0, m_areaResRef +4 (8 bytes), m_ptDestination +0xC, m_nFacing byte
+0x14}; CGameArea m_resRef at +0x1F0; CMoveList this 0x10 (head +4, tail
+8, m_nCount +0xC).  g_pBaldurChitin seeded per side (exe literal
0x8CF6DC / ours map symbol); [chitin + m_pObjectGame] = game (exe 0x1C54 /
ours layout).  The GetObjectGame/GetObjectArray chain runs REAL on ours
and is inlined in the exe, so no stub for either.  Stubs: GetDeny
(scripted rets drive the retry/success/nonsuccess arms; the &pSprite
out-slot arg is masked -- stubbed GetDeny never writes it and the two
images have unrelated scratch), MoveOntoArea (receiver = that same
uninitialized out-slot, masked), ReleaseDeny (all compared), and the exe
0x7FB3E3 helper as a machine 'remove_at' action stub (exe-only,
inline_ok) whose recorded stores match ours' inlined unlink store for
store; ours' inline `operator delete(void*, uint)` call is a single-side
inline_ok stub.
"""

from pathlib import Path
import struct

CASE = {
    'name': 'CMoveList::CheckLoad',
    'short': 'cmovelist-checkload',
    'exe': 0x517210,
    'ours': '?CheckLoad@CMoveList@@QAEXPAVCGameArea@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'moveonto_orig': 0x766380,
        'moveonto_ours': ('map', '?MoveOntoArea@CGameSprite@@QAEXPAVCGameArea@@ABVCPoint@@F@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'removeat_orig': 0x7FB3E3,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

# exe-frozen constants (iwd2.exe image)
EXE_G_PBALDURCHITIN = 0x8CF6DC
EXE_CHITIN_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (inlined)
EXE_AREA_RESREF = 0x1F0           # CGameArea::m_resRef
RESREF_MATCH = b'AR0001\x00\x00'  # equals the area's resref
RESREF_OTHER = b'AR9999\x00\x00'  # never matches

EXE_SUCCESS = 0
EXE_SHARED = 4
EXE_DENIED = 5


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)         # CMoveList: vtbl/head/tail/m_nCount
    area = blk_alloc(0x1F8)        # spans m_resRef +0x1F0
    chitin = blk_alloc(0x1C60)     # spans m_pObjectGame +0x1C54
    game = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pArea', area, 4, 'ref')])

    # doubly-linked CPtrList of nodes over CMoveListEntry payloads
    nodes, entries = [], []
    for i, nd in enumerate(inp['nodes']):
        rref = RESREF_MATCH if nd['match'] else RESREF_OTHER
        body = (struct.pack('<I', 0x1231 + i) + rref
                + struct.pack('<ii', 0x1111, 0x2222)
                + bytes([3]) + b'\x00' * 7)
        e = blk_alloc(0x20)
        m.uc.mem_write(e, body)
        entries.append(e)
        node = blk_alloc(0xC)
        nodes.append(node)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, entries[i]))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.uc.mem_write(this, struct.pack('<IIII', 0, head, tail, len(nodes)))

    m.uc.mem_write(area + EXE_AREA_RESREF, RESREF_MATCH)

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        gchitin = addrs['gchitin_ours']
        # ours inlines compat CTypedPtrList::RemoveAt and then calls the
        # sized scalar operator delete -- stub it (single side, inline_ok;
        # the exe's free runs inside the remove_at action stub)
        m.add_stub({'name': 'op_delete_sized', 'kind': 'code',
                    'addr': addrs['opdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        game_off = EXE_CHITIN_GAME
        gchitin = addrs['gchitin_orig']
        # exe-only: the MFC RemoveAt helper as an action stub -- performs
        # the unlink with recorded stores exactly like ours' inline code
        m.add_stub({'name': 'CPtrListRemoveAt', 'kind': 'code',
                    'addr': addrs['removeat_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'remove_at',
                    'inline_ok': True})

    m.uc.mem_write(gchitin, chitin.to_bytes(4, 'little'))
    m.uc.mem_write(chitin + game_off, game.to_bytes(4, 'little'))

    getdeny = {'name': 'CGameObjectArrayGetDeny', 'kind': 'code',
               'addr': addrs['getdeny_ours' if side == 'ours' else 'getdeny_orig'],
               'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
               # &pSprite out-slot (stack arg k=1) masked: never written
               'arg_masks': [None, None, 0, None, None],
               'default': {'ret': EXE_SUCCESS}}
    if inp['deny']:
        getdeny['rets'] = list(inp['deny'])
    m.add_stub(getdeny)

    m.add_stub({'name': 'CGameSpriteMoveOntoArea', 'kind': 'code',
                'addr': addrs['moveonto_ours' if side == 'ours' else 'moveonto_orig'],
                'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                # receiver = the uninitialized pSprite out-slot: masked
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObjectArrayReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_ours' if side == 'ours' else 'releasedeny_orig'],
                'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    return m


def _s(*matches, deny=()):
    return {'nodes': [{'match': mm} for mm in matches], 'deny': list(deny)}


SETS = {
    # empty list: no walk, no calls, list state untouched
    's-empty': _s(deny=[]),
    # single match, DENIED -> SHARED -> SUCCESS: 3x GetDeny, both arms,
    # RemoveAt consumes the entry (list -> empty) -- the fix's control set
    's-match-retry-success': _s(True, deny=[EXE_DENIED, EXE_SHARED, EXE_SUCCESS]),
    # entry resref differs: walk advances, no calls, list state untouched
    's-nomatch': _s(False, deny=[]),
    # GetDeny returns a non-SHARED/DENIED/SUCCESS status: retry loop exits,
    # both arms skipped (exe jne 0x5172EC), entry NOT removed
    's-nonsuccess': _s(True, deny=[1]),
    # first entry mismatches, second matches: walk advance + non-head/tail
    # unlink path (tail fixup + prev cross-link), list keeps node 1
    's-two-nodes': _s(False, True, deny=[EXE_SUCCESS]),
}
