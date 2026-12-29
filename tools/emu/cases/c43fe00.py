"""0x43FE00 CBounceList::Process(CGameSprite* pSprite).

    while (!IsEmpty()) {                      (count inlined at 0x43FE24)
        node = RemoveHead();                  (real CPtrList::RemoveHead)
        targetId = node->m_pProjectile->m_targetId;   (ebx, saved [esp+0x18]
                                                       at 0x43FE40)
        do {
            rc = g_pBaldurChitin->m_pObjectGame->m_cObjectArray.GetShare(
                    targetId, THREAD_ASYNCH, &pTarget, INFINITE);
        } while (rc == SHARED || rc == DENIED);       (0x43FE72/0x43FE7A
                                                       re-GetShare, same node)
        if (rc == SUCCESS) {
            if (node->m_levelDecrement > 0) {         (0x43FE96 jle)
                equipedEffectList.ModifyAllOfType(    (REAL both sides:
                    (WORD)node->m_effectId, -level, TRUE);   exe 0x4C0890 /
                timedEffectList.ModifyAllOfType(...);        ours rebuild)
                pSprite->field_562C = 1;              (0x43FEC8)
            }
            if (!node->m_decrementOnly) { fire path, see below }
                msg = new CMessageFireProjectile(      (opnew 0x7FC95B returns
                    projType, pTarget->GetId(),           the SAME msgblk both
                    pTarget->GetPos(),                    sides; ctor+AddMessage
                    DetermineHeight(pSprite),             stubs record all args)
                    sprId, sprId, 0);
                GetMessageHandler()->AddMessage(msg, FALSE);  (0x43FF43 -> 0x4F7500)
                pProjectile->Fire(pSprite->GetArea(), pSprite->GetId(),  (0x43FF89
                    pTarget->GetId(), pTarget->GetPos(),                  virtual
                    DetermineHeight(pSprite), 0);                         [vt+0x6C])
                node->m_pProjectile = NULL;         (0x43FF94)
            ReleaseShare(targetId, THREAD_ASYNCH, INFINITE);   (0x43FFC0 pushes
                                                                 the SAVED ebx)
        }
        delete node;                          (inline_ok noop stub, c519680)
    }
    RemoveAll();                              (real both sides, blocks=0)

Fix carried into ours' source: the exe loads m_targetId once per node
(0x43FE3A-0x43FE3D into ebx) and reuses that value for the GetShare retries
and the ReleaseShare call even though the fire path nulls node->m_pProjectile
at 0x43FF94 -- ours' source re-read node->m_pProjectile->m_targetId in the
ReleaseShare call, a NULL deref on the fire path; hoisted into a local
(emu-neutral for every set here: decrement-only nodes never null it).

Fixtures are hand-seeded MFC-shape lists (c519680 precedent: the real
CPtrList::RemoveHead/RemoveAll run on both sides and are the comparison):
12-byte nodes {pNext, pPrev, value} chained AddHead-order, head at this+4,
tail at this+8, count at this+0xC; m_pNodeFree/m_pBlocks stay NULL so
FreeNode only links nodes onto the free list and RemoveAll's DeletePlex(0)
is a no-op.  Entries are 16 bytes {level+0, effectId WORD +4, pProjectile
+8, decrementOnly +0xC}; each projectile is a 0x78 zero block with
m_targetId (exe +0x76, ours PDB-verified same) at +0x76.  The sprite is a
zero 0x5630 block: only field_562C (exe +0x562C, ours PDB-verified same) is
written.  GetShare's &pTarget out-param is a stack slot the stub writes
ptarget into (c505c00 pattern).

The chitin/game wiring uses the c42e630 placement: chitin/game live in
fixed mem_map'd regions outside the blk area (the 64KB blk cap cannot hold
sprite+chitin+game together; the sprite stays in blk so its state compare
is live).  GAME is stored at both sides' chitin m_pObjectGame offset; the
exe's inlined accessors compute chitin->m_pObjectGame->m_cObjectArray =
GAME+0x372C (lea at 0x43FE44) and ours' stub pins the same value (ours'
m_cObjectArray is at the identical +0x372C, static_assert
src/CInfGame.h:607), so the GetShare/ReleaseShare this pointer resolves to
the SAME address on both sides and the normalized args compare.
THREAD_ASYNCH is read from the image byte globals on the exe side and a
literal on ours; arg_masks 0xFF on that slot keeps both normalized to 0.

The fire arm (set7-fire, decrementOnly=0) is now exercised end to end
(0x43FEDD-0x43FF94).  The sprite, pTarget and projectiles get a fake vptr
pointing at a blk_alloc'd vtable whose slot 0x1C is each side's REAL
CGameObject::GetPos (exe 0x41E1E0 / ours 0x5CD730, both lea eax,[ecx+6];
ret) and slot 0x6C each side's Fire stub -- so the exe's virtual dispatches
at 0x43FF19/0x43FF71 (GetPos) and 0x43FF89 (Fire) run unstubbed vs stubbed
exactly as the real binary would.  vptrs and vtable live in the blk 'other'
region: positional stream only, never value-replayed, so the per-side
addresses don't diff.  pTarget IS dereferenced now (GetPos reads +6/+0xA;
GetId reads +0x5C inline on the exe side and through ours' tiny real
accessors).  opnew(0x24) returns the same msgblk address both sides
(BLK_PTR[0] resets per build), which is what makes the ctor receiver, the
ctor's RETURN (the exe pushes it as AddMessage's arg1 at 0x43FF34 -- ours
reloads the message from a stack slot) and every downstream arg compare
token-for-token.  Stubs record ctor (7 args, arg_masks 0xFFFF on the WORD
ptype -- the exe's mov bp,[proj+0x6E] at 0x43FF04 leaves a garbage high
word), AddMessage, DetermineHeight (2 calls per side) and Fire.

BUG FOUND HERE AND FIXED (src 17d6759ac): ours passed pSprite->GetPos()
as the ctor's projectileTarget (compiled 0x4CDE22-0x4CDE2E) where the exe
passes pTarget->GetPos() (0x43FF12-0x43FF20).  Pre-fix run: ctor arg3 =
blk+0x5656 (ptarget+6) exe-side vs blk+0x26 (sprite+6) ours-side, all
other recorded args equal; post-fix 7/7 EQUAL(state) including the
positional write stream.  Honest ceiling note: the CMessage object the
ctor would fill is the stub's ret only (the ctor body never runs), and
Fire/AddMessage bodies are stubs -- this case compares the CALL/ARG/ORDER
lane of the fire arm, not their effects.

Returns 'void' -- EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c505c00 rationale).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)

CASE = {
    'name': 'CBounceList::Process',
    'short': 'BounceList.Process',
    'exe': 0x43FE00,
    'ours': 'CBounceList::Process',
    'convention': 'thiscall',
    'this_class': None,                     # template base; fields hand-seeded
    'this_size': 0x1C,                      # exe CPtrList 0x18; ours +blockSize
    'members': (),
    'field_mapped': False,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'gdel_orig': 0x7FC984,
              'gdel_ours': ('map', '??3@YAXPAXI@Z'),
              # ours' compiled accessors may stay real calls (c42e630
              # precedent: single-side inline_ok stubs for the same pair)
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
              # fire-arm callees: exe addresses hardcoded (frozen binary),
              # ours resolved through the map (thunk targets verified).
              'opnew_orig': 0x7FC95B,
              'opnew_ours': ('map', '??2@YAPAXI@Z'),
              'ctor_orig': 0x500470,
              'ctor_ours': ('map',
                            '??0CMessageFireProjectile@@QAE@GHABVCPoint@@HHHE@Z'),
              'detheight_orig': 0x529F40,
              'detheight_ours': ('map',
                                 '?DetermineHeight@CProjectile@@QAEHPAVCGameSprite@@@Z'),
              'addmsg_orig': 0x4F7500,
              'addmsg_ours': ('map',
                              '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
              # exe inlines GetMessageHandler (add ecx,0x4980 at 0x43FF35)
              'gmh_ours': ('map',
                           '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
              'getpos_orig': 0x41E1E0,   # CGameObject::GetPos, lea eax,[ecx+6]
              'getpos_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
              'fire_orig': 0x78E740,     # CProjectile::Fire, virtual slot 0x6C
              'fire_ours': ('map',
                            '?Fire@CProjectile@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z')},
    'returns': 'void',
}

# chitin/game plumbing lives in fixed regions outside the blk area (the
# 64KB blk cap cannot hold sprite+chitin+game together); the sprite stays
# in blk so its state compare is live.
CHITIN = 0x13100000
GAME = 0x13110000
AREA = 0x13120000  # m_pArea VALUE only: the fire arm pushes it, never derefs it


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    sprite = blk_alloc(0x5630)
    ptarget = blk_alloc(0x78)                # written by GetShare, never read
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pSprite', sprite, 0x5630, 'ref')])
    # fixed plumbing regions; GAME maps the +0x372C the exe's lea touches
    m.uc.mem_map(CHITIN, 0x2000)
    m.uc.mem_map(GAME, 0x4000)
    chitin = CHITIN

    # entries: 16-byte CBounceEntry + one 0x78 projectile each; nodes chained
    # in AddHead order (e0 oldest -> tail), so RemoveHead pops the last entry
    # first on both sides.
    nodes = []
    projs = []
    for e in inp['entries']:
        proj = blk_alloc(0x78)
        projs.append(proj)
        m.uc.mem_write(proj + 0x76, struct.pack('<i', e['targetId']))
        entry = blk_alloc(16)
        m.uc.mem_write(entry + 0, struct.pack('<i', e['level']))
        m.uc.mem_write(entry + 4, struct.pack('<H', e['effectId']))
        m.uc.mem_write(entry + 8, struct.pack('<I', proj))
        m.uc.mem_write(entry + 0xC, struct.pack('<I', e['decrementOnly']))
        node = blk_alloc(12)
        m.uc.mem_write(node + 8, struct.pack('<I', entry))
        nodes.append(node)
    head = 0
    for node in nodes:
        m.uc.mem_write(node + 0, struct.pack('<I', head))   # pNext
        if head:
            m.uc.mem_write(head + 4, struct.pack('<I', node))  # pPrev backlink
        head = node
    if nodes:
        m.uc.mem_write(this + 4, struct.pack('<I', head))
        m.uc.mem_write(this + 8, struct.pack('<I', nodes[0]))
        m.uc.mem_write(this + 0xC, struct.pack('<I', len(nodes)))

    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', GAME))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'ours':
        # exe inlines both accessors (0x43FE44 / 0x43FFA1 load [ecx+0x1C54]
        # and lea +0x372C directly); ours' build may emit real calls.  The
        # array member sits at the same +0x372C in ours (static_assert
        # src/CInfGame.h:607), so the stub pins the exe-computed value.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': GAME}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': GAME + GAME_ARRAY_ORIG},
                    'inline_ok': True})

    hit = {'writes': [(2, [ptarget])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE threadNum
    if inp['retry']:
        gs['rets'] = [5]                  # DENIED once, then SUCCESS
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE threadNum
    # inline_ok noop both sides -- the node frees (exe plain 1-arg cdecl,
    # ours sized 2-arg cdecl; callers clean their own stack).
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['gdel_' + side], 'conv': 'cdecl',
                'nargs': 2 if side == 'ours' else 1, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})

    if inp.get('fire'):
        # -- fire arm (0x43FEDD-0x43FF94), gated on decrementOnly=0 --
        # Fake vtables: vptr -> vtab in the blk arena ('other': positional
        # stream only, never value-replayed), so both sides dispatch the
        # virtual GetPos ([vtable+0x1C], exe 0x43FF19/0x43FF71) into their
        # own real base CGameObject::GetPos and Fire ([vtable+0x6C], exe
        # 0x43FF89) into their own stub.  opnew(0x24) returns the SAME
        # msgblk address on both sides (BLK_PTR[0] reset at build start),
        # so the ctor receiver, the ctor's return (AddMessage's arg1 = the
        # ctor's eax at 0x43FF34) and every downstream arg compare
        # token-for-token.
        vtab = blk_alloc(0x80)
        m.uc.mem_write(vtab + 0x1C, struct.pack('<I',
                                                addrs['getpos_' + side]))
        m.uc.mem_write(vtab + 0x6C, struct.pack('<I', addrs['fire_' + side]))
        m.uc.mem_write(sprite + 0, struct.pack('<I', vtab))
        m.uc.mem_write(sprite + 0x5C, struct.pack('<I', 0x1111))    # m_id
        m.uc.mem_write(sprite + 6, struct.pack('<ii', 0x50, 0x60))  # m_pos
        m.uc.mem_write(sprite + 0x12, struct.pack('<I', AREA))      # m_pArea
        m.uc.mem_write(ptarget + 0, struct.pack('<I', vtab))
        m.uc.mem_write(ptarget + 0x5C, struct.pack('<I', 0x2222))   # m_id
        m.uc.mem_write(ptarget + 6, struct.pack('<ii', 0x70, 0x80))  # m_pos
        for proj, e in zip(projs, inp['entries']):
            m.uc.mem_write(proj + 0, struct.pack('<I', vtab))
            m.uc.mem_write(proj + 0x6E, struct.pack('<H',
                                                    e.get('ptype', 0x11)))
        msgblk = blk_alloc(0x24)
        m.add_stub({'name': 'operator new(0x24)', 'kind': 'code',
                    'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': msgblk}})
        # the ctor records its 7 stack args; arg 3 is the CPoint&
        # projectileTarget -- exe 0x43FF12-0x43FF20: ecx=[esp+0x3C]=pTarget,
        # call [eax+0x1C] GetPos, push eax (ptarget+6).  arg_masks idx0 is
        # this, so idx1 = the WORD ptype: the exe pushes ebp whose HIGH word
        # is garbage (mov bp,[proj+0x6E] at 0x43FF04).
        m.add_stub({'name': 'CMessageFireProjectile::ctor', 'kind': 'code',
                    'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                    'nargs': 7, 'pop': 28, 'default': {'ret': msgblk},
                    'arg_masks': [None, 0xFFFF, None, None, None, None,
                                  None, None]})
        # called twice per side (0x43FF0D ctor height, 0x43FF65 Fire height)
        m.add_stub({'name': 'CProjectile::DetermineHeight', 'kind': 'code',
                    'addr': addrs['detheight_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0x55}})
        if side == 'ours':
            # exe computes the receiver inline (add ecx,0x4980 at 0x43FF35);
            # ours calls the accessor -- single-side inline_ok pins the same
            # receiver value so AddMessage's this compares.
            m.add_stub({'name': 'CBaldurChitin::GetMessageHandler',
                        'kind': 'code', 'addr': addrs['gmh_ours'],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0],
                        'default': {'ret': CHITIN + 0x4980},
                        'inline_ok': True})
        # Fire(area, sprId, tgtId, pos.x, pos.y, height, 0): exe 0x43FF48-
        # 0x43FF89 (area inline [edi+0x12], ids inline GetId, CPoint DEREF'd
        # 0x43FF74/0x43FF77); ours mirrors with real GetId/GetArea calls.
        m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                    'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
        m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                    'addr': addrs['fire_' + side], 'conv': 'thiscall',
                    'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    return m


SETS = {
    # empty list: IsEmpty short-circuits straight to RemoveAll
    'set1-empty': dict(entries=[], hit=False, retry=False),
    # one decrement-only node: GetShare hit, both ModifyAllOfType calls,
    # field_562C = 1, ReleaseShare, delete
    'set2-hit-decrement': dict(
        entries=[dict(level=3, effectId=0x25, targetId=0x1234,
                      decrementOnly=1)], hit=True, retry=False),
    # level 0 -> jle skips the decrement arm entirely, still ReleaseShare
    'set3-hit-no-decrement': dict(
        entries=[dict(level=0, effectId=0x10, targetId=0x2000,
                      decrementOnly=1)], hit=True, retry=False),
    # rc = 2 (not SUCCESS/SHARED/DENIED): delete node only, no ReleaseShare
    'set4-miss': dict(
        entries=[dict(level=2, effectId=0x33, targetId=0x4711,
                      decrementOnly=1)], hit=False, retry=False),
    # two decrement-only nodes: the while loop runs twice
    'set5-two-nodes': dict(
        entries=[dict(level=2, effectId=0x25, targetId=0x1234,
                      decrementOnly=1),
                 dict(level=1, effectId=0x26, targetId=0x1234,
                      decrementOnly=1)], hit=True, retry=False),
    # DENIED once then SUCCESS: the do-while re-GetShares the SAME node
    # (0x43FE72 je 0x43FE44 -- no second RemoveHead)
    'set6-retry-denied': dict(
        entries=[dict(level=3, effectId=0x25, targetId=0x1234,
                      decrementOnly=1)], hit=True, retry=True),
    # decrementOnly=0 -> the fire arm (0x43FEDD-0x43FF94): opnew 0x24, the
    # CMessageFireProjectile ctor (7 args, arg3 = the CPoint& projectileTarget),
    # AddMessage, then the Fire virtual through the planted vtable slot 0x6C.
    # level 0 keeps the ModifyAllOfType arms out of the way.
    'set7-fire': dict(
        entries=[dict(level=0, effectId=0x25, targetId=0x1234,
                      decrementOnly=0)], hit=True, retry=False, fire=True),
}
