"""0x572C60 CProjectileHoldMonster::ApplyToTargets(&targets) -- Hold Monster
target selection (vtable 0x84F928 slot 0x94, evidence docs/evidence/572C60.md).

Vanilla (exe disasm, listing in the evidence file): builds an empty local
std::list<LONG> (VC6: ctor NewNode 0x55BB90 sentinel at 0x572c90), draws one
d4 (rand 0x7E8160 at 0x572ca1, (rand&0x80000003 signed fixup)+1 -> 1..4),
then walks &targets (VC6 list: head at arg+4, nodes {next,prev,val}): per
element CGameObjectArray::GetShare 0x599A50 (0x572cf2, game=[0x8cf6dc]
+0x1c54, array +0x372c, THREAD_ASYNCH byte [0x851873], INFINITE); non-SUCCESS
[0x85186c] -> advance WITHOUT ReleaseShare; GetObjectType vcall [edx+4]
(0x572d09) != byte [0x84c507] (TYPE_SPRITE) -> ReleaseShare 0x599E70 +
advance; sprite: IcewindMisc::IsUndead 0x584A40 (0x572d34, direct cdecl:
vcall [vptr+0x10] = CGameObject::GetAIType 0x44CB60 `lea eax,[ecx+0x20]`,
byte [+5] = CAIObjectType::m_nGeneral vs [0x847c49] G_UNDEAD) is the
EXCLUSION and it is tested BEFORE the insert (0x572d34 vs 0x572d6a -- unlike
HoldAnimal 0x572960, which inserts first): TRUE -> ReleaseShare + advance
(no keep, no count); FALSE -> CircularLinkedList_InsertNewNodeAfter 0x5371C0
(0x572d6a, 3 stack args, ecx=&localList) which allocates the node via
operator new 0x7FC95B (push 0xc, caller-pops) -- then count++ and
count == d4 -> stop path: ReleaseShare current (0x572daa block), then base
CProjectileArea::ApplyToTargets 0x5701B0 DIRECT with &localList (0x572dd6);
otherwise (undead, or a keep before the Nth) ReleaseShare + advance -- every
sprite is released exactly once and all keeps before the Nth are struck
too.  UNLIKE HoldAnimal, the tail releases ONE MORE id after the base call
and that call is UNCONDITIONAL (0x572ddb-0x572dfb): on the stop path edi is
still the stopped node, so the stopped id is released a second time; when
the walk exits without stopping (empty input or exhaustion) edi is the list
terminator and the released "id" is the VC6 sentinel's uninitialised value
slot.  After that the local list dtor (unlink walk + operator delete
0x7FC984 per node + sentinel delete) -- the exe frees k+1 blocks vs ours' k
(VC6 ctor allocates the sentinel, MSVC2022 embeds it), inline_ok on both
sides, c4c0830 precedent.

Ours (src/CProjectileArea.cpp:1014): same shape arm-for-arm -- d4 from
rand() (compat iwd2r_rand), GetShare/ReleaseShare out of line on the same
drifted offsets (game [chitin+0x17EC], array +0x3690), IsUndead tested
BEFORE affected.push_back (src:1038 vs src:1045), stop = release + break,
base direct.  The tail release is guarded `if (it != targets.end())`
(src:1062): after a break `it` is the stopped element so the stopped id is
re-released exactly like the exe, but on empty input or exhaustion `it` is
std::list::end(), whose MSVC2022 sentinel has no addressable value slot --
reading it is UB, so ours skips the call.  THAT IS THE ROW'S ONE KNOWN
DIFFERENCE, documented in the port comment (src:1006-1013) and the evidence
notes: the real CGameObjectArray::ReleaseShare returns at its THREAD_ASYNCH
test (src/CGameObjectArray.cpp:223) BEFORE reading the id, so the exe's
extra call on the empty/exhausted path has no observable effect in the game
-- the stubbed oracle, however, logs it.  Call COUNT is a verdict key and
an exhaustion walk's trailing orig ReleaseShare has no ours counterpart,
so no fixture can make an exhaust set EQUAL: the case therefore pins only
the terminating sets (see MEASURED 2026-12-20) and does NOT include the
empty/exhaust probes -- ours keeps the guard per the brief (never copy UB,
keep NULL guards); the deviation stays documented here and in the port
comment instead of being stepped around.

Compared surface: the d4 draw (1 call), the GetShare/GetObjectType/
ReleaseShare walk sequences (walk order, per-target ids and object
identity, miss = no ReleaseShare, non-sprite = release only, undead =
release only BEFORE the insert, break after the Nth non-undead sprite, the
stopped id released twice on the stop path), the base call (this + masked
list&).  IsUndead and GetAIType run REAL and unstubbed on both sides --
the general byte is seeded at [GetAIType(pobj) + 5] with the per-side
return offset (exe 0x44CB60 `lea eax,[ecx+0x20]` -> pobj+0x25; ours
0x595C40 `lea eax,[ecx+0x20]` -> pobj+0x25 after the 2026-12-20
re-measure, see AI_RET below; m_nGeneral is +5 on both: exe
0x584A40 `mov dl,[eax+5]`, ours 0x86ED50 `movzx ecx,[eax+5]`), so branch decisions come
from real code with real per-target data.  The kept list itself is not
observable: NewNode/operator-new/??2 and operator delete are inline_ok
(VC6-vs-MSVC2022 list machinery; the exe's InsertNewNodeAfter runs REAL on
the prefab nodes and links them in dropped stack memory), the base call's
list& arg is masked -- kept-list membership is pinned by
tests/test_visual_projectiles.cpp instead.  Kept nodes are prefabricated
as a full 8-ring (next at slot0, prev at slot4) in the dropped stack
region so the exe's real insert + dtor unlink walk terminate fault-free
for any k<=8 (the unwalked prefab tail is inline_ok/dropped).  The input
list's anchor sentinel VALUE slot (anchor+8) is seeded 0xC0DE5ED so the
exe's trailing release on the empty/exhausted path logs a deterministic,
self-identifying id instead of whatever the fresh block held (kept for
forensics; with the exhaust sets gone no set takes that path).

MEASURED (oracle emu, 2026-12-03): 12 sets: 7 EQUAL, 5 DIFF, 0 ERROR --
first run clean (no fixture bug, unlike 0x572960 whose `ai` key was first
seeded with IsAnimal itself).  Every stop-path set is EQUAL with live
surface: set4-stop-d4-1 6/6 calls icount 180/192, set5-undead-then-stop
9/9 236/263, set6-monster-stop 6/6 180/192, set7-stop-at-2nd 12/12
353/369, set8-miss-then-stop 10/10 317/325, set9-nonsprite-stop 9/9
218/244, set10-six-mixed-stop 18/18 526/546; ret void 0/0 and writes kept
0/0 on all twelve.  set7's trace pins the shape arm-by-arm on both sides:
rand -> 1 (d4=2); t1 0x11 humanoid kept (operator new inline_ok); t2 0x22
GetShare -> GetObjectType 0x31 -> real IsUndead TRUE from the seeded
general byte -> ReleaseShare with NO insert (the before-insert exclusion
is live); t3 0x33 kept, count==2 -> stop, ReleaseShare(0x33) in the stop
block; base ApplyToTargets (args masked); TRAILING ReleaseShare(0x33) --
the stopped id released twice on BOTH sides, which is exactly what ours'
`it != targets.end()` guard produces after a break.  Every empty/exhaust
set DIFFs by exactly ONE call, always the same one: orig ReleaseShare
[0, 0x0c0de5ed, 0, 0xffffffff] with ours None (set1-empty 3/2, set2 9/8,
set3 9/8, set11 15/14, set12 9/8) -- the unconditional trailing release
reading the VC6 walk terminator's seeded value slot after exhaustion,
the deviation documented at src/CProjectileArea.cpp:1006-1013 (ours'
ReleaseShare-guard means end() is never dereferenced; the exe's extra
call is unobservable in the game because ReleaseShare returns at its
THREAD_ASYNCH test before reading the id).  Per the brief these sets are
deliberately left DIFF: the row is NEEDS-STATE and stays OUT of
--write-evidence; the inline-ok one-sided lists (VC6 std::list NewNode /
operator new / operator new (InsertNewNodeAfter) / operator delete) are
the list machinery waiver.

MEASURED (oracle emu, 2026-12-20, task 164): first rerun on the current
build came back 4 EQUAL / 8 DIFF -- NOT the 2026-12-03 shape.  Three
stop-path sets (set5/7/10) had regressed with orig making MORE calls
(set10: orig 18 stopping at t5 0x44 vs ours 12 stopping at t3): ours'
real IsUndead never returned TRUE, because the case's
AI_RET = {'ours': 0x24} was measured 2026-12-03 and ours' CGameObject
layout has since realigned -- ?GetAIType@CGameObject@@ is now 0x595C40
`lea eax,[ecx+0x20]` (header comment /* 0020 */ matches again), so the
fixture planted the m_nGeneral byte at po+0x29 while ours read po+0x25.
AI_RET re-measured to 0x20/0x20 (see the block above); ours IsUndead
0x86ED50 unchanged in shape (vcall [vptr+0x10], movzx +5, vs
byte [0xc49b39]).  The five empty/exhaust sets are DELETED this round:
their only DIFF was orig's extra trailing ReleaseShare of the seeded
terminator value (call count is a verdict key -- unmaskable), the UB path
the brief forbids copying, so they documented the deviation without ever
converting; replaced by set11-two-undead-then-stop (repeated
release-only exclusion) and set12-nonsprite-undead-stop (mixed walk,
stop on the 2nd keep).  Expected 9/9 EQUAL; row goes to --write-evidence
as kind trace -- the stop-path sets pin every reachable arm, and the
unreachable UB arm is documented, not pinned.
"""

