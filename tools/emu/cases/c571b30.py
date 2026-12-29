"""0x571B30 CProjectileCircleOfDeath::ApplyToTargets(&targets) -- Circle of
Death target filtering (vtable 0x84F448 slot 0x94, called from
CProjectileArea::AIUpdate 0x56FAF0; evidence docs/evidence/571B30.md).

Vanilla (exe disasm, listing in the evidence file): builds an empty local
std::list<LONG> (VC6: ctor NewNode 0x55BB90 sentinel at 0x571b62), calls
the budget helper sub_571A60 0x571A60 once (0x571b75, ecx=this -> ebx),
then walks &targets (VC6 list: head at arg+4, nodes {next,prev,val}):
budget<=0 gate at each iteration (0x571b8d, signed jle), per element
CGameObjectArray::GetShare 0x599A50 (0x571bb7, game=[0x8cf6dc]+0x1c54,
array +0x372c, THREAD_ASYNCH byte [0x851873], INFINITE); non-SUCCESS
[0x85186c] -> advance WITHOUT ReleaseShare (0x571bc3 jne 0x571c67);
GetObjectType vcall [edx+4] (0x571bcf) != 0x31 (TYPE_SPRITE) ->
ReleaseShare 0x599E70 + advance; sprite: eax = zero-extended byte
[ecx+0x966] (m_derivedStats +0x920, m_nLevel +0x46, read DIRECTLY --
inlined accessors, no flag pick); level > budget (signed jg) OR > 9 ->
ReleaseShare + advance; else KEPT: budget -= level, NewNode + caller-side
linking ([esi+4]=eax, [newnode->prev]=eax) + SetP1ToP2 0x517000 (val=id,
runs REAL unstubbed, cdecl caller-pops: add esp,8 at 0x571c3a right
before the counter read -- callee-pops would desync esp through the
loop) -- then ReleaseShare always;
advance [ebp]; after the walk base CProjectileArea::ApplyToTargets
0x5701B0 DIRECT with &localList (0x571c80), local list dtor (unlink +
operator delete 0x7FC984 per node) and the sentinel delete -- the exe
frees k+1 blocks vs ours' k (VC6 ctor allocates the sentinel, MSVC2022
embeds it): operator delete is inline_ok on both sides, same c4c0830
asymmetry precedent.

Ours (src/CProjectileArea.cpp:918): same shape arm-for-arm -- budget from
sub_571A60 (real out-of-line, stubbed here), GetShare/ReleaseShare out of
line through real GetObjectGame/GetObjectArray on OUR layout (seed seams
resolved live from the build PDB, task-76b layout rule -- the frozen
0x17EC/0x3690/0x954 landing literals drifted with the MFC CList /
CCriticalSection / CArray moves and made ours read an unseeded zero
level byte -> budget never decremented -> walk-all), GetObjectType vcall
on the fake vtable slot +4, GetLevel() = &m_derivedStats (live offset)
+ m_nLevel (+0x46, same both sides) (no flag pick on either side),
std::list<LONG> push_back (??2 per keep) and base ApplyToTargets direct.

Compared surface: budget helper (1 call), the GetShare/GetObjectType/
ReleaseShare walk sequences (walk order, ids, per-target object
identity, miss = no ReleaseShare, budget-exhaustion break), the base
call (this + masked list&).  The KEPT LIST ITSELF is not observable:
NewNode/??2 and operator delete are inline_ok (VC6-vs-MSVC2022 list
machinery), SetP1ToP2 runs real writing into the dropped stack region,
and the base call's list& arg is masked -- kept-list membership is
pinned by tests/test_visual_projectiles.cpp instead.  Kept nodes are
prefabricated as a full 8-ring (next at slot0, prev at slot4) in the
dropped stack region so the exe's real caller-side linking and dtor
unlink walk terminate fault-free for any k<=8 (unwalked prefab tail is
harmless: every extra node unlink+delete is inline_ok/dropped).

MEASURED (oracle emu, 2026-12-03): EQUAL, all 16 sets, first run after the
bump-area trim (chitin block removed -- g_pBaldurChitin is pointed at the
free dword game+8 so [chitin+off] reads through mapped memory; BLK usable
span is 32K).  Observable surface confirmed live: set16-six-kept calls
20/20 (budget 1 + 6x GetShare/GetObjectType/ReleaseShare + base, the
NewNode/??2 keeps inline_ok) icount 622/679; set9-break-mid calls 8/8
(GetShare stops after the budget break); set12-miss-mid calls 9/9 (miss =
no GetObjectType, no ReleaseShare on the missed id); ret void 0/0
everywhere.  writes kept 0/0 on every set -- every in-run store lands in
the dropped stack region (walk spills, local-list linking, SetP1ToP2),
so equality rests on the call log exactly as the compared-surface
paragraph states; the exe-side dtor walks the prefab ring and frees
k+1..k+9 inline_ok operator deletes (k=0 frees 10) against ours' k --
the c4c0830 asymmetry, harmless in dropped memory.
"""

