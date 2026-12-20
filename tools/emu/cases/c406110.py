"""Emulation case for exe CAIGroup::Add(CGameSprite*) 0x406110.

Files a party sprite into m_memberList (the CPtrList at this+6), ordered
by portrait number.  Listing (tmp/task-146d/406110.txt):

- reads [edi+0x5586] (CGameSprite::m_groupPosition, edi = arg 1); when
  nonzero: `mov dword ptr [esi+2],1` (m_groupChanged, stored twice --
  before and after the removal), `push eax; lea ecx,[esi+6]; call
  0x7FB3E3` 0x40613B (CPtrList::RemoveAt with the stale POSITION --
  ours names the same helper out of line: CAIGroup::Remove, src
  CAIGroup.cpp:995 "NOTE: Uninline", calls m_memberList.RemoveAt), then
  `[edi+0x5586] = 0` 0x40614A.
- then `mov eax,[edi+0x5C]` (m_id), tail-region call to the other
  overload Add(LONG) 0x406170 and stores its returned POSITION back
  into [edi+0x5586] 0x406158.
- Add(LONG) 0x406170: `mov eax,[0x8CF6DC]; mov ecx,[eax+0x1C54]` (the
  chitin -> pObjectGame deref, real on both sides here), pushes the id
  and calls CInfGame::GetCharacterPortraitNum 0x5AF4E0 (SHORT in AX),
  stores m_groupChanged, and:
  * portrait -1 (`cmp bp,-1`): `lea ecx,[edi+6]; call CPtrList::AddTail
    0x7FBE4E` 0x40619E and returns its POSITION;
  * else walks the node chain at [edi+0xA] (ebx = current node, data at
    [node+8]): per member another GetCharacterPortraitNum call, and
    `cmp ax,0xFFFF; je` / `cmp ax,bp; jg` to CPtrList::InsertBefore
    0x7FB367 with (position=ebx, id) 0x4061F1; a walked-off end
    (`test esi,esi` fails at 0x4061D7) falls to AddTail 0x4061DD.

Conventions:
1.  Portrait seam: CInfGame::GetCharacterPortraitNum stubbed at each
    side's own address with the same name, receiver (the game pointer)
    arg-masked -- the compared id pins that each side asks about its
    own list's ids; the scripted SHORT rets pin the branch taken.
2.  AddTail seam: stubbed code-patched at each side's own address (exe
    0x7FBE4E, ours' out-of-line mfc_list.cpp CPtrList::AddTail) with
    receiver and id compared unmasked -- node allocation/linkage lives
    inside the seam on both sides (see case 0x46A360 convention 2).
3.  RemoveAt seam: only the exe has a call (0x7FB3E3); ours inlines the
    four-store unlink inside CAIGroup::Remove.  The exe stub is marked
    inline_ok (drops from the calls lane) and carries the stock
    'remove_at' action -- machine.py models the MFC CList::RemoveAt
    body (head/tail fixups + neighbour cross-link + m_nCount--) so both
    sides perform identical recorded stores against the planted list.
    Ours' inline body then frees the node through real MSVCRT sized
    delete (map ??3@YAXPAXI@Z) -> ucrt free -> the unmapped HeapFree
    import; a single-side ours no-op stub (inline_ok) stands in for it
    -- the free stays unrecorded on both sides, per the stock action.
4.  Sprite blob planted at BOTH sides' offsets (0x5586 slot, 0x5C id --
    ours' CGameSprite keeps the exe offsets, live PDB offsets asserted
    in c405A10); reads/writes of the blob sit in unshared scratch, so
    the slot store is proven behaviorally: RemoveAt fires on the stale
    slot's value, AddTail's compared id equals the sprite's m_id, and
    the walk reads the planted member chain.
5.  m_groupChanged: exe stores a dword at this+2, ours a byte; the
    this-block is zero-seeded so both end with 01 00 00 00.

Cut: the insert-before arm (a member whose portrait is -1 or greater
than the target's) fires exe CPtrList::InsertBefore 0x7FB367, which
allocates its node from the MFC Plex free-list (m_pBlocks/m_pNodeFree),
while ours inlines a per-node `new CNode` -- the documented per-node vs
Plex representation difference (compat/mfc_list.h).  No stock action
models that allocation, so the sets keep the walk on its exhaust path
(both member portraits <= the target's, none -1) and the insert seam
stays symmetric and unburned; not a behaviour difference, a fixture
gap -- same shape as case 0x40F960's cut copy set.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/task-146d/406110.txt)
EXE_LIST = 0x6          # m_memberList receiver (CPtrList this)
EXE_HEAD = 0xA          # m_memberList.m_pNodeHead
EXE_COUNT = 0x12        # m_memberList.m_nCount
EXE_SPRITE_SLOT = 0x5586  # CGameSprite::m_groupPosition
EXE_SPRITE_ID = 0x5C    # CGameObject::m_id
EXE_CHITIN_GAME = 0x1C54

CASE = {
    'name': 'CAIGroup::Add(CGameSprite*)',
    'short': 'Add files a sprite: stale-position removal then '
             'portrait-ordered append',
    'exe': 0x406110,
    'ours': ('map', '?Add@CAIGroup@@QAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'pt_orig': 0x5AF4E0,
        'pt_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ra_orig': 0x7FB3E3,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    spr = blk_alloc(0x5590)     # spans slot 0x5586 and id 0x5C
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref both sides)
    game = blk_alloc(0x10)      # portrait receiver, arg-masked
    pos = blk_alloc(0xC)        # the stale node (POSITION payload)
    members = [blk_alloc(0xC) for _ in range(inp['nmembers'])]
    barg = blk_alloc(4)         # pSprite (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('spr', barg, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_pNodeHead'))
        cnt_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_nCount'))
        slot_rel = layout.our_offsets(pdb, 'CGameSprite')['m_groupPosition'][0]
        id_rel = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        head_rel, cnt_rel = EXE_HEAD, EXE_COUNT
        slot_rel, id_rel = EXE_SPRITE_SLOT, EXE_SPRITE_ID
        ch_game = EXE_CHITIN_GAME

    # member chain: pNext +0, pPrev +4, data +8 (MFC CNode, both sides)
    mids = [0x1000 + i * 0x11 for i in range(len(members))]
    for i, node in enumerate(members):
        nxt = members[i + 1] if i + 1 < len(members) else 0
        prv = members[i - 1] if i else 0
        m.uc.mem_write(node, pack('<III', nxt, prv, mids[i]))

    # list state: stale set holds the sprite's planted node; walk sets
    # hold the member chain; append set is empty
    if inp['stale']:
        m.uc.mem_write(pos, pack('<III', 0, 0, 0x2AA))
        head = tail = pos
        cnt = 1
    elif members:
        head, tail, cnt = members[0], members[-1], len(members)
    else:
        head = tail = cnt = 0
    m.uc.mem_write(this + head_rel, pack('<I', head))
    m.uc.mem_write(this + head_rel + 4, pack('<I', tail))
    m.uc.mem_write(this + cnt_rel, pack('<I', cnt))

    # chitin -> game chain; both sides deref it for real before the
    # portrait call
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game))

    # sprite: POSITION slot and member id at both sides' offsets
    # (reads are not compared, waiver 4)
    slot = pos if inp['stale'] else 0
    m.uc.mem_write(spr + EXE_SPRITE_SLOT, pack('<I', slot))
    m.uc.mem_write(spr + slot_rel, pack('<I', slot))
    m.uc.mem_write(spr + EXE_SPRITE_ID, pack('<I', inp['id']))
    m.uc.mem_write(spr + id_rel, pack('<I', inp['id']))
    m.uc.mem_write(barg, pack('<I', spr))

    # CInfGame::GetCharacterPortraitNum: scripted SHORTs, target's first
    # (call 1), then one per walked member.  A late script slot would
    # return 0xFFFF (= insert path) and trip the cut arm visibly.
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['pt_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': 0xFFFF, 'rets': list(inp['rets'])}})

    # CPtrList::AddTail: symmetric seam, receiver + id compared
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0x5030}})
    if inp['stale']:
        # exe-only RemoveAt: inline_ok (ours inlines the body), stock
        # 'remove_at' performs the unlink + count-- against ECX's list
        m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                    'addr': addrs['ra_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'arg_masks': [None, None],
                    'action': 'remove_at'})
    if side == 'ours':
        # ours' inline RemoveAt then frees the 0xC node through real
        # MSVCRT sized delete -> ucrt free -> the (unmapped) HeapFree
        # import; the exe seam keeps the node free unrecorded, so
        # ours' delete is a single-side no-op stub (inline_ok drops
        # its record from the calls lane)
        m.add_stub({'name': 'operator delete(void*,size_t)', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


B = dict(id=0x1B4, nmembers=0, stale=False, rets=[0xFFFF])

SETS = {
    # empty list, portrait -1: straight AddTail, POSITION stored back
    'append-empty': dict(B),
    # sprite's POSITION still points into the list: inline Remove runs
    # (m_groupChanged twice, unlink of the one node, count 1 -> 0),
    # then the append
    'stale-remove': dict(B, stale=True),
    # two members both sort after the target (3 < 5, 4 < 5): the walk
    # advances twice and exhausts into AddTail
    'walk-exhaust': dict(B, nmembers=2, rets=[5, 3, 4]),
    # equality edge of the `jg`: member portrait == target walks past
    'walk-single-eq': dict(B, nmembers=1, rets=[2, 2]),
}
