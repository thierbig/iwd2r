"""Differential emu case for CAIGroup::IsPartyLeader (exe 0x406250, ours
CAIGroup.cpp IsPartyLeader).

The function answers "is the head member a party portrait (or familiar)":

    exe 0x406250:  mov eax,[ecx+0x12]   ; m_memberList.m_nCount
                   test/je -> xor eax,eax; ret          (count==0: FALSE)
           0x40625c:  mov eax,[ecx+0xa]    ; m_pNodeHead
           0x40625f:  mov esi,[eax+8]      ; node data = member id (passthrough)
           0x406262/8: mov ecx,[[0x8cf6dc]+0x1c54]          ; chitin -> game
           0x40626f:  call 0x5af4e0        ; CInfGame::GetCharacterPortraitNum
           0x406274:  cmp ax,0xffff / je   ; SHORT == -1 -> not a portrait
           0x40627a:  mov eax,1; ret       ; portrait -> TRUE
           0x406290:  lea ecx,[eax+0x38c4] ; CInfGame m_familiars (CPtrList)
           0x406296:  call 0x7fb41a        ; CPtrList::Find(member, NULL)
           0x40629b-f: neg/sbb/neg          ; POSITION != NULL -> BOOL 1/0

Ours (CAIGroup.cpp:1039) is the same shape: GetCount()==0 early-out,
GetHead() passthrough, g_pBaldurChitin->GetObjectGame()->GetCharacterPortraitNum(),
m_familiars.Find(...) != NULL.  The exe reads the stored list value WITHOUT
dereferencing it (esi is pushed straight through as nCharacterId / search
value), so the planted member value is just a passthrough payload.

Fixtures.  CAIGroup compiles under pack(2) on both images with
m_memberList at +0x06 (ours: static_assert in CAIGroup.h), so the CPtrList
lands at identical offsets: head +0xa, tail +0xe, count +0x12; nodes are
{+0 pNext, +4 pPrev, +8 data} on both images (ours compat/mfc_list.h pins
the MFC afxcoll.h layout).  The list is planted directly in the `this`
blob at the same absolute offsets -- no field_map needed.  The game seam
is c408660/c4091b0's: chitin cell (exe 0x8cf6dc / ours map
?g_pBaldurChitin@@3PAVCBaldurChitin@@A), game pointer planted at chitin +
m_pObjectGame (exe inline 0x1c54 / ours live PDB offset), ours' pointer
padded so its m_familiars field lands on the exe's absolute 0x38c4 (the
pad is computed live from the build PDB and asserted 0 by the header's
own /* 38C4 */ annotation; if a layout change ever shifts it, the
GetCharacterPortraitNum stub's raw `this` arg goes out of sync and the
set DIFFs loudly instead of silently passing).

CPtrList::Find runs FOR REAL on both sides: the exe side is not an import
thunk but the statically-linked MFC body at 0x7fb41a (CPtrList_Find,
already cited as such in 464950/4A5EF0/4A6230/4AED10 evidence), and ours
is the inline compat CList::Find walk.  Both walk the planted familiars
chain (pNext-compare-data) and return the matching node address or NULL,
so the booleanization (exe neg/sbb/neg at 0x40629b-0x40629f vs ours
`!= NULL`) is compared on genuinely computed POSITION values, including a
second-node hit (the walk must not stop at the head) and a three-node
partial-prefix miss.

The only stub is CInfGame::GetCharacterPortraitNum, both sides (exe
0x5af4e0, ours map ?GetCharacterPortraitNum@CInfGame@@QAEFH@Z): it is
stubbed identically per set (eax 2 = portrait hit, 0x0000ffff = miss --
the exe compares only ax, ours' SHORT return truncates the same low
word).  Its raw `this` (the game pointer) is compared unmasked on
purpose: both sides must land on the same absolute game address.

Member ids: the planted head-node values are scratch-heap addresses
(preseeded 0x200 sprite blobs -- realistic passthrough payload, never
dereferenced by the function).  Sets: empty list (FALSE before any game
deref on both sides), portrait hit, familiar head hit, familiar miss,
two-member list (head is nodes[0] -- GetHead, not GetTail), familiar hit
in the second node, and a three-node walk that must compare every node
before missing.

Expected verdict: full EQUAL per set -- no measured writes at all (the
function is pure over the planted blob), so the comparison is return
value + stub call sequence (GetCharacterPortraitNum called iff the list
is nonempty, Find reached iff ax==0xffff) + the unchanged final state.

Undriven, by design: none beyond the stubbed portrait lookup (the
count==0 and Find paths are both driven).

Precedents: c408660 (CAIGroup list planting + game seam), c45ff40
(thiscall stubs with arg_masks), c42f750 (rets per-set contracts).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::IsPartyLeader',
    'short': 'CAIGroup::IsPartyLeader',
    'exe': 0x406250,
    'ours': 'CAIGroup::IsPartyLeader',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gcpn_orig': 0x5AF4E0,
        'gcpn_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u32',
}

SETS = {
    'empty':      {'ids': [],     'portrait': None,   'fam': None},
    'portrait':   {'ids': [5],    'portrait': 2,      'fam': None},
    'fam-hit':    {'ids': [7],    'portrait': 0xFFFF, 'fam': 'hit'},
    'fam-miss':   {'ids': [7],    'portrait': 0xFFFF, 'fam': 'miss'},
    'multi-head': {'ids': [5, 9], 'portrait': 2,      'fam': None},
    'fam-second': {'ids': [3],    'portrait': 0xFFFF, 'fam': 'second'},
    'fam-chain3': {'ids': [3],    'portrait': 0xFFFF, 'fam': 'chain3'},
}

# exe CAIGroup m_memberList.m_pNodeHead / .m_nCount (list at packed +0x06);
# ours resolves live and lands on the same values (CAIGroup.h static_assert).
EXE_HEAD = 0xA
EXE_COUNT = 0x12
EXE_FAMILIARS = 0x38C4    # CInfGame m_familiars (see docs/evidence/464950.md)
EXE_GAME_IN_CHITIN = 0x1C54
EXE_FIND = 0x7FB41A       # statically-linked MFC CPtrList::Find


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x4000)
    chitin = blk_alloc(0x2000)
    # familiars chain: one node for hit/miss, two for a second-node hit,
    # three for the full-walk miss.
    fam_specs = {
        'hit': 1, 'miss': 1, 'second': 2, 'chain3': 3,
    }
    fam_n = fam_specs.get(inp['fam'], 0)
    fam_nodes = [blk_alloc(12) for _ in range(fam_n)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c408660 precedent).  Both land
    # on the same numbers (CAIGroup.h static_assert, CInfGame.h /* 38C4 */).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        list_off = (layout.our_offsets(pdb, 'CAIGroup')
                    ['m_memberList'][0])
        head = list_off + 4
        count = list_off + 0xC
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        fam_off = (layout.our_offsets(pdb, 'CInfGame')
                   ['m_familiars'][0])
        # Pad ours' planted game pointer so m_familiars lands on the
        # exe's absolute 0x38c4 (game_pad pattern from c408660).
        fam_pad = EXE_FAMILIARS - fam_off
    else:
        head, count = EXE_HEAD, EXE_COUNT
        game_in_chitin = EXE_GAME_IN_CHITIN
        fam_off = EXE_FAMILIARS
        fam_pad = 0

    # Member payload values: scratch-heap sprite blobs (never deref'd,
    # passthrough only).  Fresh Machine bumps identically per side.
    member = m.preseed_heap(0x200, b'\x00' * 0x1FF, 0)
    other = m.preseed_heap(0x200, b'\x00' * 0x1FF, 0)

    # CAIGroup member list: nodes {+0 next, +4 prev, +8 id}, head ptr at
    # exe +0xa / ours m_memberList+4, count at exe +0x12 / ours
    # m_memberList+0xc.  Head is nodes[0] -- the set with two ids pins
    # GetHead (the SECOND id must not be read).
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         member & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(ids)))

    # m_familiars chain at game+0x38c4 (both sides after the pad).  Node
    # data is `member` for the hit positions, `other` elsewhere.
    fam_chain = fam_nodes + [0]
    hit_index = {'hit': 0, 'second': 1}.get(inp['fam'], None)
    for i, node in enumerate(fam_nodes):
        data = member if i == hit_index else other
        m.uc.mem_write(node, struct.pack('<III', fam_chain[i + 1], 0,
                                         data & 0xFFFFFFFF))
    if fam_nodes:
        m.uc.mem_write(game + fam_pad + fam_off,
                       struct.pack('<I', fam_nodes[0]))

    # Game seam (c408660/c4091b0): chitin cell -> chitin blob -> game.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + fam_pad))

    # CInfGame::GetCharacterPortraitNum, stubbed both sides.  Raw `this`
    # (the game pointer) compared unmasked: the pads must line up.
    # eax 2 = portrait hit, 0x0000ffff = miss (exe compares ax only;
    # ours' SHORT return truncates the same low word).
    gcpn = {'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
            'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [None, None]}
    gcpn['default'] = {'ret': 0}
    if ids:
        gcpn['rets'] = [inp['portrait']]
    m.add_stub(gcpn)

    return m