import struct
from pathlib import Path

EXE_OFF = {'game_in_chitin': 0x1C54, 'array': 0x372C, 'derived': 0x920}
# ours-side seams are resolved live in build() from the build PDB
# (task-76b layout rule) -- never hard-coded.
LEVEL_IN_STATS = 0x46          # CDerivedStats::m_nLevel, same on both sides
IDS = (0x11, 0x22, 0x33, 0x44, 0x55, 0x66)
N_POBJ = 6                     # fixture sprites; targets never exceed this

CASE = {
    'name': 'CProjectileCircleOfDeath::ApplyToTargets',
    'short': 'CoD::ApplyToTargets',
    'exe': 0x571B30,
    'ours': ('map', '?ApplyToTargets@CProjectileCircleOfDeath@@UAEXAAV?$'
             'list@HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': None,        # budget helper is stubbed; nothing reads `this`
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'budget_orig': 0x571A60,
        'budget_ours': ('map', '?sub_571A60@CProjectileCircleOfDeath@@QAEHXZ'),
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
        'nn_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z'],
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    if side == 'orig':
        off = EXE_OFF
    else:
        # task-76b layout rule: ours' real GetObjectGame / GetObjectArray /
        # GetDerivedStats walk OUR memory, so the seed offsets must match the
        # current build -- resolved live from the build PDB, never frozen
        # (c509730 / fa1b88edb precedent; the frozen 0x17EC / 0x3690 / 0x954
        # landing literals drifted with the MFC CList / CCriticalSection /
        # CArray layout moves).
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {'game_in_chitin': layout.our_offsets(
                   pdb, 'CBaldurChitin')['m_pObjectGame'][0],
               'array': layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0],
               'derived': layout.our_offsets(
                   pdb, 'CGameSprite')['m_derivedStats'][0]}
    # bump-area budget: BLK usable span is 32K (machine.blk_alloc asserts
    # < SENT['anim']), so no chitin block -- only [chitin+off] is ever
    # dereferenced, and pointing g_pBaldurChitin at a free dword inside the
    # game block supplies it (sizes IDENTICAL per side so fixture addresses
    # meet after _norm).
    this = blk_alloc(CASE['this_size'])
    lst = blk_alloc(0x40)
    game = blk_alloc(0x3740)                    # spans both sides' array offset
    # sprite block must hold the level byte on BOTH sides: exe 0x966,
    # ours live m_derivedStats(0x978)+0x46 = 0x9BF (sizes identical per
    # side so fixture addresses meet after _norm)
    pobjs = [blk_alloc(0x9C0) for _ in range(N_POBJ)]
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

    # sprite fixtures: fake vtable (slot +4 = CGameObject::GetObjectType)
    # and the level byte at this side's derived-stats m_nLevel offset --
    # exe reads pobj+0x966 directly, ours at its live m_derivedStats +0x46.
    levels = inp['levels']
    for i, po in enumerate(pobjs):
        lv = levels[i] if i < len(levels) else 0
        m.uc.mem_write(po, struct.pack('<I', po + 0x10))
        m.uc.mem_write(po + 0x14, struct.pack('<I', addrs['got_' + side]))
        m.uc.mem_write(po + off['derived'] + LEVEL_IN_STATS,
                       struct.pack('<B', lv))

    # input list (VC6 and MSVC2022 nodes share the {next,prev,val} shape;
    # one physical chain serves both sides via the lref trick)
    anchor = lst + 0x20                 # sentinel node, OFF the head slot
    m.uc.mem_write(lst + 4, struct.pack('<I', anchor))
    m.uc.mem_write(lst + 8, struct.pack('<I', len(levels)))
    nodes = []
    for i in range(len(levels)):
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
    # caller-side linking and dtor unlink overwrite the same values
    # idempotently; any k<=8 walks fault-free, the tail is inline_ok)
    s = STACK_LO + 0x1000
    ns = [s + 0x20 * (i + 1) for i in range(8)]
    m.uc.mem_write(s + 0, struct.pack('<I', ns[0]))     # sentinel next
    m.uc.mem_write(s + 4, struct.pack('<I', ns[-1]))    # sentinel prev
    for i, n in enumerate(ns):
        m.uc.mem_write(n + 0, struct.pack('<I', ns[i + 1] if i + 1 < 8 else s))
        m.uc.mem_write(n + 4, struct.pack('<I', s if i == 0 else ns[i - 1]))

    # budget helper sub_571A60 (its own GetShare probe is out of scope)
    m.add_stub({'name': 'CProjectileCircleOfDeath::sub_571A60', 'kind': 'code',
                'addr': addrs['budget_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['budget']}})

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
        gs['rets'] = [2 if i == idx else 0 for i in range(len(levels))]
        gs['rets_writes'] = [[(2, [pobjs[i]])] if i != idx else []
                             for i in range(len(levels))]
        gs['default'] = {'ret': 0}
    elif inp.get('gs') == 'miss':
        gs['default'] = {'ret': 2}       # non-SUCCESS: advance, no release
    else:
        gs['rets'] = [0] * len(levels)
        gs['rets_writes'] = [[(2, [pobjs[i]])] for i in range(len(levels))]
        gs['default'] = {'ret': 0}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp.get('objtype', 0x31)}})

    # kept-list allocation: exe VC6 NewNode(this=&list, prev, tracker),
    # callee pops its 8 (caller's add esp,8 cleans SetP1ToP2 instead);
    # ours' std::list push_back uses operator new, cdecl caller-pops.
    # inline_ok: VC6 vs MSVC2022 list machinery is out of scope.
    if side == 'orig':
        m.add_stub({'name': 'VC6 std::list NewNode', 'kind': 'code',
                    'addr': addrs['nn_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'rets': [s] + ns, 'default': {'ret': 0}})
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
    # empty targets: budget still probed, walk skipped
    'set1-empty':          dict(budget=5, levels=()),
    # budget gates: 0 and negative (signed jle) -> no walk
    'set2-budget0':        dict(budget=0, levels=(3,)),
    'set3-budget-neg':     dict(budget=-1, levels=(3,)),
    # single keep (0 < level < budget, <= 9)
    'set4-keep':           dict(budget=5, levels=(3,)),
    # level 0: kept, budget unchanged
    'set5-level0':         dict(budget=5, levels=(0,)),
    # boundary: level == 9 == budget -> kept, budget lands 0
    'set6-level9-budget9': dict(budget=9, levels=(9,)),
    # level 10 > 9 -> release + skip despite budget
    'set7-level10':        dict(budget=12, levels=(10,)),
    # level > budget -> release + skip
    'set8-above-budget':   dict(budget=3, levels=(5,)),
    # budget exhausts mid-walk (3+3=6): t3/t4 never GetShare'd
    'set9-break-mid':      dict(budget=6, levels=(3, 3, 3, 9)),
    # level == budget on the SECOND element: keep then break
    'set10-eq-boundary':   dict(budget=6, levels=(3, 3)),
    # GetShare misses every element: no ReleaseShare at all
    'set11-miss-all':      dict(budget=5, levels=(3, 3), gs='miss'),
    # miss mid-walk: t2 skipped without release, t3 still processed
    'set12-miss-mid':      dict(budget=12, levels=(3, 3, 3), miss_at=1),
    # mixed gates: keep(3), keep(0), skip(10), keep(2)
    'set13-mixed-gates':   dict(budget=12, levels=(3, 0, 10, 2)),
    # non-sprite object type: level arm not entered, still released
    'set14-nonsprite':     dict(budget=5, levels=(3,), objtype=0x30),
    # level 0xFF: huge unsigned level -> release + skip
    'set15-level255':      dict(budget=5, levels=(0xFF,)),
    # six keeps: full rets chain, budget runs out exactly at the end
    'set16-six-kept':      dict(budget=6, levels=(1, 1, 1, 1, 1, 1)),
}
