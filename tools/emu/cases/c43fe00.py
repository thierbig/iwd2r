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
            if (!node->m_decrementOnly) { fire path - NOT EMULATED, see below }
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

The fire arm (0x43FEDD-0x43FF94: operator new 0x7FC95B, the
CMessageFireProjectile ctor, AddMessage 0x4F7500, the virtual GetId calls
through [vtable+0x1C] and virtual Fire through [vtable+0x6C]) is NOT
exercised: every set uses decrementOnly=1 or a non-SUCCESS rc, so the arm
is skipped by both sides.  The pTarget block is never dereferenced here.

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
              'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}

# chitin/game plumbing lives in fixed regions outside the blk area (the
# 64KB blk cap cannot hold sprite+chitin+game together); the sprite stays
# in blk so its state compare is live.
CHITIN = 0x13100000
GAME = 0x13110000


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
    for e in inp['entries']:
        proj = blk_alloc(0x78)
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
}