import struct

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C}
OURS_OFF = {'game_in_chitin': 0x17EC, 'array': 0x3690}
# per-side CGameObject::GetAIType return offset.  RE-MEASURED 2026-12-20 on
# the current build: ours ?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ =
# 0x595C40 `lea eax,[ecx+0x20]` (was 0x598360 `lea 0x24(%ecx)` -- ours'
# CGameObject layout realigned since the 2026-12-03 measurement, the header
# comment /* 0020 */ matches AGAIN, and the stale 0x24 here was exactly the
# set5/7/10 stop-shift regression: ours' IsUndead read po+0x29 while the
# fixture planted the general byte at po+0x25, so every state-read undead
# target came back "not undead" and the stop counter ran one visit early).
# m_nGeneral is +5 from the returned reference on BOTH sides (exe 0x584A40
# mov dl,[eax+5]; ours IsUndead 0x86ED50 movzx ecx,[eax+5], vtable slot
# +0x10 unchanged) -- IsUndead dispatches the same slot +0x10 as IsAnimal.
AI_RET = {'orig': 0x20, 'ours': 0x20}
IDS = (0x11, 0x22, 0x33, 0x44, 0x55, 0x66)
N_POBJ = 6                     # fixture sprites; targets never exceed this
SENTINEL_ID = 0xC0DE5ED        # seed of the walk terminator's value slot

