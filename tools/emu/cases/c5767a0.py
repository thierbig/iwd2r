"""0x5767A0 CProjectileArea850864::ApplyToTargets(std::list<LONG>&)
(evidence docs/evidence/5767A0.md; fixture cloned from the parent
strike's case c5765f0 -- same chitin chain, list prefab and share
scripting).

Shape (evidence walkthrough): walk the gathered list, keep only the
sprites whose AI type carries one of the warrior class bits
(GetAIType().m_nClassMask & 0xD1 -- Barbarian, Fighter, Paladin, Ranger; the byte sits at
CAIObjectType+0x18 on BOTH sides, pinned by the static_assert at
src/CAIObjectType.h:489, so one plant serves both images), erase the
rest, then hand the filtered list to the parent's one-shot strike
0x5765F0 as a DIRECT (not virtual) call.  GetShare failure returns
outright -- nothing released, the parent strike never runs.  The
non-sprite arm (no advance -> infinite re-share, a genuine exe spin) is
unreachable through the real gather and would hang the emulator if the
share kept succeeding, so every set's targets are sprites (the spin
itself is ported and NOTE'd in src).  Second read: ONE round of the arm
is driven after all -- the share script fails on the next round
(nonsprite-then-fail, nonsprite-second-then-fail).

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
`it != end()` guard, src/CProjectile.cpp, NOTE'd).  The sentinel
value slot is seeded 0xC0DE5ED so the exe's trailing release logs a
deterministic id.  Without a waiver a set that exits through exhaustion
differs by exactly that one trailing ReleaseShare (measured 2026-12-25;
re-measured in the second read on six sets: the call diff is that single
record, writes and state equal).  Second read: those sets ARE in SETS
now -- the ReleaseShare stub is a Python action that keeps exactly that
one call (id == the sentinel slot) out of the compare, see build().  The
deviation is documented in the port comment and docs/evidence/5767A0.md,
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

Second read (task 259, whole listing 0x5767A0-0x576868 against
src/CProjectile.cpp:4798 and our listing 0x6F9D20): same, no src change.
GAP FOUND AND CLOSED: no set ever let the loop run to exhaustion, so the
function's whole purpose -- walk a non-empty list and hand the filtered
list to the parent strike -- was driven only through the empty-list
entry.  Every old set leaves through the fail return.  Six exhaustion
sets now run two or three rounds and exit at the sentinel (keep/keep,
erase/keep, keep/erase, erase/erase, three erases, three rounds with an
erase in the middle); the unlink writes and the size decrement compare
in the write lane and the parent call is present on both sides.  The
non-sprite arm gets one round too (share OK, type != 0x31, bottom
releases the SAME id, next share fails): 0x5767F6 taken.

The waiver is narrow and proven: with every release on ONE side forced
out of the compare, 12 of the 14 sets of that run read DIFF in each
direction (only 'empty' and 'first-fail', which release nothing, stay
EQUAL) -- a missing or shifted release of a real id is still a DIFF.

Reading notes: the exe tests a BYTE at CAIObjectType+0x18
(0x576801), ours a dword with the same 0xD1 mask (0x6F9D8D) -- same
result, the mask has no bit above the low byte; the exe decrements the
list size after operator delete (0x576826 after the call 0x57681B),
ours before it (0x6F9DA6 before the call 0x6F9DA9) -- writes are not
ordered against calls; our erase frees through the sized delete, whose
body reaches the stubbed 1-arg operator delete.  And the share dance is
inert in the game: ReleaseShare returns SUCCESS at once for
THREAD_ASYNCH (src/CGameObjectArray.cpp:251, the 0x599E70 row), so
neither the off-by-one nor the trailing sentinel release can be felt by
a player, with or without our guard.  NOT TESTED: the parent strike body
(c5765F0), the erase spin beyond one round.  16 sets EQUAL, 14/14 blocks
(the blocks were all reached before; the new sets add the exit edge at
0x576851 and the arm at 0x5767F6, not blocks).
"""

import struct
from pathlib import Path

# exe-side frozen literals (listing-verified; evidence 5765F0/5767A0)
EXE_CHITIN_GAME = 0x1C54  # CBaldurChitin::m_pObjectGame exe offset
EXE_ARRAY_OFF = 0x372C    # CInfGame::m_cObjectArray exe offset
TRAIL_ID = 0xC0DE5ED      # seeded sentinel value slot (c572c60 rule)

