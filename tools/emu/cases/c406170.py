"""Differential emu case for CAIGroup::Add (exe 0x406170, ours CAIGroup.cpp
Add).

Sorted-insert of a characterId into the group's m_memberList:

    exe 0x406170:  mov eax,[0x8cf6dc]            ; chitin
           0x40617f:  mov ecx,[eax+0x1c54]         ; chitin -> game
           0x406186:  call 0x5af4e0                ; GetCharacterPortraitNum(id)
           0x40618b:  mov dword ptr [edi+2],1      ; m_groupChanged = TRUE
           0x406194:  cmp bp,-1 / jne 0x4061aa     ; no portrait -> plain append
           0x40619e:  call 0x7fbe4e                ; CPtrList::AddTail(id); ret 4
           0x4061aa:  mov esi,[edi+0xa]            ; walk from m_pNodeHead
           0x4061c1:  mov eax,[esi+8]              ; node data = member id
           0x4061c4:  mov esi,[esi]                ; advance (GetNext)
           0x4061c7:  call 0x5af4e0                ; portrait(memberId)
           0x4061cc:  cmp ax,0xffff / je 0x4061f1  ; member not a portrait -> insert
           0x4061d5:  cmp ax,bp / jg 0x4061f1      ; member sorts after -> insert
           0x4061e5:  call 0x7fbe4e                ; walk exhausted -> AddTail
           0x4061fa:  call 0x7fb367                ; InsertBefore(pos=ebx, id); ret 8

Ours (CAIGroup.cpp Add) is the same shape: portrait lookup through
g_pBaldurChitin->GetObjectGame(), m_groupChanged = TRUE, -1 -> AddTail,
GetHeadPosition/GetAt/GetNext walk with InsertBefore(pos, ...) on
memberPortraitNum == -1 || > portraitNum, else AddTail.

Fixtures.  CAIGroup compiles under pack(2) on both images with
m_memberList at +0x06 (ours: static_assert in CAIGroup.h) and
m_groupChanged at +0x02 (exe stores a dword 1 at [edi+2], ours a BOOL at
the same offset; the planted blob is zero outside the byte, so the store
widths converge on the same final bytes).  The CList lands at identical
absolute offsets: head +0xa, tail +0xe, count +0x12, m_pNodeFree +0x16;
nodes are {+0 pNext, +4 pPrev, +8 data} on both images (ours
compat/mfc_list.h pins the MFC afxcoll.h layout).  Member nodes are
planted with REAL backlinks (node[i].pPrev = node[i-1]): both InsertBefore
bodies read pos->pPrev to find the predecessor, so a mid-list insert is
only honest with the reverse chain present.

The list mutation runs FOR REAL on both sides.  The exe side is the
statically-linked MFC (not import thunks, c406250's CPtrList::Find
precedent): AddTail 0x7fbe4e and InsertBefore 0x7fb367 both delegate node
allocation to NewNode 0x7fb2c1, which pops m_pNodeFree (list+0x10) and
only falls to the CPlex allocator (0x7fb7a8, reading m_nBlockSize at
+0x1e) when the free list is empty.  One free node is planted (its pNext,
reused as the free-link, is 0), so the exe never allocates; ours' inline
shim AddTail/InsertBefore always `new CNode`, and ours' operator new
(??2@YAPAXI@Z, ours-only stub, inline_ok) is pinned to return the SAME
planted free-node address.  The returned POSITION (the new node) therefore
compares equal, and both sides perform their genuine linking writes
(pNext/pPrev/data, head/tail/count updates) on the same node address.
m_pBlocks/m_nBlockSize stay zero and are never read on the free-list path.

Node-field write ORDER differs by construction -- exe NewNode writes
pNext/pPrev from args and zeroes data before the caller stores the value;
ours' CNode ctor writes data(pNext/pPrev null) first -- so a set may land
on EQUAL(state) rather than full EQUAL; the final state must match either
way.

Stubs.  CInfGame::GetCharacterPortraitNum both sides (exe 0x5af4e0, ours
map ?GetCharacterPortraitNum@CInfGame@@QAEFH@Z) with a per-set rets PLAN
in call order: the new id's portrait first, then one ret per member the
walk visits (the plan builder stops at the first -1 / greater portrait,
mirroring both walks).  -1 is planted as 0x0000ffff (exe compares ax
only, ours' SHORT truncates the same low word, c406250).  The stub's raw
`this` (game pointer) is compared unmasked on purpose (pad drift must
DIFF loudly).  The characterId argument arrives through a 'val' arg cell
(c4052d0 plumbing).  Member ids are small scalar passthrough payloads
(never dereferenced by either side -- the exe pushes [node+8] straight
into the portrait call).

The game seam is c408660/c4091b0/c406250's: chitin cell (exe 0x8cf6dc /
ours map ?g_pBaldurChitin@@3PAVCBaldurChitin@@A), game pointer planted at
chitin + m_pObjectGame (exe inline 0x1c54 / ours live PDB offset), ours'
pointer padded by the live m_familiars delta (0 here -- the walk reloads
chitin->game every iteration, 0x4061b3/0x4061b9, exactly like
IsPartyLeader).

Sets: empty list with a not-a-portrait new id (immediate AddTail into an
empty list), empty list with a portrait (walk entered, head null ->
AddTail), one member with a not-a-portrait new id (append after an
existing tail), insert before the head via the -1 member short-circuit,
insert before the head via the greater-portrait arm, mid-list insert with
a real pPrev chain (greater arm, second member), mid-list insert via the
-1 arm, a full-walk append that pins the STRICT greater compare (2 > 2
must not insert), and a three-member walk that must stop at the second
member's -1 and leave the third untouched.

Expected verdict: EQUAL per set (EQUAL(state) acceptable on the node
write-order difference above) -- return POSITION, stub call sequence, and
the linked-list final state in the this blob.

Undriven, by design: InsertBefore's pos==NULL AddHead arm (exe 0x7fb373
-> 0x7fb319; the walk guarantees a non-null position) and the exe's plex
allocation branch (free list planted).

Precedents: c406250 (CAIGroup seams + static-MFC discovery), c4052d0
('val' arg cell), c4091b0 (??2 operator-new stub + per-set rets plan),
c408660 (CAIGroup list planting + game seam).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::Add',
    'short': 'CAIGroup::Add',
    'exe': 0x406170,
    # two CAIGroup::Add overloads exist; the LONG one returns POSITION
    'ours': ('map', '?Add@CAIGroup@@QAEPAU__POSITION@@H@Z'),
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
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    # 'new' = characterId argument (any id; its portrait is stubbed to 'bp')
    'empty-tail':     {'ids': [],         'ports': [],         'bp': -1, 'new': 0x71},
    'empty-walk':     {'ids': [],         'ports': [],         'bp': 2,  'new': 0x72},
    'notport-tail':   {'ids': [3],        'ports': [3],        'bp': -1, 'new': 0x73},
    'first-miss':     {'ids': [3],        'ports': [-1],       'bp': 2,  'new': 0x74},
    'first-greater':  {'ids': [3],        'ports': [5],        'bp': 2,  'new': 0x75},
    'second-greater': {'ids': [3, 9],     'ports': [1, 5],     'bp': 2,  'new': 0x76},
    'second-miss':    {'ids': [3, 9],     'ports': [1, -1],    'bp': 2,  'new': 0x77},
    'tail-lesser':    {'ids': [3, 9],     'ports': [1, 2],     'bp': 2,  'new': 0x78},
    'mid3-miss':      {'ids': [3, 9, 11], 'ports': [3, -1, 3], 'bp': 4,  'new': 0x79},
}

# exe CAIGroup m_memberList fields (list at packed +0x06); ours resolves
# live and lands on the same values (CAIGroup.h static_asserts).
EXE_LIST = 0x06
EXE_HEAD = 0x0A
EXE_TAIL = 0x0E
EXE_COUNT = 0x12
EXE_FREE = 0x16           # m_pNodeFree -- planted, popped by NewNode
EXE_GAME_IN_CHITIN = 0x1C54
EXE_GCPN = 0x5AF4E0       # CInfGame::GetCharacterPortraitNum
EXE_ADDTAIL = 0x7FBE4E    # statically-linked MFC CPtrList::AddTail
EXE_INSERTBEFORE = 0x7FB367
EXE_NEWNODE = 0x7FB2C1    # free-list pop / CPlex alloc


def _plan(inp):
    """GetCharacterPortraitNum rets in call order: the new id's portrait,
    then one per member visited (both walks stop at the first -1 or
    greater portrait)."""
    bp = inp['bp']
    plan = [bp]
    if bp != -1:
        for p in inp['ports']:
            plan.append(p)
            if p == -1 or p > bp:
                break
    return [0xFFFF if v == -1 else v for v in plan]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    free = blk_alloc(12)                  # the single free-list node
    nodes = [blk_alloc(12) for _ in ids]
    idc = blk_alloc(4)
    game = blk_alloc(0x4000)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('characterId', idc, 4, 'val')])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c406250 precedent).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        list_off = (layout.our_offsets(pdb, 'CAIGroup')
                    ['m_memberList'][0])
        head, tail = list_off + 4, list_off + 8
        count, freehead = list_off + 0xC, list_off + 0x10
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        fam_pad = 0  # ours' game pointer keeps its natural frame; the
                     # portrait stub's raw `this` still matches because
                     # ours' CInfGame m_familiars sits at the exe's 0x38c4
                     # (CInfGame.h /* 38C4 */) and this function never
                     # touches the game struct beyond the stub call.
    else:
        head, tail = EXE_HEAD, EXE_TAIL
        count, freehead = EXE_COUNT, EXE_FREE
        game_in_chitin = EXE_GAME_IN_CHITIN
        fam_pad = 0

    # characterId arg cell ('val' plumbing, c4052d0).
    m.uc.mem_write(idc, struct.pack('<i', inp['new']))

    # Member list: nodes {+0 next, +4 prev, +8 id} with REAL backlinks
    # (both InsertBefore bodies read pos->pPrev).  Head/tail/count plus
    # the planted free node; m_pBlocks/m_nBlockSize stay zero (never read
    # while m_pNodeFree is non-null).
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        prev = nodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], prev,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(free, struct.pack('<III', 0, 0, 0))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + tail, struct.pack('<I', nodes[-1] if nodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(ids)))
    m.uc.mem_write(this + freehead, struct.pack('<I', free))

    # Game seam (c408660/c4091b0/c406250): chitin cell -> chitin -> game.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + fam_pad))

    # CInfGame::GetCharacterPortraitNum, stubbed both sides with the
    # per-set rets plan (raw `this` compared unmasked).
    gcpn = {'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
            'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [None, None]}
    gcpn['default'] = {'ret': 0}
    gcpn['rets'] = _plan(inp)
    m.add_stub(gcpn)

    # ours-only operator new: pinned to hand back the same node the exe
    # pops from the planted free list (single-side stubs are inline_ok).
    if side == 'ours':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newobj_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [free]})

    return m
