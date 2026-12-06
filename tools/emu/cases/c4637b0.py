"""0x4637B0 CGameAIBase::ClearAllActions() -> SHORT -- walk the area vert
sort, share each id, tell every other object to stop.

exe (end 0x463b23, listing /tmp/task-89-t3b5/x4637B0.txt; ours
src/CGameAIBase.cpp:6815, evidence docs/evidence/4637B0.md).  Shape,
verified instruction-by-instruction against the listing: empty list
(`mov eax,[ebp+0x12]` m_pArea@0x12; `mov eax,[eax+0x99a]` =
m_lVertSort@0x992 + 8 = CList m_pNodeTail; test -> je 0x463b07) returns
word ds:0x8485C4 (ACTION_DONE, 0xffff) with ZERO calls.  Loop head
0x463adc: GetPrev (node pPrev@4 advances, data@8 = the id; self id
`cmp ebx,[ebp+0x5c]` m_id@0x5C -> je loop head, NO GetShare).  GetShare
0x599A50: ecx=[0x8cf6dc]+0x1c54 game (chitin m_pObjectGame inline), then
lea ecx,[eax+0x372c] (m_cObjectArray), push -1 (INFINITE), push &pObject
(esp+0x18 slot), push byte [0x851873] (THREAD_ASYNCH, 0), push id;
`cmp al, byte [0x85186c]` (SUCCESS) jne -> loop head with NO
ReleaseShare.  Type via `mov eax,[ecx]; call [eax+4]` (GetObjectType,
vtable slot +4 on BOTH images -- ours src/CGameObject.h:42): 1
(TYPE_AIBASE) or 0x31 (TYPE_SPRITE) pass, anything else jumps 0x463aba =
ReleaseShare 0x599E70 with no messages.  Pass: operator new(0xc)
0x7fc95b -> CMessageClearActions ctor 0x45dea0 ([msg]=vtable, +4
this->m_id, +8 pObject->m_id; NULL new skips the ctor but AddMessage
still runs with NULL), AddMessage 0x4f7500 via lea ecx,[chitin+0x4980]
(inlined m_cMessageHandler); then new(0xe2) = CMessage (+0xc) + CAIAction
(stride 0xd6): 3x CAIObjectType ctor 0x40ae80, CAIAction temp ctor
0x403a40/dtor 0x403b40, ctor at [esi+0xc] 0x463a04, operator= 0x405090,
5x CString_Destruct 0x7fcc1a behind `test al,1`; AddMessage#2 0x463ab5;
ReleaseShare 0x463aba (shared by the type-fail jump AND the message
fallthrough -- release happens outside the type-if, matching ours
src/CGameAIBase.cpp:6846).  The pObject!=NULL guard (0x46385f je
0x4638b8) skips ONLY the ClearActions message -- dead code in practice
(GetShare SUCCESS always stores a pointer) and unreachable through the
stub (a SUCCESS ret without a rets_write would leave both sides'
uninitialized locals garbage), so it is documented, not driven.

Stubbed:
    IAT lstrlenA   orig-only inline_ok bind of the unbound IAT slot
                   0x84713c (unicorn loads the raw file, the real loader
                   resolves it; ret 0 = lstrlenA on the empty fixture
                   string, see build())
    operator new   bump_new (set new_null -> plain ret 0 -> both sides
                   run AddMessage(NULL, 0) twice, no heap writes)
    AddMessage     NOT inline_ok: its args are the observable (handler
                   `this` + message pointer); everything between the two
                   calls (CMessage ctors, CAIObjectType/CAIAction ctors,
                   operator=, CString dtors) runs REAL and unwatched on
                   both sides, so the call list is GetShare/GetObjectType/
                   AddMessage x2/ReleaseShare in the same order.
    GetShare       rets per node (hit -> SUCCESS 0 + rets_write THROUGH
                   the &pObject stack slot; miss -> 2, no release on
                   either side -- verified 0x463ae0 vs ours' continue)
    ReleaseShare   plain ret 0, args are the observable
    GetObjectType  fake-vtable stub at STUB_PAGE+0x800 (pobj vtable slot
                   +4); per-node rets

The GetShare &pObject pointer arg is MASKED (pointer-vs-pointer compiled
representation: exe keeps pObject at [esp+0x18] inside the SEH frame,
ours at an ebp slot) and the shared pointer is delivered by the stub's
own write THROUGH that pointer, so both sides read the same fixture; the
flag arg is masked to 0xff because the exe pushes full edx with only dl
= [0x851873] defined.  ours' real accessors (GetObjectGame CBaldurChitin
.cpp:2431 = pure read, GetObjectArray CInfGame.cpp:12179 = pure &member,
GetMessageHandler = pure &member) run unwatched.

Layout reconciliation (setup only, per c467900): inputs written at each
side's own offsets (CGameArea m_lVertSort exe 0x992 via src comment /
ours via iwd2r.pdb; both CList flavors keep the VC6 vptr@0,
head@4, tail@8 shape, so the tail pointer sits at list+8 on both sides
and hand-built 12-byte nodes {pNext, pPrev, data} walk identically);
the fake chitin is placed per side as BLK_LO+0x2000+(0x4980-handler) so
BOTH handlers land on one address (exe +0x4980; ours m_cMessageHandler
read LIVE from the build PDB -- c467a80 pattern) and the
AddMessage `this` compares equal; the game pointer is seeded into the
chitin at each side's own m_pObjectGame offset (exe +0x1c54 via src
comment, ours via iwd2r.pdb) shifted by m_cObjectArray exe 0x372c -
ours' PDB-read offset (0x50 at time of writing) so both sides pass the
same array address into GetShare/ReleaseShare.  CGameObject::m_id per
side comes from class_layout's own ctx['off'] (exe +0x5c / ours +0x64).
All ours-side offsets were hard-coded 2026-12-03 values until main's
CBaldurChitin/CInfGame gained members (m_cMessageHandler 0x45b0 ->
0x49d0, m_cObjectArray 0x3690 -> 0x36dc) and every call-arg cell DIFFed
(fixture rot, measured 2026-12-06) -- hence the live reads.  History:
that first pdb read WAS stale for m_cMessageHandler (+0x14, bytes won
then); the current build's pdb agrees with ours' compiled accessor
again, and a future stale-pdb regression now fails loudly in the call
args instead of silently passing.

KNOWN-DIVERGENCE (full-pass sets type1-full / type49-full /
boundary-id-max-full / multi-node-full, kept on purpose): when the type
check passes both sides emit BOTH messages into bump-heap blocks, and
the payload layout diverges -- CAIObjectType stride ours 64 (0x40) vs
exe 60 (0x3c), CAIAction ours 228 (0xe4) vs exe 214 (0xd6)
(CMessageAddAction 0xf0 vs 0xe2, iwd2r.pdb vs this listing), plus ours'
compat string members vs VC6 CString.  final_state compares heap blocks
per address, so bytes from msg+0xc onward differ -> permanent DIFF.
CAIObjectType/CAIAction are Bart's-lane classes: recorded, NOT copied,
and NOT masked away -- stubbing the payload constructors to force an
EQUAL would step around exactly the difference the brief says to
record.  Everything before msg+0xc (vtable zap, caller/target ids) and
every branch arm around the payload (empty, self-skip, share-miss,
type-fail, new-null) is EQUAL.

MEASURED (oracle emu, 2026-12-06): 9 EQUAL + the four documented DIFFs
above (calls 5/5 everywhere on the full sets; only the heap payload
write sequence diverges); see docs/evidence/4637B0.md.
"""

