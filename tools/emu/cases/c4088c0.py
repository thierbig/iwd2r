"""0x4088C0 CAIGroup::GroupSetTarget(LONG iObject), emulated against our
port (src/CAIGroup.cpp CAIGroup::GroupSetTarget, the LONG overload --
NOT the already-cased CPoint overload at 0x4063E0).

Shape (exe 0x4088C0..0x408E8x, decompile 4088C0.c; ours
?GroupSetTarget@CAIGroup@@QAEXH@Z): guard (exe re-tests the MFC count
at [this+0x12] == 0; ours tests the equivalent MFC IsEmpty head==NULL
-- identical on every consistent list, see Notes), build the CAIObjectType
target(iObject)/actee(-1) pair (real 11-arg convenience ctors on both
sides), then with count > 1: GetShare(iObject, THREAD_ASYNCH, &pSprite,
INFINITE) in a do-while that retries on SHARED(4)/DENIED(5); on
SUCCESS(0): actee.Set(pSprite->GetAIType()) (GetAIType is the CGameObject
virtual const-ref slot +0x10 on both images, dispatched through a planted
sprite vtable into a shared vstub returning a planted CAIObjectType blob),
actee.m_nInstance = -1, actee.m_sName = CString(""), GroupAction(
GROUPATTACK actee, TRUE, NULL) and GroupAction(ATTACK target, TRUE,
&leaderAction) with the CAIAction by-value blob on the stack, then
ReleaseShare(iObject, THREAD_ASYNCH, INFINITE); a non-SUCCESS exit of
the retry loop drives NO GroupAction and NO ReleaseShare.  With count
== 1: a single GroupAction(ATTACK target, TRUE, NULL).

Stub seams:
1.  GroupAction is stubbed on both sides (exe 0x404D00, ours map
    ?GroupAction@CAIGroup@@QAEXVCAIAction@@HPAV2@@Z) -- its real body
    walks the whole member list through GetShare/FeedBack and would
    multiply the blast radius.  thiscall, 56 stack args (0xD8 action
    blob = 54 dwords + override + leaderAction), pop 224.  The action
    blob cells are masked to 0 except cell 1 (mask 0xFFFF = the
    m_actionID word: GROUPATTACK vs ATTACK is the semantic payload of
    the row) -- the remaining blob bytes are exe-side stack garbage /
    image-local CString singleton pointers that no mask can compare
    across images; override is compared for real (TRUE); the
    leaderAction cell is compared on 'single' (NULL == NULL) and masked
    on the multi sets (&leaderAction is a per-frame stack address).
2.  GetShare / ReleaseShare (exe 0x599A50 / 0x599E70, ours map) are
    stubbed with the c405a10 contract: the THREAD_ASYNCH byte slot is
    masked 0xFF (ours loads the planted constant byte over a dirty
    ECX), the &ppObj slot is masked 0 (caller-stack address) and the
    stub delivers the sprite pointer into that slot via 'writes'; the
    CGameObjectArray receiver (game + 0x372C, ours' real GetObjectGame/
    GetObjectArray chain over the planted g_pBaldurChitin) is compared
    for real.  GetShare 'rets' scripts drive the retry loop (rets
    exhaust to SUCCESS 0) or a non-SUCCESS exit code 2.
3.  The virtual GetAIType: the exe and ours both dispatch through the
    sprite vtable slot +0x10 (CGameObject::GetAIType, virtual const
    CAIObjectType&).  Both sides' planted sprite vtables point the slot
    at one SHARED vstub address (STUB_PAGE+0x140, both images' calls
    land there), the stub has nargs 0 / arg_masks [0] (receiver masked
    -- it is the per-side sprite address) and returns the planted
    aiobj blob address (const ref), which both sides' real
    CAIObjectType::Set copies.  The aiobj blob is zeros except
    ea @+4, cls @+8 (=3, inside the exe Set jump-table range 1..11)
    and instance @+0xA, with m_sName @+0 NULL so the exe Set name tail
    and ours' CString assign both take the empty path (no alloc).
4.  Status byte constants (SUCCESS/SHARED/DENIED/THREAD_ASYNCH) are
    planted at both images' data addresses (exe 0x85186C/70/71/73,
    ours map statics) -- the exe reloads them around the retry loop.

Undriven: nothing reachable is left out -- the early-out (empty list),
the single-member arm (leaderAction NULL compared), the multi SUCCESS
path with two retry codes (GROUPATTACK then ATTACK with a masked
&leaderAction, ReleaseShare fired), and the multi non-SUCCESS bail
(no GroupAction / no ReleaseShare) are all driven.

Notes: the exe's first guard tests the list COUNT ([this+0x12]) while
ours' MFC IsEmpty() tests the list HEAD -- a semantic difference only
for a corrupt (head/count inconsistent) list, which no MFC operation
can produce, so the fixtures keep the list consistent and the guard
forms are documented here rather than forced apart.  Ours carries a
FIXME above the leaderAction construction (constructed just for the
call) -- that is a code-shape remark, not a behavior difference: both
sides build the ATTACK action and pass &leaderAction, which the masked
cell + compared actionID/override cells cover.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (decompile 4088C0.c / c405a10)
EXE_HEAD = 0xA          # CAIGroup m_memberList.m_pNodeHead
EXE_COUNT = 0x12        # CAIGroup m_memberList.m_nCount
EXE_CHITIN_GAME = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CAIGroup::GroupSetTarget(LONG)',
    'short': 'GroupSetTarget forwards ATTACK/GROUPATTACK to the group',
    'exe': 0x4088C0,
    'ours': ('map', '?GroupSetTarget@CAIGroup@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ga_orig': 0x404D00,
        'ga_ours': ('map', '?GroupAction@CAIGroup@@QAEXVCAIAction@@HPAV2@@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    spr = blk_alloc(0x10)
    sprvt = blk_alloc(0x20)
    aiobj = blk_alloc(0x3C)
    AIV = STUB_PAGE + 0x140     # shared GetAIType vstub (both images)
    count = inp['count']
    nodes = [blk_alloc(0x10) for _ in range(count)]
    b1 = blk_alloc(4)           # iObject (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('iObject', b1, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_pNodeHead'))
        count_rel = layout.nested_offset(
            pdb, 'CAIGroup', ('m_memberList', 'm_nCount'))
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_pad = EXE_ARRAY_OFF - \
            layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        head_rel, count_rel = EXE_HEAD, EXE_COUNT
        ch_game, game_pad = EXE_CHITIN_GAME, 0

    # member list: dummy node chain (this row only reads the count)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < count else 0
        m.uc.mem_write(node, pack('<II', nxt, 0x1000 + i * 0x11))
    m.uc.mem_write(this + head_rel, pack('<I', nodes[0] if count else 0))
    m.uc.mem_write(this + count_rel, pack('<I', count))

    # chitin -> game chain; ours' CInfGame pointer carries the pad so
    # its real GetObjectArray lands on the exe's inlined game+0x372C
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # sprite: fake vtable with GetAIType in slot +0x10 (shared vstub)
    m.uc.mem_write(sprvt + 0x10, pack('<I', AIV))
    m.uc.mem_write(spr, pack('<I', sprvt))

    # CAIObjectType blob handed back by the GetAIType vstub: zeros except
    # ea @+4, cls @+8 (exe Set jump-table range 1..11), instance @+0xA.
    # m_sName @+0 points at a planted MFC COW buffer (nRefs 1 >= 0, len 0)
    # so Set's m_sName operator=(const CString&) 0x7FCD07 share-check reads
    # a real header at ptr-0xC; the zero-length lane never allocates.
    strb = blk_alloc(0x20)
    cbuf = strb + 0x10
    ai = bytes(0x3C)
    ai = ai[:0] + pack('<I', cbuf) + ai[4:]
    ai = ai[:4] + bytes([inp['ea'], 0, 0, inp['cls']]) + ai[8:]
    ai = ai[:0xA] + pack('<i', inp['inst']) + ai[0xE:]
    m.uc.mem_write(aiobj, ai)
    m.uc.mem_write(strb + 4, pack('<iii', 1, 0, 0))

    # status byte constants the retry loop reloads every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.uc.mem_write(b1, pack('<I', inp['iobj'] & 0xFFFFFFFF))

    # leaderAction cell: compared on 'single' (NULL == NULL), masked on
    # the multi sets (&leaderAction is a per-frame stack address)
    la_mask = 0 if inp['la_cmp'] is None else None

    m.add_stub({'name': 'CAIGroup::GroupAction', 'kind': 'code',
                'addr': addrs['ga_' + side], 'conv': 'thiscall',
                'nargs': 56, 'pop': 224,
                # receiver; actionID word; 0xD8-8 blob bytes uncomparable;
                # override; leaderAction
                'arg_masks': [None, 0xFFFF] + [0] * 53 + [None, la_mask],
                'default': {'ret': 0}})

    gd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: ours loads the constant over a dirty ECX; &ppObj is
          # a caller-stack slot -- sprite delivered via writes
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [spr])], 'ret': 0}}
    if inp['gd'] is not None:
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': aiobj}})

    if side == 'orig':
        # exe-only kernel32 IAT kit for the CAIObjectType ctor's real
        # m_sName = "" assign (CString::operator=(LPCSTR) 0x7FCD57):
        # lstrlenA comes through __imp_lstrlenA 0x84713C and AssignCopy's
        # COW release arm uses the interlocked pair (c4091b0 kit).
        m.add_stub({'name': 'InterlockedIncrement', 'kind': 'iat',
                    'addr': 0x847138, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True,
                    'action': 'interlocked_inc'})
        m.add_stub({'name': 'InterlockedDecrement', 'kind': 'iat',
                    'addr': 0x847140, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True,
                    'action': 'interlocked_dec'})
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'inline_ok': True, 'action': 'strlen'})
    return m


W = dict(count=2, iobj=0x1234, ea=2, cls=3, inst=7, gd=None, la_cmp=None)

SETS = {
    # empty list: guard early-out on both sides, zero stub events
    'empty': dict(W, count=0),
    # single member: one GroupAction(ATTACK, TRUE, NULL); the NULL
    # leaderAction cell is compared for real
    'single': dict(W, count=1, la_cmp=0),
    # multi: GetShare retries SHARED(4) -> DENIED(5) then exhausts to
    # SUCCESS(0): GROUPATTACK then ATTACK(&leaderAction) + ReleaseShare
    'multi-retry': dict(W, gd=[4, 5]),
    # multi: retry loop exits with non-SUCCESS code 2: no GroupAction,
    # no ReleaseShare
    'multi-fail': dict(W, gd=[2]),
}
