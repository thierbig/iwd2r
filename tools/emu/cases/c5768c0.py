"""0x5768C0 CProjectileArea850900::ApplyToTargets(std::list<LONG>&)
(evidence docs/evidence/5768C0.md; fixture cloned from the parent
strike's case c5765f0 -- same chitin chain, list prefab and share
scripting).

Shape (evidence walkthrough): walk the gathered list, keep only the
sprites whose AI type carries the Fighter class bit
(GetAIType().m_nClassMask & 0x10 -- CLASSMASK_FIGHTER; the byte sits at
CAIObjectType+0x18 on BOTH sides, pinned by the static_assert at
src/CAIObjectType.h:489, so one plant serves both images), erase the
rest, then hand the filtered list to the parent's one-shot strike
0x5765F0 as a DIRECT (not virtual) call.  GetShare failure returns
outright -- nothing released, the parent strike never runs.  The
non-sprite arm (no advance -> the loop bottom releases THIS id and the
same node is shared again; a sprite's type never changes, so the real
program would spin forever there, and the gather it filters emits only
sprite ids) is run up to its fail exit: the second share of the same
id answers a failure status and the function returns (the spin itself
is ported and NOTE'd in src).

Compared surface: the GetShare walk (per-node ids, object identity,
status), the fighter-bit keep/erase split (erase unlinks are REAL list
writes on the prefab nodes and land in the write stream), ReleaseShare
calls at the loop bottom (the exe's off-by-one: the id at the NEW
position, which the iteration never shared), operator delete per erase,
and the parent delegate call (this + list&).  The parent strike itself
is stubbed record-only on both sides -- its body is the row of
c5765f0's own case.

THE ROW'S ONE KNOWN DIFFERENCE, same species as c572c60 (the
HoldMonster filter, src/CProjectileArea.cpp:1062 guard): the exe runs
the loop bottom unconditionally, so on exhaustion it still calls
UndoShare with the sentinel's value slot -- unconstructed list-internal
memory, reading it in ours would dereference std::list::end(), which
the brief forbids copying.  ours skips the call there (the
`it != end()` guard, src/CProjectile.cpp:4608, NOTE'd).  The sentinel
value slot is seeded 0xC0DE5ED so the exe's trailing release logs a
deterministic id.  A set that exits through exhaustion differs by exactly
that one trailing ReleaseShare (measured 2026-12-25, kept out of SETS as
c572c60 does); the fail-exit and empty sets pin every reachable arm.  The
deviation is documented in the port comment and docs/evidence/5768C0.md,
and tests/test_visual_projectiles.cpp pins the decode.

Waivers inherited from c5765f0: VC6 vs MSVC2022 std::list object
layouts (12 vs 8 bytes) bridged by planting one blob and shifting the
per-side arg address -- see the list comment in build(); status
statics planted per side (suc=0, ta=0); ours reaches
GetShare/ReleaseShare/operator delete
through ILT thunks the exe lacks; chitin chain per side
(exe [0x8CF6DC]->[+0x1C54], ours g_pBaldurChitin ->
[chitin+m_pObjectGame] -> game+0x372C receiver via the game_pad
computed-never-dereferenced trick).

SETS: empty list (delegate only), first share fails (return, nothing
else), fighter keep then fail (off-by-one bottom release of the NEXT
id, fail exit), non-fighter erase then fail (erase unlink writes +
strict operator delete, fail exit).

Second read (task 259, listing 0x5768C0-0x576988 against
src/CProjectile.cpp:4870): same, no src change.  CASE GAPS: the four
sets above never took the non-sprite arm, never ran a second FULL round
(a share that succeeds on the second node), never erased a middle node,
and carried the Fighter bit alone (a wrong mask could not show).  Added:
nonsprite-then-fail + nonsprite-then-keep-then-fail (no advance, the
bottom releases THIS id, re-share of the same node; GetObjectType
scripted 0x30 then 0x31), monk-erase-then-fail (0x20 is not Fighter),
three-keep-erase-middle-then-fail (0x30 keeps, 0x20 erased from the
middle on round two), three-erase-first-keep-then-fail,
sprite-low-byte-only + rc-low-byte-only (both tests read AL: 0x131 is
TYPE_SPRITE, status 0x100 is SUCCESS).  Flip proofs (exe bytes):
0x576916 jne -> nops (both nonsprite sets DIFF), 0x576924 mask 0x20
(monk set DIFF), 0x576915 0x30 (low-byte set DIFF), 0x57693a unlink
store -> next+0 (middle-erase set EQUAL(state): the write lane),
0x576903 cmp eax (rc set DIFF), 0x576927 advance -> nops (erase-first
set DIFF: the bottom releases 0x4003 against 0x4004).  Not in SETS:
every exit by exhaustion and the erase of a last node -- there the exe
still releases the sentinel's value slot and ours does not (the NOTE'd
deviation above).  Not run: callee bodies.
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 5765F0/5768C0)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C    # CInfGame::m_cObjectArray exe offset
TRAIL_ID = 0xC0DE5ED      # seeded sentinel value slot (c572c60 rule)

OFF_GOT = (0x110, 0x114, 0x118)   # per-sprite GetObjectType vtable slots
OFF_GV = (0x120, 0x124, 0x128)    # per-sprite GetAIType vtable slots

CASE = {
    'name': 'CProjectileArea850900::ApplyToTargets',
    'short': 'CProjectileArea850900::ApplyToTargets',
    'exe': 0x5768C0,
    'ours': ('map',
             '?ApplyToTargets@CProjectileArea850900@@UAEXAAV?$list@HV?$'
             'allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map',
                    '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@'
                    'I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
        'parent_orig': 0x5765F0,
        'parent_ours': ('map',
                        '?ApplyToTargets@CProjectileArea8507C8@@UAEXAAV?$'
                        'list@HV?$allocator@H@std@@@std@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vts = [blk_alloc(0x40) for _ in range(3)]
    sprs = [blk_alloc(0x10) for _ in range(3)]
    pays = [blk_alloc(0x20) for _ in range(3)]
    listb = blk_alloc(0x10)
    sent = blk_alloc(0xC)
    n = inp['n']
    nodes = [blk_alloc(0xC) for _ in range(n)]
    game = blk_alloc(0x10)
    chb = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('lid', listb + 4 if side == 'ours' else listb, 4,
                  'ref')])

    # ours-side live offsets; the orig branch uses frozen literals only
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch_game = \
            layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        ch_game = EXE_CHITIN_GAME
        game_pad = 0

    # per-sprite vtables: slot 1 (+4) GetObjectType, slot 4 (+0x10)
    # GetAIType; sprite blobs point at their vtables; the fighter-bit
    # byte sits at CAIObjectType+0x18 both sides (static_assert,
    # src/CAIObjectType.h:489)
    for i in range(3):
        m.uc.mem_write(vts[i] + 0x04, pack('<I', STUB_PAGE + OFF_GOT[i]))
        m.uc.mem_write(vts[i] + 0x10, pack('<I', STUB_PAGE + OFF_GV[i]))
        m.uc.mem_write(sprs[i], pack('<I', vts[i]))
        m.uc.mem_write(pays[i] + 0x18, bytes([inp['f%d' % (i + 1)]]))

    # the shared std::list<LONG>: circular sentinel + value nodes,
    # identical node shape both sides.  The LIST OBJECT ITSELF is 4
    # bytes apart: VC6 is {_alloc pad@0, _Head@4, _Size@8} (12 bytes),
    # MSVC2022 is {_Myhead@0, _Mysize@4} (8 bytes) -- so the blob is
    # planted once and the ARG addresses are shifted per side (exe
    # listb, ours listb+4), putting _Head/_Myhead at listb+4 and
    # _Size/_Mysize at listb+8 in IDENTICAL cells.  erase() decs the
    # size cell on both sides; seeding it n makes that write compare
    # for real instead of reading allocator garbage.  The sentinel's
    # value slot is seeded so the exe's trailing exhaustion release
    # logs a deterministic id (c572c60 rule); ours never reads it.
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else sent
        prv = nodes[i - 1] if i else sent
        m.uc.mem_write(nd, pack('<IIi', nxt, prv, inp['ids'][i]))
    m.uc.mem_write(sent, pack('<IIi',
                              nodes[0] if n else sent,
                              nodes[-1] if n else sent, TRAIL_ID))
    m.uc.mem_write(listb + 4, pack('<I', sent))   # _Head / _Myhead
    m.uc.mem_write(listb + 8, pack('<i', n))      # _Size / _Mysize

    # chitin -> game chain; both sides end at the same
    # computed-never-dereferenced game+0x372C receiver (c405A10)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chb))
    if side == 'ours':
        m.uc.mem_write(chb + ch_game, pack('<I', game + game_pad))
    else:
        m.uc.mem_write(chb + EXE_CHITIN_GAME, pack('<I', game))

    # planted status statics, identical per side
    for nm, val in (('suc', 0), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    # GetShare: scripted (status, sprite) pairs, exhausted per call
    key2spr = {'s1': sprs[0], 's2': sprs[1], 's3': sprs[2]}
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': [c for c, k in inp['sq']],
                'rets_writes': [[(2, [key2spr[k]])] if k else []
                                for c, k in inp['sq']]})

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    for i in range(3):
        typ = inp['typ%d' % (i + 1)]
        got = {'name': 'CGameObject::GetObjectType[%d]' % (i + 1),
               'kind': 'code', 'addr': STUB_PAGE + OFF_GOT[i],
               'conv': 'thiscall', 'nargs': 0, 'pop': 0,
               'arg_masks': [None]}
        if isinstance(typ, tuple):
            got['rets'] = list(typ)       # one ret per call: the type changes
        else:
            got['default'] = {'ret': typ}
        m.add_stub(got)
        m.add_stub({'name': 'CGameObject::GetAIType[%d]' % (i + 1),
                    'kind': 'code', 'addr': STUB_PAGE + OFF_GV[i],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': pays[i]}})

    # per-erase operator delete, strict both sides (the erase counts
    # and freed node addresses match; c5768a0 precedent)
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})

    # the parent strike, stubbed record-only on both sides (its body is
    # c5765f0's row); the receiver and the list& are both compared at
    # full width (arg_masks None), like every other argument here: the
    # INFINITE wait (raw index 4, past the short mask list) too
    m.add_stub({'name': 'CProjectileArea8507C8::ApplyToTargets (parent)',
                'kind': 'code', 'addr': addrs['parent_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {}})
    return m


W = dict(n=2, ids=(0x4002, 0x4003),
         sq=((0, 's1'), (0, 's2')),
         typ1=0x31, typ2=0x31, typ3=0x31,
         f1=0x10, f2=0x10, f3=0x10)

SETS = {
    # empty list: straight to the parent delegate, no shares at all
    'empty': dict(W, n=0, ids=(), sq=()),
    # first share fails: plain return -- nothing released, no delegate
    'first-fail': dict(W, n=1, ids=(0x4002,), sq=((2, None),)),
    # fighter kept (advance), off-by-one bottom release of the NEXT
    # id, then the next share fails -> return, no delegate
    'keep-then-fail': dict(W, n=2, sq=((0, 's1'), (2, None))),
    # non-fighter erased (unlink writes + operator delete), bottom
    # release of the next id, next share fails -> return
    'erase-then-fail': dict(W, n=2, f1=0x00, sq=((0, 's1'), (2, None))),
    # --- second read (task 259) -------------------------------------------
    # non-sprite arm (jne 0x576916 -> loop bottom, NO advance): the bottom
    # releases THIS id (the right one, the only path that does), then the
    # same node is shared again; the second share fails -> plain return
    'nonsprite-then-fail': dict(W, sq=((0, 's1'), (2, None)), typ1=0x30),
    # non-sprite, then the same sprite answers TYPE_SPRITE on the re-share
    # (GetObjectType rets scripted 0x30, 0x31): keep, bottom release of
    # the NEXT id, next share fails
    'nonsprite-then-keep-then-fail':
        dict(W, sq=((0, 's1'), (0, 's1'), (2, None)), typ1=(0x30, 0x31)),
    # Monk bit only (0x20): the mask is Fighter's 0x10, not "any class"
    'monk-erase-then-fail': dict(W, f1=0x20, sq=((0, 's1'), (2, None))),
    # three ids: a second full round on the SECOND node (share, keep,
    # erase of the MIDDLE node: prev and next are both value nodes)
    'three-keep-erase-middle-then-fail':
        dict(W, n=3, ids=(0x4002, 0x4003, 0x4004), f1=0x30, f2=0x20,
             sq=((0, 's1'), (0, 's2'), (2, None))),
    # three ids: first erased (it = second node, bottom releases the id
    # it now points at), second kept, third share fails
    'three-erase-first-keep-then-fail':
        dict(W, n=3, ids=(0x4002, 0x4003, 0x4004), f1=0x00, f2=0x10,
             sq=((0, 's1'), (0, 's2'), (2, None))),
    # the type is compared as a BYTE (cmp al,0x31): a high byte is dead
    'sprite-low-byte-only':
        dict(W, sq=((0, 's1'), (2, None)), typ1=0x131),
    # the share status is a BYTE too (cmp al,[SUCCESS]): 0x100 is SUCCESS
    'rc-low-byte-only': dict(W, sq=((0x100, 's1'), (2, None))),
}
