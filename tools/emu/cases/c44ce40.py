"""0x44CE40 CGameAIBase::ClearAI(unsigned char a1) -- differential case.

exe body (iwd2.exe 0x44CE40, ours 0x4CD430 mirrors it instruction-shape for
instruction-shape): the incoming byte is never read (no [esp+4] load on
either side; the a1=7 set proves it). Both bodies make three virtual
dispatches through the planted vptr at this+0 -- ClearActions(FALSE) via
slot +0x6C, ApplyTriggers via +0xAC, SetCurrAction(&NULL_ACTION) via +0x90
(exe pushes 0x8C6118, ours pushes ?NULL_ACTION@CAIAction@@2V1@B 0xF238C0;
both statics read as 0xD6 all-zero bytes because the emu machine never runs
the ??__E dynamic initializers) -- then walk the pending-trigger list
embedded at this+0x42E (head +0x432, tail +0x436, count +0x43A): elem
[node+8], next [node]; a non-NULL elem is dropped with CAITrigger dtor
0x4043E0 (pinned src/CAITrigger.cpp:73) + operator delete 0x7FC984 on the
exe and ILT 0x40d3c3 -> ??1CAITrigger@@QAE@XZ 0x4952F0 + ??3@YAXPAXI@Z
(push 0x56 for elems, 0xC for list nodes) on ours. A NULL elem is skipped
by both (`test esi,esi; je` / ours `mov esi,[eax+8]; test; je`). RemoveAll
then empties the list: exe calls native CObList::RemoveAll 0x7FB278 on
this+0x42E -- with m_pNodeFree and the arena block (+0x43E/+0x442) planted
0 its body writes the five zero stores ours inlines (ours 0x4CD493..0x4CD4A9
zeroes head/tail/count at +0x432/+0x436/+0x43A only; the extra exe stores to
+0x43E/+0x442 land on already-zero planted cells -- c44d640 precedent -- and
the arena free is a NULL-guarded no-op); ours also deletes each list NODE in
the inline loop, which operator delete's inline_ok absorbs (exe folds node
freeing into the arena free). Tail: both sides copy the zero NULL_ACTION
static into m_curAction at this+0x476.. -- word +0 -> +0x476,
CAIObjectType::Set 0x40B6E0 (pinned src/CAIObjectType.cpp:858; ours ILT
0x41641e -> ?Set@CAIObjectType@@QAEXABV1@@Z 0x481050) x3 (+2/+0x3E/+0x7A ->
+0x478/+0x4B4/+0x4F0), dwords +0xB6/+0xBA/+0xBE/+0xCA/+0xCE/+0xD2 ->
+0x52C/+0x530/+0x534/+0x540/+0x544/+0x548, CString op= x2 (+0xC2/+0xC6 ->
+0x538/+0x53C) -- both through the real SetCurrAction call AND an inlined
repeat of the same copies (idempotent zero-over-zero writes; exe
0x45D190-adjacent inline, ours 0x4CD4C8..). SetCurrAction's decode tail
compares actionID against NO_ACTION -- exe word [0x847784] and ours
?NO_ACTION@CAIAction@@2FB 0xC9A844 both read 0 in the file image -- so the
short-circuit (`je`) skips the g_pBaldurChitin deref + NoDecodeList Find +
Decode on both sides. CString op= is stubbed on both sides: the zero static
has a NULL m_pchData header, so a real op= would fault reading [(0)-8], and
ours' op= 0x943CF0 is an iwd2r_compat:mfc_string.obj shim (COMPAT RULE --
stub, never rewrite); args are masked [None, 0] because the src pointers are
per-side image addresses (exe 0x8C61DA vs ours 0xF23982). ApplyTriggers is
stubbed on both sides (exe 0x45D6A0, pinned src/CGameAIBase.cpp:2874; ours
?ApplyTriggers@CGameAIBase@@UAEXXZ 0x4CC460): ours' body is deep machinery
(SEH frame + security cookie + g_pBaldurChitin walks) the machine cannot
execute; the stub records a matched zero-arg call lane on both sides
(c466f90 MakeUpper precedent). CAIAction/CAITrigger dtors form compared
stub pairs (both bodies action-less; ours reaches them via ILT thunks the
harness follows: 0x40d3c3 -> 0x4952F0, 0x41641e -> 0x481050,
0x40b712 -> 0x943CF0, 0x404f7f -> 0xC11C93). The queued-action list
embedded at this+0x412 (head +0x416, tail +0x41A, count +0x41E, nodeFree
+0x422, arena +0x426) is exercised through the real ClearActions(FALSE)
slot call, whose FALSE branch dtor+deletes every queued action; the
orig-only RemoveAt 0x7FB3E3 stub with machine.py's dynamic 'remove_at'
action records the unlink ours inlines (c44d640 doctrine verbatim). Node
layout pNext+0/pPrev+4/data+8; queued CAIAction blobs are 0xD6 bytes with
the actionID word at +0, pending CAITrigger blobs 0x56 bytes (content
unread -- dtor+delete stubbed). The synthetic CGameAIBase vtable is planted
at the same scratch address on both sides with per-side real slot values
(exe literals; ours via build-map symbols -- no ours-side literals);
slot +0x7C is ClearAI itself, unused by the body but planted for
completeness. Sets cover: empty lists, one/two pending triggers, a NULL
element (both skip dtor+delete but still unlink the node), a NULL element
mid-chain, queued-only (the ClearActions FALSE deletion path), both lists
populated, and the ignored-byte boundary a1=7.
"""

from struct import pack

