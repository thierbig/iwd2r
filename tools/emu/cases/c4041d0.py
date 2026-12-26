"""CASE 0x4041D0 CAICondition::TriggerHolds(CAITrigger*, triggerList&, caller)
-> BOOL
(ours ?TriggerHolds@CAICondition@@QAEHPAVCAITrigger@@AAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z,
src/CAICondition.cpp; thiscall ret 0xC, ecx UNUSED by both sides).

Shape: both sides test the trigger id against CAITrigger::STATUSTRIGGER --
read from each image's OWN data (exe word [0x847f48], ours word [0xc4a218];
both = 0x4000, exe value read from the file and verified).  Status path:
virtual dispatch `call [vtbl+0x64]` (slot 25, EvaluateStatusTrigger) on the
caller -- the fixture plants a fake vtable (blk address, same deterministic
address both sides) whose slot +0x64 holds a fake constant EVAL_F, so the
dispatch lands on one shared COMPARED stub; negate on [pTrigger+0x42] bit 0
(m_flags) via sete.  List path: both sides INLINE the CTypedPtrList walk
([eax+4] m_pHead, [esi+8] node->data, [esi] node->pNext -- no GetNext
calls), per node calling CAIObjectType::Decode (this = &pTrigger->
m_triggerCause at +6, arg = caller) then CAITrigger::OfType (this =
node->data, arg = &pTrigger) as REAL COMPARED callees (exe 0x40B880 /
0x420E60 direct; ours via ILT 0x409822 -> ?Decode@CAIObjectType@@QAEXPAV
CGameAIBase@@@Z 0x4729a0, ILT 0x41d8e0 -> ?OfType@CAITrigger@@QBEHABV1@@Z
0x488c00 -- stubs match at the post-ILT landing address, c403f10 lesson);
flags negate, then on a match compare the id to CAITRIGGER_ATTACKEDBY (2) /
CAITRIGGER_HELP (3) / CAITRIGGER_HELPEX (0x40A8) and on a hit call
CAIObjectType::Set (this = caller+0x342, arg = &node->data->m_triggerCause
at +6; exe 0x40B6E0 direct, ours ILT 0x414e0c -> ?Set@CAIObjectType@@QAEX
ABV1@@Z 0x474960).  Spill traffic is stack-only on both sides (exe reloads
the id from [esp+0x18] @0x404258, ours keeps it in bx and spills node->data
to [ebp+8] @0x46baf2 -- dropped writes), so the cases should be EQUAL, not
just EQUAL(state).

Fixture: this 0x1C CAICondition (body never derefs it), pTrigger 0x56
image (id word +0, m_flags dword +0x42 via _trig), a node trigger 0x56
(only ever passed as OfType's this), one node {pNext 0, pPrev 0, data},
triggerList 0x1C (m_pHead at +4 = node or 0), caller 0x380 (vptr = fake
vtable at +0, field_342 at +0x342 left zero -- Set is stubbed), fake
vtable 0x68 with slot +0x64 = EVAL_F.  All blocks allocated in one
deterministic sequence so both sides see identical addresses.

Sets drive: plain = status path, no negate (ret 1); extreme = status path
with m_flags bit0 set (negated ret 0); loop = list path with one matching
node and id == 2 -> Decode+OfType+Set all fire (ret 1); empty = list path
with m_pHead 0 -> immediate FALSE (no calls).
"""
import struct