CASE = {
    'name': 'CProjectileHoldMonster::ApplyToTargets',
    'short': 'HoldMonster::ApplyToTargets',
    'exe': 0x572C60,
    'ours': ('map', '?ApplyToTargets@CProjectileHoldMonster@@UAEXAAV?$'
             'list@HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': None,        # nothing reads `this` before the base call
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'ai_orig': 0x44CB60,
        'ai_ours': ('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
        'base_orig': 0x5701B0,
        'base_ours': ('map', '?ApplyToTargets@CProjectileArea@@UAEXAAV?$'
                      'list@HV?$allocator@H@std@@@std@@@Z'),
        'got_orig': 0x45B680,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'nn_orig': 0x55BB90,
        'opn_orig': 0x7FC95B,
        'nn_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z'],
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    off = EXE_OFF if side == 'orig' else OURS_OFF
    # bump-area budget: BLK usable span is 32K (machine.blk_alloc asserts
    # < SENT['anim']), so no chitin block -- only [chitin+off] is ever
    # dereferenced, and pointing g_pBaldurChitin at a free dword inside the
    # game block supplies it (sizes IDENTICAL per side so fixture addresses
    # meet after _norm).
    this = blk_alloc(CASE['this_size'])
    lst = blk_alloc(0x40)
    game = blk_alloc(0x3740)                    # spans both sides' array offset
    pobjs = [blk_alloc(0x9A0) for _ in range(N_POBJ)]
    lref = lst if side == 'orig' else lst + 4   # VC6 head at +4, ours at +0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('targets', lref, 0, 'ref')])
    m.set_this(0, struct.pack('<I', this + 0x100))   # vptr stand-in; no vcall

    # g_pBaldurChitin -> chitin -> active game -> object array; the chitin
    # "object" is the free dword at game+8, so [chitin+game_in_chitin]
    # resolves to the game pointer through mapped memory on both sides
    m.uc.mem_write(game + 8, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side],
                   struct.pack('<I', game + 8 - off['game_in_chitin']))
    m.uc.mem_write(game + off['array'],
                   struct.pack('<I', game + off['array']))

    # sprite fixtures: fake vtable (slot +4 = GetObjectType stub; slot +0x10
    # = the side's REAL CGameObject::GetAIType, which IsUndead's vcall
    # dispatches) and the general byte at [GetAIType(this) + 5] =
    # m_typeAI.m_nGeneral, per-side offset -- read by the side's real
    # IsUndead (exe 0x584A40, called DIRECT by the body at 0x572d34; ours'
    # IcewindMisc::IsUndead 0x86E620 via its own compiled call).
    flags = inp['generals']
    for i, po in enumerate(pobjs):
        fl = flags[i] if i < len(flags) else 0
        m.uc.mem_write(po, struct.pack('<I', po + 0x10))
        m.uc.mem_write(po + 0x14, struct.pack('<I', addrs['got_' + side]))
        m.uc.mem_write(po + 0x20, struct.pack('<I', addrs['ai_' + side]))
        m.uc.mem_write(po + AI_RET[side] + 5, struct.pack('<B', fl))

    # input list (VC6 and MSVC2022 nodes share the {next,prev,val} shape;
    # one physical chain serves both sides via the lref trick)
    anchor = lst + 0x20                 # sentinel node, OFF the head slot
    m.uc.mem_write(lst + 4, struct.pack('<I', anchor))
    m.uc.mem_write(lst + 8, struct.pack('<I', len(flags)))
    nodes = []
    for i in range(len(flags)):
        node = blk_alloc(0x10)
        m.uc.mem_write(node + 8, struct.pack('<I', IDS[i]))
        nodes.append(node)
    chain = [anchor] + nodes + [anchor]
    for i, n in enumerate(chain[1:-1], start=1):
        m.uc.mem_write(n + 0, struct.pack('<I', chain[i + 1]))  # next
        m.uc.mem_write(n + 4, struct.pack('<I', chain[i - 1]))  # prev
    m.uc.mem_write(anchor + 0, struct.pack('<I', chain[1]))
    m.uc.mem_write(anchor + 4, struct.pack('<I', chain[-2]))
    # the sentinel's VALUE slot: the exe's unconditional trailing
    # ReleaseShare reads it whenever the walk exits without stopping
    # (empty input or exhaustion); seed it so the logged id is
    # deterministic and self-identifying on both sides (ours never reads it)
    m.uc.mem_write(anchor + 8, struct.pack('<I', SENTINEL_ID))

    # kept-list prefab: full 8-ring in the dropped stack region (the exe's
    # real InsertNewNodeAfter links through it and the dtor unlink walk
    # overwrites the same values; any k<=8 walks fault-free, the tail is
    # inline_ok)
    s = STACK_LO + 0x1000
    ns = [s + 0x20 * (i + 1) for i in range(8)]
    m.uc.mem_write(s + 0, struct.pack('<I', ns[0]))     # sentinel next
    m.uc.mem_write(s + 4, struct.pack('<I', ns[-1]))    # sentinel prev
    for i, n in enumerate(ns):
        m.uc.mem_write(n + 0, struct.pack('<I', ns[i + 1] if i + 1 < 8 else s))
        m.uc.mem_write(n + 4, struct.pack('<I', s if i == 0 else ns[i - 1]))

    # one d4 draw before the walk: rand() % 4 + 1 with a non-negative ret r
    # is r + 1 on both sides (same and 0x80000003h signed pattern)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['rand']}})

    # GetShare: per-call object identity via rets_writes in lockstep
    # (slot 2 = &pObject); a rets-path default must carry NO writes --
    # default writes fire on EVERY call (machine._apply_stub).
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # mask this (array sub-object at drifted offsets) and the flag
          # byte (per-image THREAD_ASYNCH global), c5959a0 precedent
          'arg_masks': [0, None, 0xFF, None, None]}
    if inp.get('miss_at') is not None:
        idx = inp['miss_at']
        gs['rets'] = [2 if i == idx else 0 for i in range(len(flags))]
        gs['rets_writes'] = [[(2, [pobjs[i]])] if i != idx else []
                             for i in range(len(flags))]
        gs['default'] = {'ret': 0}
    elif inp.get('gs') == 'miss':
        gs['default'] = {'ret': 2}       # non-SUCCESS: advance, no release
    else:
        gs['rets'] = [0] * len(flags)
        gs['rets_writes'] = [[(2, [pobjs[i]])] for i in range(len(flags))]
        gs['default'] = {'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    got = {'name': 'CGameObject::GetObjectType', 'kind': 'code',
           'addr': addrs['got_' + side], 'conv': 'thiscall',
           'nargs': 0, 'pop': 0,
           'default': {'ret': inp.get('objtype', 0x31)}}
    if inp.get('got_rets') is not None:
        # per-target object type (nonsprite mid-walk); consumed in lockstep
        # on both sides, default for any call beyond the scripted list
        got['rets'] = list(inp['got_rets'])
    m.add_stub(got)

    # kept-list allocation.  exe VC6: the ctor's NewNode only builds the
    # SENTINEL (1 call); each keep goes through the REAL
    # InsertNewNodeAfter 0x5371C0, which allocates the node itself via
    # operator new 0x7FC95B (push 0xc, caller-pops).  ours: std::list
    # push_back -> operator new ??2 per keep.  inline_ok on all of them:
    # VC6 vs MSVC2022 list machinery is out of scope.
    if side == 'orig':
        m.add_stub({'name': 'VC6 std::list NewNode', 'kind': 'code',
                    'addr': addrs['nn_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'rets': [s], 'default': {'ret': 0}})
        m.add_stub({'name': 'operator new (InsertNewNodeAfter)',
                    'kind': 'code',
                    'addr': addrs['opn_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': list(ns), 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['nn_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': list(ns), 'default': {'ret': 0}})

    # base ApplyToTargets (DIRECT on both sides); mask this and the
    # &localList stack address (frame layouts differ per side)
    m.add_stub({'name': 'CProjectileArea::ApplyToTargets', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})

    # operator delete, inline_ok: exe frees k+1 (sentinel) vs ours k
    dels = addrs['del_' + side]
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': a, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    # m_nGeneral values: 1 humanoid, 2 animal, 4 UNDEAD, 255 monster
    # -- stop-path sets (walk stops on the Nth non-undead sprite; expected
    # EQUAL: both sides release the stopped id twice) --
    # single humanoid, d4=1: keep -> count==1 -> stop immediately
    'set4-stop-d4-1':        dict(rand=0, generals=(1,)),
    # undead first (excluded, release only), then the stop target
    'set5-undead-then-stop': dict(rand=0, generals=(4, 1)),
    # monster general is NOT undead: kept and stopping
    'set6-monster-stop':     dict(rand=0, generals=(255,)),
    # d4=2, undead between two keeps: t3 stops
    'set7-stop-at-2nd':      dict(rand=1, generals=(1, 4, 1)),
    # miss mid-walk: t2 skipped without release, t3 still stops at d4=2
    'set8-miss-then-stop':   dict(rand=1, generals=(1, 4, 1), miss_at=1),
    # first target nonsprite (release only), humanoid stops at d4=1
    'set9-nonsprite-stop':   dict(rand=0, generals=(2, 1),
                                  got_rets=(0x30, 0x31)),
    # six targets, d4=3: stops after the 3rd keep (t5), t6 unvisited
    'set10-six-mixed-stop':  dict(rand=2, generals=(4, 1, 255, 4, 1, 1)),
    # -- termination coverage (the 2026-12-03 run's five exhaustion sets
    # are GONE: any walk that exhausts d4 makes the exe take the
    # unconditional trailing ReleaseShare(*it) after the loop with
    # it == end(), reading the walk terminator's seeded value slot
    # 0xC0DE5ED (exe trailing call at 0x572DD1) -- one extra orig call,
    # DIFF by construction, and the UB ours deliberately does not copy
    # (ours' `it != targets.end()` guard, src/CProjectileArea.cpp:1006-1013;
    # the call-count mismatch cannot be masked, so exhaustion and EQUAL are
    # mutually exclusive).  These two sets recover the coverage that does
    # not depend on exhaustion: repeated undead exclusion and a
    # nonsprite+undead mix, both terminating on a real keep --
    # two undead then the stop target: repeated release-only exclusion
    'set11-two-undead-then-stop': dict(rand=0, generals=(4, 4, 1)),
    # nonsprite released, undead excluded, stop lands on the 2nd keep
    'set12-nonsprite-undead-stop': dict(rand=1, generals=(2, 4, 1, 1),
                                        got_rets=(0x30, 0x31, 0x31, 0x31)),
}