OFF_GOT = (0x110, 0x114, 0x118)   # per-sprite GetObjectType vtable slots
OFF_GV = (0x120, 0x124, 0x128)    # per-sprite GetAIType vtable slots

CASE = {
    'name': 'CProjectileArea850864::ApplyToTargets',
    'short': 'CProjectileArea850864::ApplyToTargets',
    'exe': 0x5767A0,
    'ours': ('map',
             '?ApplyToTargets@CProjectileArea850864@@UAEXAAV?$list@HV?$'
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

    # ReleaseShare is recorded and compared for every real id.  ONE call
    # is kept out of the compare on purpose: the exe's trailing release
    # at the loop bottom with the iterator on the sentinel (id = the
    # seeded sentinel value slot), which ours skips by the NOTE'd
    # `it != end()` guard.  A Python action hands back None for that id
    # only, so the waiver cannot swallow any other call -- a missing or
    # shifted release of a real id still reads DIFF (the keep-then-fail
    # sets carry it).
    rs_spec = {'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
               'addr': addrs['rs_' + side], 'conv': 'thiscall',
               'nargs': 3, 'pop': 12,
               'arg_masks': [None, None, 0xFF, None]}

    def _release(mm, raw):                 # raw = [array, id, thread, time]
        if raw[1] == TRAIL_ID:
            return 0, None                 # out of the compare
        return 0, mm._rec_args(rs_spec, raw)
    rs_spec['action'] = _release
    m.add_stub(rs_spec)

    for i in range(3):
        m.add_stub({'name': 'CGameObject::GetObjectType[%d]' % (i + 1),
                    'kind': 'code', 'addr': STUB_PAGE + OFF_GOT[i],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None],
                    'default': {'ret': inp['typ%d' % (i + 1)]}})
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
    # c5765f0's row); this + list& are per-side fixture pointers at
    # identical normalized addresses only if alloc order matches -- it
    # does not have to, so mask both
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
    # each of the four bits keeps the sprite
    'keep-barbarian': dict(W, n=2, f1=0x01, sq=((0, 's1'), (2, None))),
    'keep-paladin': dict(W, n=2, f1=0x40, sq=((0, 's1'), (2, None))),
    'keep-ranger': dict(W, n=2, f1=0x80, sq=((0, 's1'), (2, None))),
    # every other bit of the byte: erased (unlink writes + operator
    # delete), bottom release of the next id, next share fails -> return
    'erase-other-classes': dict(W, n=2, f1=0x2E, sq=((0, 's1'), (2, None))),
    'erase-none': dict(W, n=2, f1=0x00, sq=((0, 's1'), (2, None))),
    # second read (task 259): the loop runs to EXHAUSTION and the parent
    # strike gets the filtered list -- the function's whole purpose, which
    # the sets above never reached (every one of them leaves through the
    # fail return).  Two rounds each, three shapes of the walked list.
    'exhaust-keep-keep': dict(W, sq=((0, 's1'), (0, 's2'))),
    'exhaust-erase-keep': dict(W, f1=0x00, sq=((0, 's1'), (0, 's2'))),
    'exhaust-keep-erase': dict(W, f2=0x00, sq=((0, 's1'), (0, 's2'))),
    'exhaust-erase-erase': dict(W, f1=0x00, f2=0x00,
                                sq=((0, 's1'), (0, 's2'))),
    'exhaust-erase-erase-erase': dict(
        W, n=3, ids=(0x4002, 0x4003, 0x4004), f1=0x00, f2=0x00, f3=0x00,
        sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    'exhaust-three-rounds': dict(
        W, n=3, ids=(0x4002, 0x4003, 0x4004), f2=0x00,
        sq=((0, 's1'), (0, 's2'), (0, 's3'))),
    # the non-sprite arm (0x5767F6 -> loop bottom, NO advance): one round
    # of it is drivable without the spin -- the share script simply fails
    # on the next round.  The bottom then releases the SAME id the round
    # shared (the only path where the exe's release is the right one).
    'nonsprite-then-fail': dict(W, n=1, ids=(0x4002,), typ1=0x32,
                                sq=((0, 's1'), (2, None))),
    'nonsprite-second-then-fail': dict(W, typ2=0x32,
                                       sq=((0, 's1'), (0, 's2'), (2, None))),
}