CASE = {
    'name': 'CAICondition::TriggerHolds(CAITrigger*, CTypedPtrList&, CGameAIBase*)',
    'short': 'status-trigger virtual eval vs inlined list walk (Decode + '
             'OfType per node, Set on ATTACKEDBY/HELP/HELPEX match)',
    'exe': 0x4041D0,
    'ours': ('map', '?TriggerHolds@CAICondition@@QAEHPAVCAITrigger@@AAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAICondition',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # caller vptr store is fixture-side (pre-
                                 # start, unrecorded); both vtables identical
    'returns': 'u32',
    'extra': {
        'decode_orig': 0x40B880,     # exe CAIObjectType::Decode(CGameAIBase*)
        'decode_ours': ('map', '?Decode@CAIObjectType@@QAEXPAVCGameAIBase@@@Z'),
        'oftype_orig': 0x420E60,     # exe CAITrigger::OfType(const CAITrigger&)
        'oftype_ours': ('map', '?OfType@CAITrigger@@QBEHABV1@@Z'),
        'set_orig': 0x40B6E0,        # exe CAIObjectType::Set(const CAIObjectType&)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
    },
}

THIS_SIZE = 0x1C
TRIG_SIZE = 0x56
CALLER_SIZE = 0x380          # field_342 (+0x342, 0x3C CAIObjectType) covered
EVAL_F = 0x61000800          # fake EvaluateStatusTrigger landing: STUB_PAGE
                             # (mapped, reserved for stub traffic) + 0x800,
                             # clear of the 0x10-spaced IAT magic slots; the
                             # code hook fires before any bytes here execute


def _trig(t):
    """0x56-byte CAITrigger image (c403fb0 layout): id word +0, specificID
    dword +2, filler across the 0x3C cause, m_flags dword +0x42 (f1), two
    more flag dwords, sentinel string slots."""
    return (struct.pack('<H', t['id'])
            + struct.pack('<i', t['spec'])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', t['f1'], t['f2'], t['f3'])
            + struct.pack('<II', 0x11111111, 0x22222222))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    trig = blk_alloc(TRIG_SIZE)        # arg1: the trigger being tested
    ntrig = blk_alloc(TRIG_SIZE)       # node->data (OfType's this)
    node = blk_alloc(12)               # CPtrList node: pNext/pPrev/data
    lst = blk_alloc(0x1C)              # triggerList: vptr + m_pHead +4
    caller = blk_alloc(CALLER_SIZE)    # vptr +0, field_342 at +0x342
    vt = blk_alloc(0x68)               # fake vtable, slot +0x64 = EVAL_F
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('trig', trig, TRIG_SIZE, 'ref'),
        ('tlist', lst, 0x1C, 'ref'),
        ('caller', caller, CALLER_SIZE, 'ref'),
    ])
    m.uc.mem_write(trig, _trig(inp['t']))
    m.uc.mem_write(ntrig, _trig(inp.get('nt', _zero_t())))
    m.uc.mem_write(node, struct.pack('<III', 0, 0, ntrig))
    head = node if inp['n'] else 0
    m.uc.mem_write(lst, struct.pack('<IIIIIII', 0, head, 0, inp['n'],
                                    0, 0, 0))
    m.uc.mem_write(caller, struct.pack('<I', vt))    # vptr only; field_342
                                                     # stays zero (Set stubbed)
    m.uc.mem_write(vt + 0x64, struct.pack('<I', EVAL_F))

    def stub(name, addr, nargs, pop, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'default': {'ret': ret}})

    # COMPARED callees, paired by name across sides (addresses differ)
    stub('EvaluateStatusTrigger', EVAL_F, 1, 4, ret=1)
    stub('CAIObjectType::Decode', addrs['decode_' + side], 1, 4, ret=0)
    stub('CAITrigger::OfType', addrs['oftype_' + side], 1, 4, ret=1)
    stub('CAIObjectType::Set', addrs['set_' + side], 1, 4, ret=0)
    return m


def _zero_t():
    return dict(id=0, spec=0, f1=0, f2=0, f3=0)


SETS = {
    # status path, no negate: ret = eval (1)
    'plain': dict(n=1, t=dict(id=0x4000, spec=5, f1=0, f2=0, f3=0)),
    # status path, m_flags bit0 set: ret = !eval (0)
    'extreme': dict(n=1, t=dict(id=0x7FFF, spec=-1, f1=1, f2=0x80000001,
                                f3=0xFFFF)),
    # list path, matching node, id == CAITRIGGER_ATTACKEDBY -> Set fires
    'loop': dict(n=1, t=dict(id=2, spec=0, f1=0, f2=0, f3=0)),
    # list path, empty triggerList -> immediate FALSE
    'empty': dict(n=0, t=dict(id=3, spec=0, f1=0, f2=0, f3=0)),
}