EXE_CLEAR = 0x44CE40
EXE_CLEAR_ACTIONS = 0x44D640
EXE_SETCURR = 0x45D190
EXE_APPLYTRIG = 0x45D6A0
EXE_REMOVEAT = 0x7FB3E3
EXE_TRIGDTOR = 0x4043E0
EXE_DTOR = 0x403B40
EXE_DELETE = 0x7FC984
EXE_CSTRASSIGN = 0x7FCD07

CASE = {
    'name': 'CGameAIBase::ClearAI',
    'short': 'clear-ai',
    'exe': EXE_CLEAR,
    'ours': ('map', '?ClearAI@CGameAIBase@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'rm_orig': EXE_REMOVEAT,
        'at_orig': EXE_APPLYTRIG,
        'at_ours': ('map', '?ApplyTriggers@CGameAIBase@@UAEXXZ'),
        'tdtor_orig': EXE_TRIGDTOR,
        'tdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
        'dtor_orig': EXE_DTOR,
        'del_orig': EXE_DELETE,
        'dtor_ours': ('map', '??1CAIAction@@QAE@XZ'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'cop_orig': EXE_CSTRASSIGN,
        'cop_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ca_ours': ('map', '?ClearActions@CGameAIBase@@UAEXH@Z'),
        'sca_ours': ('map', '?SetCurrAction@CGameAIBase@@UAEXABVCAIAction@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x5A0)
    vtbl = blk_alloc(0xB0)
    ids = list(inp['queued'])
    qnodes = []
    qacts = []
    for _ in ids:
        qnodes.append(blk_alloc(0x10))
        qacts.append(blk_alloc(0xD6))
    pnodes = []
    ptrigs = []
    for present in inp['pend']:
        pnodes.append(blk_alloc(0x10))
        ptrigs.append(blk_alloc(0x56) if present else 0)

    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x5A0,
                [('a1', a1, 4, 'val')])

    # incoming byte; both bodies ignore it (the a1=7 set proves that)
    m.uc.mem_write(a1, pack('<B', inp['a1']))

    # synthetic CGameAIBase vtable: the three virtual dispatches resolve
    # through the planted vptr; slot values are the real per-side function
    # addresses so ClearActions and SetCurrAction run for real on both sides
    slots = {
        0x6C: EXE_CLEAR_ACTIONS if side == 'orig' else addrs['ca_ours'],
        0x7C: EXE_CLEAR if side == 'orig' else addrs[side],
        0x90: EXE_SETCURR if side == 'orig' else addrs['sca_ours'],
        0xAC: EXE_APPLYTRIG if side == 'orig' else addrs['at_ours'],
    }
    for off, val in slots.items():
        m.uc.mem_write(vtbl + off, pack('<I', val))
    m.uc.mem_write(this + 0, pack('<I', vtbl))

    # m_queuedActions embedded at this+0x412
    qcount = len(qnodes)
    m.uc.mem_write(this + 0x416, pack('<I', qnodes[0] if qnodes else 0))
    m.uc.mem_write(this + 0x41A, pack('<I', qnodes[-1] if qnodes else 0))
    m.uc.mem_write(this + 0x41E, pack('<I', qcount))
    m.uc.mem_write(this + 0x422, pack('<I', 0))   # m_pNodeFree
    m.uc.mem_write(this + 0x426, pack('<I', 0))   # arena block (NULL-safe)
    for off in (0x46A, 0x46C, 0x46E):             # tail sentinels
        m.uc.mem_write(this + off, pack('<H', 0x1234))
    for i, node in enumerate(qnodes):
        nxt = qnodes[i + 1] if i + 1 < qcount else 0
        prv = qnodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node + 0, pack('<I', nxt))
        m.uc.mem_write(node + 4, pack('<I', prv))
        m.uc.mem_write(node + 8, pack('<I', qacts[i]))
    for i, act in enumerate(qacts):
        m.uc.mem_write(act, pack('<H', ids[i]))

    # m_pendingTriggers embedded at this+0x42E
    pcount = len(pnodes)
    m.uc.mem_write(this + 0x432, pack('<I', pnodes[0] if pnodes else 0))
    m.uc.mem_write(this + 0x436, pack('<I', pnodes[-1] if pnodes else 0))
    m.uc.mem_write(this + 0x43A, pack('<I', pcount))
    m.uc.mem_write(this + 0x43E, pack('<I', 0))   # m_pNodeFree
    m.uc.mem_write(this + 0x442, pack('<I', 0))   # arena block (NULL-safe)
    for i, node in enumerate(pnodes):
        nxt = pnodes[i + 1] if i + 1 < pcount else 0
        prv = pnodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node + 0, pack('<I', nxt))
        m.uc.mem_write(node + 4, pack('<I', prv))
        m.uc.mem_write(node + 8, pack('<I', ptrigs[i]))

    m.add_stub({'name': 'CGameAIBase::ApplyTriggers', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAITrigger::~CAITrigger', 'kind': 'code',
                'addr': addrs['tdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cop_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                    'addr': addrs['rm_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True, 'action': 'remove_at',
                    'default': {'ret': 0}})
    return m


SETS = {
    'baseline-empty': dict(a1=0, pend=[], queued=[]),
    'pend-one': dict(a1=0, pend=[True], queued=[]),
    'pend-two': dict(a1=0, pend=[True, True], queued=[]),
    'pend-null-elem': dict(a1=0, pend=[False], queued=[]),
    'pend-mixed-null': dict(a1=0, pend=[True, False, True], queued=[]),
    'queued-two': dict(a1=0, pend=[], queued=[50, 192]),
    'both-nonempty': dict(a1=0, pend=[True, True], queued=[31, 50]),
    'a1-byte-ignored': dict(a1=7, pend=[True], queued=[31]),
}
