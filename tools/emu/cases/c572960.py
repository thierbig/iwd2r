"""0x572960 CProjectileHoldAnimal::ApplyToTargets(&targets) -- Hold Animal
target selection (vtable 0x84F88C slot 0x94, evidence docs/evidence/572960.md).

Vanilla (exe disasm, listing in the evidence file): builds an empty local
std::list<LONG> (VC6: ctor NewNode 0x55BB90 sentinel at 0x572990), draws one
d4 (rand 0x7E8160 at 0x5729a1, (rand&0x80000003 signed fixup)+1 -> 1..4),
then walks &targets (VC6 list: head at arg+4, nodes {next,prev,val}): per
element CGameObjectArray::GetShare 0x599A50 (0x5729f4, game=[0x8cf6dc]
+0x1c54, array +0x372c, THREAD_ASYNCH byte [0x851873], INFINITE); non-SUCCESS
[0x85186c] -> advance WITHOUT ReleaseShare; GetObjectType vcall [edx+4]
(0x572a0b) != byte [0x84c507] (TYPE_SPRITE) -> ReleaseShare 0x599E70 +
advance; sprite: KEPT FIRST -- CircularLinkedList_InsertNewNodeAfter
0x5371C0 (0x572a44, 3 stack args, ecx=&localList) which allocates the node
via operator new 0x7FC95B (push 0xc, caller-pops) -- then IcewindMisc::
IsAnimal 0x584B50 (0x572a4a, direct cdecl: vcall [vptr+0x10] =
CGameObject::GetAIType 0x44CB60 `lea eax,[ecx+0x20]`, byte [+5] =
CAIObjectType::m_nGeneral vs [0x847c47] G_ANIMAL); TRUE -> count++ and
count == d4 -> stop path: ReleaseShare current, then base
CProjectileArea::ApplyToTargets 0x5701B0 DIRECT with &localList (0x572ac7);
otherwise (non-animal or animal before the Nth) ReleaseShare + advance --
every sprite is released exactly once and all sprites before the Nth animal
are struck too.  After the walk the local list dtor (unlink walk +
operator delete 0x7FC984 per node + sentinel delete) -- the exe frees k+1
blocks vs ours' k (VC6 ctor allocates the sentinel, MSVC2022 embeds it),
inline_ok on both sides, c4c0830 precedent.  NO trailing extra release on
this row (verified against the listing tail: the base call at 0x572ac7
flows straight into the dtor unlink at 0x572acc) -- unlike HoldMonster
0x572C60, whose stop path releases once more after the strike.

Ours (src/CProjectileArea.cpp:963): same shape arm-for-arm -- d4 from
rand() (compat iwd2r_rand), GetShare/ReleaseShare out of line on the same
drifted offsets (game [chitin+0x17EC], array +0x3690), GetObjectType vcall
on the fake vtable slot +4, affected.push_back BEFORE IsAnimal (src:986
vs src:988), stop = release + break, base direct, std::list<LONG>
(push_back -> ??2 per keep).

Compared surface: the d4 draw (1 call), the GetShare/GetObjectType/
ReleaseShare walk sequences (walk order, per-target ids and object
identity, miss = no ReleaseShare, non-sprite = release only, break after
the Nth animal), the base call (this + masked list&).  IsAnimal and
GetAIType run REAL and unstubbed on both sides -- the general byte is
seeded at [GetAIType(pobj) + 5] with the per-side return offset (exe
0x44CB60 `lea eax,[ecx+0x20]` -> pobj+0x25; ours 0x598360 `lea 0x24(%ecx)`
-> pobj+0x29; m_nGeneral is +5 on both: exe 0x584B50 `mov dl,[eax+5]`,
ours 0x86DED0 `movzbl 0x5(%eax)`), so branch decisions come from
real code with real per-target data.  The kept list itself is not
observable: NewNode/operator-new/??2 and operator delete are inline_ok
(VC6-vs-MSVC2022 list machinery; the exe's InsertNewNodeAfter runs REAL on
the prefab nodes and links them in dropped stack memory), the base call's
list& arg is masked -- kept-list membership is pinned by
tests/test_visual_projectiles.cpp instead.  Kept nodes are prefabricated
as a full 8-ring (next at slot0, prev at slot4) in the dropped stack
region so the exe's real insert + dtor unlink walk terminate fault-free
for any k<=8 (the unwalked prefab tail is inline_ok/dropped).

MEASURED (oracle emu, 2026-12-03): EQUAL, all 16 sets.  First run exposed a
case-authoring bug, not a port bug: the fixture's vtable slot +0x10 had been
seeded with IsAnimal itself (adapted from ai_orig without noticing that key
means GetAIType), so IsAnimal's vcall called IsAnimal recursively -- the
nested entry read a return address as `this` and every set that reaches the
animal test died UC_ERR_READ_UNMAPPED at eip=0x584b56 (3 EQUAL sets were
exactly the zero-IsAnimal ones); reverting ai_* to the side's real
CGameObject::GetAIType (the vcall target; the body calls IsAnimal DIRECT so
it needs no entry) fixed it.  Observable surface confirmed live with the
arms firing: set15-six-mixed calls 17/17 (1 rand + 5x GetShare/GetObjectType
/ReleaseShare walk + stop release + base -- the walk stops after the 3rd
animal, target 6 never GetShare'd) icount 637/584; set4-two-animal-d4-1
calls 5/5 (break after target 1: target 2 not visited; the inline_ok
operator new right after GetObjectType confirms insert-BEFORE-IsAnimal);
set9-miss-mid calls 9/9 (miss = no GetObjectType, no ReleaseShare on the
missed id, walk continues); set8-miss-all 4/4; set14-living-before 11/11
(humanoid + undead kept before the only animal, stop at t3); ret void 0/0
everywhere.  writes kept 0/0 on every set -- every in-run store lands in
the dropped stack region (walk spills, real InsertNewNodeAfter linking,
list dtor unlink), so equality rests on the call log exactly as the
compared-surface paragraph states.
"""

