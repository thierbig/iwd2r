"""CASE 0x404150 CAICondition::Hold(triggerList&, caller) -> BOOLEAN
(ours ?Hold@CAICondition@@QAEEAAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@
@PAVCGameAIBase@@@Z, src/CAICondition.cpp Hold; thiscall ret 8, al = result).

Shape: both sides walk the MEMBER list -- CAICondition has no virtuals (no
vptr), m_triggerList sits at +0, so m_pHead is read at this+4 (exe
mov esi,[ebp+4] @0x404155; ours mov edi,[ecx+4] @0x46b706).  Empty list =>
TRUE (exe mov al,1 @0x404161 / ours mov al,1 @0x46b715).  Per node both
sides inline GetNext (read node->data at [node+8], advance [node]) and test
the id against CAITRIGGER_OR 0x4089 (exe cmp word [eax],0x4089 @0x404175 /
ours cmp word [eax],dx with edx=0x4089 @0x46b733): OR sets nOrCounter =
m_specificID dword [eax+2] (@0x40417e / @0x46b738), else decrements it
(@0x404183 / @0x46b73d).  The exe's `if (nOrCounter <= 0) bFound = FALSE`
loop-top reset is branchless in ours: xor ebx,ebx; movzx eax,al;
test esi,esi; cmovg ebx,eax @0x46b724-0x46b72b (ebx = counter>0 ? bFound :
0) vs the exe's test edi,edi; jg / xor bl,bl @0x40416a-0x40416e.  Both call
the real CAICondition::TriggerHolds (exe call 0x4041d0 @0x404191 -- COMPARED
stub here; ours call ILT 0x411464 -> 0x46baa0 @0x46b745 -- stub fires at the
post-ILT landing address, c403f10 lesson) with (node, list&, caller), then
or the result into bFound (exe or bl,al @0x404196 / ours or al,bl
@0x46b74a).  bFound && counter>0 drives the skip-loop (exe 0x4041a4-AD /
ours 0x46b752-0x46b75b: advance pos, dec counter while counter>0);
bFound==0 && counter<=0 returns FALSE (exe xor al,al @0x4041bc; ours falls
into the epilogue with al==0 @0x46b75f->0x46b76f).  All bFound/counter/pos
state is register-only on both sides; ours' only memory write is the this
spill mov [ebp-4],ecx @0x46b70d (stack-only, dropped), so the cases should
be EQUAL.

Fixture: this 0x1C CAICondition with m_pHead at this+4 = node chain, N
triggers 0x56 (id word +0, m_specificID dword +2) chained through N nodes
{pNext, pPrev, data}; the triggerList& and caller args are pure pass-through
to the TriggerHolds stub (allocated but never dereferenced).  The
TriggerHolds stub's return is driven per set via the stub's
'default': {'ret': inp['thr']} -- machine.py _apply_stub's action chain
has no 'plain' branch, so an action-less spec falls through to the final
else, which OVERWRITES the retval with default['ret']; a top-level
spec['ret'] is DEAD on an action-less stub (an earlier draft of this
case used top-level 'ret': the stub silently returned 0 in every set,
the sets still compared EQUAL symmetrically, and the TRUE or-fold path
went undriven -- caught on a post-task re-read of _apply_stub;
c403f10's stub helper sets 'default', which is the live source).

Sets drive: plain = one non-OR node, THR 1 -> TRUE with counter<=0 continue;
earlyfalse = one non-OR node, THR 0 -> bFound==0 && counter<=0 early FALSE;
orskip = OR(spec=2) + 3 nodes, THR 1 -> skip-loop advances 2 nodes then one
more iteration -> TRUE; empty = m_pHead 0 -> immediate TRUE, no calls.
"""
import struct

CASE = {
    'name': 'CAICondition::Hold(CTypedPtrList<CPtrList, CAITrigger*>&, CGameAIBase*)',
    'short': 'member-list walk: OR-counter reset/branchless-cmovg, '
             'TriggerHolds or-fold, skip-loop, early FALSE',
    'exe': 0x404150,
    'ours': ('map', '?Hold@CAICondition@@QAEEAAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAICondition',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # no vptr anywhere (CAICondition has no
                                 # virtuals); nothing to normalize
    'returns': 'u8',             # al: mov al,1 / mov al,bl / xor al,al
    'extra': {
        'thr_orig': 0x4041D0,    # exe CAICondition::TriggerHolds (row 13)
        'thr_ours': ('map', '?TriggerHolds@CAICondition@@QAEHPAVCAITrigger@@AAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
    },
}

THIS_SIZE = 0x1C
TRIG_SIZE = 0x56
NODE_SIZE = 12


def _trig(t):
    """0x56-byte CAITrigger image (c403fb0 layout): id word +0, specificID
    dword +2, filler across the 0x3C cause, flag dwords, string slots."""
    return (struct.pack('<H', t[0])
            + struct.pack('<i', t[1])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', 0, 0, 0)
            + struct.pack('<II', 0x11111111, 0x22222222))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    lst = blk_alloc(0x1C)              # arg1 triggerList& (pass-through)
    caller = blk_alloc(0x380)          # arg2 caller (pass-through)
    trig_ids = inp['ids']
    nodes = [blk_alloc(NODE_SIZE) for _ in trig_ids]
    trigs = [blk_alloc(TRIG_SIZE) for _ in trig_ids]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('tlist', lst, 0x1C, 'ref'),
        ('caller', caller, 0x380, 'ref'),
    ])
    for addr, t in zip(trigs, trig_ids):
        m.uc.mem_write(addr, _trig(t))
    for i in range(len(nodes)):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, 0, trigs[i]))
    head = nodes[0] if nodes else 0
    m.uc.mem_write(this + 4, struct.pack('<I', head))   # m_pHead at +4
    m.uc.mem_write(lst, struct.pack('<IIIIIII', 0, 0, 0, 0, 0, 0, 0))

    m.add_stub({'name': 'CAICondition::TriggerHolds', 'kind': 'code',
                'addr': addrs['thr_' + side], 'conv': 'thiscall', 'nargs': 3,
                'pop': 0xC, 'default': {'ret': inp['thr']}})
    return m


SETS = {
    # one ATTACKEDBY trigger, TriggerHolds TRUE -> return TRUE
    'plain': dict(ids=[(2, 0)], thr=1),
    # one ATTACKEDBY trigger, TriggerHolds FALSE, counter <= 0 -> early FALSE
    'earlyfalse': dict(ids=[(2, 0)], thr=0),
    # OR(spec=2) then 3 plain triggers, THR TRUE -> skip-loop over 2 nodes,
    # one more iteration, return TRUE
    'orskip': dict(ids=[(0x4089, 2), (2, 0), (3, 0), (4, 0)], thr=1),
    # empty member list -> immediate TRUE, no calls
    'empty': dict(ids=[], thr=1),
}