import struct

VT_BASE = 0x800
EXE_OBJARR = 0x372C        # CInfGame m_cObjectArray, exe inline `lea ecx,[eax+0x372c]`
EXE_HANDLER = 0x4980       # CBaldurChitin m_cMessageHandler, exe inline `lea ecx,[chitin+0x4980]`

CASE = {
    'name': 'CGameAIBase::ClearAllActions',
    'short': 'CGameAIBase::ClearAllActions',
    'exe': 0x4637B0,
    'ours': 'CGameAIBase::ClearAllActions',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_pArea', 'm_id'),
    'field_mapped': False,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@'
                          'QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@'
                              'QAEEHEI@Z'),
    },
    'returns': 'u16',
    'vptr_norm': True,
}

_GEO = {}           # side -> {mpgame, handler, lvert} offsets


def _geo(side, pe):
    """CBaldurChitin m_pObjectGame / m_cMessageHandler, CInfGame
    m_cObjectArray and CGameArea m_lVertSort, per side (exe: src
    /* XXXX */ comments, vanilla literals that never rot; ours: the
    build PDB, read live -- c467a80 pattern -- so a main-side layout
    move cannot silently keep stale constants: the fixture lands the
    shared addresses wrong and the call-arg cells DIFF loudly)."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            ch = layout.exe_offsets_dir('CBaldurChitin', src)
            _GEO[side] = {'mpgame': ch['m_pObjectGame'],
                          'handler': ch['m_cMessageHandler'],
                          'lvert': layout.exe_offsets_dir(
                              'CGameArea', src)['m_lVertSort']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            ch = layout.our_offsets(pdb, 'CBaldurChitin')
            _GEO[side] = {'mpgame': ch['m_pObjectGame'][0],
                          'handler': ch['m_cMessageHandler'][0],
                          'objarr': layout.our_offsets(
                              pdb, 'CInfGame')['m_cObjectArray'][0],
                          'lvert': layout.our_offsets(
                              pdb, 'CGameArea')['m_lVertSort'][0]}
    return _GEO[side]


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x1000)               # fake CGameArea
    game = blk_alloc(0x10)
    pobj = blk_alloc(0x100)                # fake shared CGameObject
    vtbl = blk_alloc(0x100)
    nodes = [blk_alloc(12) for _ in inp.get('nodes', [])]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    geo = _geo(side, pe)
    off = ctx['off'][side]

    # fake chitin placed so BOTH handlers land on BLK_LO+0x2000+0x4980
    # (exe inlines lea ecx,[chitin+0x4980]; ours' GetMessageHandler
    # returns & m_cMessageHandler at its own, PDB-read offset).  The
    # m_pObjectGame slot inside it is READ on both sides (exe inline,
    # ours real accessor), so the game pointer goes there, shifted on
    # ours so both object-array addresses agree (exe 0x372c inline vs
    # ours' own offset -- was a hard-coded GAME_SHIFT 0x9c until main's
    # CInfGame gained members and moved m_cObjectArray 0x3690 -> 0x36dc).
    chitin = BLK_LO + 0x2000 + (EXE_HANDLER - geo['handler'])
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    game_side = game + (EXE_OBJARR - geo['objarr'] if side == 'ours' else 0)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['mpgame'], struct.pack('<I', game_side))

    m.set_this(off['m_id'], struct.pack('<i', inp.get('id', 0x65)))
    m.set_this(off['m_pArea'], struct.pack('<I', area))

    # m_lVertSort: tail pointer at list+8 on both CList flavors; nodes
    # hand-built in the shared CNode shape {pNext, pPrev, data=id},
    # walked tail-first via pPrev.
    lvert = area + geo['lvert']
    for i, node in enumerate(nodes):
        prev = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', 0, prev,
                                         inp['nodes'][i]['id']
                                         & 0xFFFFFFFF))
    m.uc.mem_write(lvert + 8,
                   struct.pack('<I', nodes[0] if nodes else 0))

    # fake shared object: vtable with GetObjectType at slot +4 (both
    # images) and a seed m_id for the message ctors to read, at the
    # CGameObject::m_id offset class_layout resolved for THIS side
    # (exe 0x5c / ours 0x64 at time of writing).
    m.uc.mem_write(pobj, struct.pack('<I', vtbl))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', STUB_PAGE + VT_BASE))
    m.uc.mem_write(pobj + off['m_id'], struct.pack('<I', 0x66))

    if side == 'orig':
        # slot 0x84713c (.rdata RVA 0x44713c) is the UNBOUND IAT entry for
        # lstrlenA -- its file value 0x4a373c is the IMAGE_IMPORT_BY_NAME
        # descriptor RVA (hint WORD 0x0308 + "lstrlenA"), which the real
        # loader resolves at load time; unicorn maps the raw file, so the
        # exe's `call ds:0x84713c` (0x7fcd68, inside the VC6 CString assign
        # helper 0x7fcd57 that the CAIObjectType ctor chain uses for its
        # name members) would jump into the descriptor bytes and fault.
        # Resolve it as the loader would: the fixture string at 0x8c5cf8 is
        # empty, so ret 0 IS lstrlenA's answer for every call here.  The
        # exe's REAL ctor + CString chain still runs (helper is
        # NULL-guarded, 0x7fcd57 `test edi,edi`; 13 calls on type49-full)
        # -- only the length import is bound.  ours' ctor builds its
        # strings without any import, so this is orig-side only.
        m.add_stub({'name': 'IAT lstrlenA 0x84713c', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'action': 'plain' if inp.get('new_null') else 'bump_new',
                'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0})

    hits = [n for n in inp.get('nodes', []) if n.get('share') == 'h']
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          # &pObject masked (stack placement drift); the value arrives
          # via rets_writes THROUGH it.  flag masked to 0xff: the exe
          # pushes full edx, only dl = THREAD_ASYNCH is defined.
          'arg_masks': [None, None, 0xFF, 0, None]}
    if hits:
        gs['rets'] = [0] * len(hits)
        gs['rets_writes'] = [[(2, [pobj])] for _ in hits]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + VT_BASE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 5},
                **({'rets': [n['type'] for n in hits]} if hits else {})})
    return m


def _n(share, nid, ntype):
    return {'id': nid, 'share': share, 'type': ntype}


SETS = {
    # empty m_lVertSort -> ACTION_DONE, zero calls
    'empty-list': {},
    # only entry is this object's own id -> skipped WITHOUT GetShare
    'self-id-skip': dict(id=0x65, nodes=[_n('m', 0x65, 0)]),
    # GetShare != SUCCESS -> loop head, NO ReleaseShare (0x463ae0 vs ours)
    'share-miss': dict(nodes=[_n('m', 0x1001, 0)]),
    # shared but type 5 -> GetShare + GetObjectType + ReleaseShare
    'type-fail': dict(nodes=[_n('h', 0x1001, 5)]),
    # type 0 fails the dec/sub dispatch on the exe and == on ours alike
    'type-fail-zero': dict(nodes=[_n('h', 0x1001, 0)]),
    # type pass with operator new returning NULL: AddMessage(NULL, 0)
    # twice, no heap writes
    'new-null': dict(nodes=[_n('h', 0x1001, 49)], new_null=True),
    # full pass, TYPE_SPRITE: both messages allocated -> DOCUMENTED DIFF
    'type49-full': dict(nodes=[_n('h', 0x1001, 49)]),
    # full pass, TYPE_AIBASE -> DOCUMENTED DIFF
    'type1-full': dict(nodes=[_n('h', 0x1002, 1)]),
    # boundary id 0x7fffffff through the full path -> DOCUMENTED DIFF
    'boundary-id-max-full': dict(id=1,
                                 nodes=[_n('h', 0x7FFFFFFF, 49)]),
    # negative ids: this m_id = -1, entry -2, type fail -> EQUAL
    'neg-id-type-fail': dict(id=-1, nodes=[_n('h', -2, 5)]),
    # entry id 0 (data 0 is not a NULL position) -> share miss
    'zero-id-miss': dict(nodes=[_n('m', 0, 0)]),
    # two nodes: tail type-fail (release, no messages), then head share
    # miss -- exercises the pPrev continuation
    'multi-node-walk': dict(nodes=[_n('h', 0x2001, 5),
                                   _n('m', 0x2002, 0)]),
    # tail full pass (DOCUMENTED DIFF), head type-fail -> walk continues
    # after allocations
    'multi-node-full': dict(nodes=[_n('h', 0x3001, 49),
                                   _n('h', 0x3002, 5)]),
}