import struct

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C}
OURS_OFF = {'game_in_chitin': 0x17EC, 'array': 0x3690}
# per-side CGameObject::GetAIType return offset (measured in the binaries;
# c573290 discovery): exe 0x44CB60 `lea eax,[ecx+0x20]`, ours 0x598360
# `lea 0x24(%ecx)` -- the header comment /* 0020 */ does not match ours'
# compiled layout.  m_nGeneral is +5 from the returned reference on BOTH
# sides (exe 0x584B50 mov dl,[eax+5]; ours 0x86DED0 movzbl 0x5(%eax)).
AI_RET = {'orig': 0x20, 'ours': 0x24}
IDS = (0x11, 0x22, 0x33, 0x44, 0x55, 0x66)
N_POBJ = 6                     # fixture sprites; targets never exceed this

CASE = {
    'name': 'CProjectileHoldAnimal::ApplyToTargets',
    'short': 'HoldAnimal::ApplyToTargets',
    'exe': 0x572960,
    'ours': ('map', '?ApplyToTargets@CProjectileHoldAnimal@@UAEXAAV?$'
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
    # = the side's REAL CGameObject::GetAIType, which IsAnimal's vcall
    # dispatches) and the general byte at [GetAIType(this) + 5] =
    # m_typeAI.m_nGeneral, per-side offset -- read by the side's real
    # IsAnimal (exe 0x584B50, called DIRECT by the body at 0x572a4a;
    # ours' IcewindMisc::IsAnimal 0x86DED0 via its own compiled call).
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
    # m_nGeneral values: 1 humanoid, 2 ANIMAL, 4 undead, 255 monster
    # empty targets: draw still happens, walk skipped
    'set1-empty':            dict(rand=0, generals=()),
    # no animal at all (humanoid/undead/monster): walk exhausts, all kept
    'set2-no-animal':        dict(rand=2, generals=(1, 4, 255)),
    # single animal, d4=1: keep -> count==1 -> stop immediately
    'set3-d4-1-single':      dict(rand=0, generals=(2,)),
    # two animals, d4=1: break after target 1, target 2 never visited
    'set4-two-animal-d4-1':  dict(rand=0, generals=(2, 2)),
    # d4=2, humanoid before the 2nd animal: t1 kept too, t3 stops
    'set5-nth-mid':          dict(rand=1, generals=(1, 2, 2, 2)),
    # d4=4 but only 2 animals: walk exhausts, both kept
    'set6-d4-exceeds':       dict(rand=3, generals=(2, 2)),
    # three animals, d4=3: stop exactly at the third
    'set7-all-animal-d4-3':  dict(rand=2, generals=(2, 2, 2)),
    # GetShare misses everything: no GetObjectType, no release at all
    'set8-miss-all':         dict(rand=1, generals=(2, 2), gs='miss'),
    # miss mid-walk: t2 skipped without release, t3 still processed
    'set9-miss-mid':         dict(rand=2, generals=(2, 2, 2), miss_at=1),
    # first target nonsprite (release only), second animal stops at d4=1
    'set10-nonsprite-first': dict(rand=0, generals=(2, 2),
                                  got_rets=(0x30, 0x31)),
    # nonsprite everywhere: every target released, none kept, no IsAnimal
    'set11-nonsprite-all':   dict(rand=0, generals=(2, 2), objtype=0x30),
    # d4=4, non-animal interleave: walk exhausts, all four kept
    'set12-d4-4-exhaust':    dict(rand=3, generals=(1, 2, 255, 2)),
    # nonsprite mid-walk then animal, d4=2: t3 stops, t4 unvisited
    'set13-mixed-mid':       dict(rand=1, generals=(2, 2, 2, 1),
                                  got_rets=(0x31, 0x30, 0x31, 0x31)),
    # humanoid + undead before the only animal (d4=1): all three struck
    'set14-living-before':   dict(rand=0, generals=(1, 4, 2)),
    # six targets, d4=3: stops after the 3rd animal (t5), t6 unvisited
    'set15-six-mixed':       dict(rand=2, generals=(2, 1, 2, 255, 2, 2)),
    # nonsprite then animal, d4=2: walk exhausts with one kept
    'set16-nonsprite-exhaust': dict(rand=1, generals=(1, 2),
                                    got_rets=(0x30, 0x31)),
}
