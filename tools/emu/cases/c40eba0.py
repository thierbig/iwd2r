"""0x40EBA0 CAIScript::Find(triggerList, caller) -- scan m_caList for the
first condition that holds, merge its chosen response.

Exe (listing at docs/evidence/40EBA0.md): SEH frame; response = operator_new
0x7fc95b (0x24) + CAIResponse::CAIResponse 0x40dab0 (returns `this`, kept in
edi); head read inline at [this+0x10] (m_caList 0xC + m_pNodeHead 4), empty
list jumps straight to the epilogue `mov eax, edi; ret 8`; per node: pNext
[eax+0] becomes the loop cursor (stored back BEFORE Hold), data [eax+8] is
the CAIConditionResponse receiver, responseSetNum counts iterations in
[esp+0x14]; CAICondition::Hold 0x404150 (triggerList = first stack arg,
caller = second, BYTE ret tested).  TRUE arm (reached in one set, exited at
the InListEnd FALSE return): CAIResponseSet ctor 0x40fab0 takes the block
size 0xa (ours' compat default ctor takes no args -- per-side shapes), Find
itself inlines the list vptr store 0x847d4c + m_weightTotal zero into the
stack local (stack lane is dropped); Choose 0x40e670 on
pConditionResponse+0x1C (= &m_responseSet); CAIResponse::Add 0x40ded0; the
SHORT merges are inline: m_responseNum [resp2+2] -> [resp+2],
m_responseSetNum counter -> [resp+4]; CAIAction::CONTINUE is read as the
word at 0x8477c6 ("$", 36) and pushed to InListEnd 0x40e0c0 -- ours uses
CAIAction::CONTINUE = 36 (src/CAIAction.cpp:31), same value.  InListEnd
FALSE -> resSet dtor 0x40e4b0 at 0x40ef8f, epilogue returns the fresh
response; Hold FALSE or list exhausted -> dtor-free back-edge
`cmp [esp+0x1c], ebx; jne`.  The action walk behind InListEnd TRUE
(m_responseNum walk, SCRINST CAIIdList::Find 0x40aa00, caller vtable calls
[eax+0x90]/[edx+0x84], CPtrList_RemoveAt 0x7fb3e3, operator_delete
0x7fc984, the five-CString oldAction teardown) is NOT reached by any set.

Ours (src/CAIScript.cpp:68) is the same body with two shape differences the
fixture absorbs: the list walk goes through ours' real out-of-line compat
GetHeadPosition/GetNext (?GetHeadPosition@?$CTypedPtrList@VCPtrList@@PAVC-
AIConditionResponse@@..., ?GetNext@... -- both run for real on the planted
7-dword compat list layout, no stubs), and the CAIResponseSet ctor is the
compat 0-arg default ctor.

Symmetric plumbing stubs (all no-ops or fixed returns; the ctors are
stubbed because the real ones would write each image's own list vptr into
the watched heap block):
- operator new (exe 0x7fc95b cdecl / ours ??2@YAPAXI@Z) -> the fixed
  response block, every call.
- CAIResponse::CAIResponse (exe 0x40dab0 / ours ??0CAIResponse@@QAE@XZ) ->
  must return the block: the exe keeps `mov edi, eax` as the response.
- CAICondition::Hold (exe 0x404150 / ours ?Hold@CAICondition@@...) -> ret 0
  everywhere; the one-true set scripts rets=[1] for the first (only) call --
  the control-flow-driving flip (Hold TRUE enters the whole TRUE arm).
- CAIResponseSet ctor/dtor (exe 0x40fab0 1-arg / 0x40e4b0; ours
  ??0/??1CAIResponseSet@@QAE@XZ 0-arg) -> no-ops on the dropped stack local.
- CAIResponseSet::Choose (exe 0x40e670 / ours ?Choose@...) -> the fixed
  resp2 block.
- CAIResponse::Add(CAIResponse const&) (exe 0x40ded0 / ours ?Add@CAIRespon-
  se@@QAEXABV1@@Z) -> no-op; the pushed source &resp2 is compared.
- CAIResponse::InListEnd(SHORT) (exe 0x40e0c0 / ours ?InListEnd@CAIResponse-
  @@QAEHF@Z) -> ret 0 (FALSE) = the `return response` exit; the SHORT arg
  is masked 0xFFFF (dead high word, Task 165) and compares 36 both sides.

Sets cover: empty list (zero Hold calls, fresh response returned), one and
two conditions with Hold FALSE (walk + back-edge shapes, 1/2 Hold calls,
cursor advanced at the node top before the call), and one condition with
Hold flipped TRUE (ctor/Choose/Add/inline SHORT merges/InListEnd FALSE
exit, resSet dtor on the return path, m_responseNum copied from the planted
resp2+2 = 0x1234).  Two more decide the sweep gaps: two-second-true (Hold
FALSE then TRUE on the second call -- the merge must carry the surviving
iteration counter, resp+4 = 2, not a per-round reset or a post-Hold 1) and
true-empty-walk (InListEnd TRUE with the preseeded action list empty -- the
response!=NULL guard at 0x40eca0 and the empty-walk je 0x40ef60 through the
shared resSet dtor and the pos==NULL exit, response still returned).  The
walk body behind a NON-empty action list is still unreached by any set
(driving it needs a caller vtable with SetCurrAction/ExecuteAction slots +
the g_pBaldurChitin->GetObjectGame()->GetRuleTables().m_lSCRINST chain --
other rows; read side by side instead, matches ours' statements).
"""

import struct

CASE = {
    'name': 'CAIScript::Find(CTypedPtrList<CPtrList,CAITrigger*>&, CGameAIBase*)',
    'short': 'CAIScript::Find',
    'exe': 0x40EBA0,
    'ours': ('map', '?Find@CAIScript@@QAEPAVCAIResponse@@AAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScript',
    'this_size': 0x30,
    'members': (),
    'field_mapped': False,
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'rctor_orig': 0x40DAB0,
        'rctor_ours': ('map', '??0CAIResponse@@QAE@XZ'),
        'hold_orig': 0x404150,
        'hold_ours': ('map', '?Hold@CAICondition@@QAEEAAV?$CTypedPtrList@VCPtrList@@PAVCAITrigger@@@@PAVCGameAIBase@@@Z'),
        'rsctor_orig': 0x40FAB0,
        'rsctor_ours': ('map', '??0CAIResponseSet@@QAE@XZ'),
        'rsdtor_orig': 0x40E4B0,
        'rsdtor_ours': ('map', '??1CAIResponseSet@@QAE@XZ'),
        'choose_orig': 0x40E670,
        'choose_ours': ('map', '?Choose@CAIResponseSet@@QAEPAVCAIResponse@@XZ'),
        'add_orig': 0x40DED0,
        'add_ours': ('map', '?Add@CAIResponse@@QAEXABV1@@Z'),
        'ile_orig': 0x40E0C0,
        'ile_ours': ('map', '?InListEnd@CAIResponse@@QAEHF@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    script = blk_alloc(0x30)            # this: m_cResRef 0, field_8 8, list 0xC
    trig = blk_alloc(0x20)              # triggerList object (never deref'd here)
    caller = blk_alloc(0x40)            # CGameAIBase* (never deref'd in reached arms)
    conds = [blk_alloc(0x40) for _ in inp.get('conds', [])]
    nodes = [blk_alloc(12) for _ in inp.get('conds', [])]
    m = Machine(side, pe, addrs[side], 'thiscall', script, CASE['this_size'],
                [('triggerList', trig, 4, 'ref'), ('caller', caller, 4, 'ref')])

    # the fresh CAIResponse (operator new's return) and Choose's return, as
    # watched heap blocks (blk_alloc would hide their mutations from the
    # state compare); resp2 carries m_responseNum 0x1234 at +2 for the merge
    resp = m.preseed_heap(0x24, b'\x00' * 0x23, 0)
    resp2 = m.preseed_heap(0x24, b'\x00\x00' + struct.pack('<H', 0x1234)
                           + b'\x00' * 0x1F, 0)

    # m_caList at 0xC: full compat list layout (vptr, head, tail, count,
    # free, blocks, blocksize) so ours' real GetHeadPosition/GetNext walk it;
    # the exe only ever reads the head at +0x10
    head = nodes[0] if nodes else 0
    m.uc.mem_write(script + 0x0C, struct.pack(
        '<7I', 0, head, nodes[-1] if nodes else 0, len(nodes), 0, 0, 10))
    for i, cond in enumerate(conds):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, cond))
    # Machine.__init__ zeroed 'this' and snapshotted it; re-snapshot so the
    # planted list is the initial state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # --- symmetric plumbing ---
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': resp}, 'inline_ok': True})
    m.add_stub({'name': 'CAIResponse::CAIResponse', 'kind': 'code',
                'addr': addrs['rctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': resp}, 'inline_ok': True})
    hold = {'name': 'CAICondition::Hold', 'kind': 'code',
            'addr': addrs['hold_' + side], 'conv': 'thiscall',
            'nargs': 2, 'pop': 8,
            'arg_masks': [0, 0xFFFFFFFF, 0xFFFFFFFF],
            'default': {'ret': 0}, 'inline_ok': True}
    if inp.get('hold_true'):
        hold['rets'] = [1]
    elif inp.get('hold_rets'):
        hold['rets'] = list(inp['hold_rets'])
    m.add_stub(hold)
    if inp.get('conds'):
        # TRUE-arm plumbing; the ctor shapes are per-side (exe takes the
        # block size 0xa, ours is the compat default ctor)
        m.add_stub({'name': 'CAIResponseSet::CAIResponseSet', 'kind': 'code',
                    'addr': addrs['rsctor_' + side], 'conv': 'thiscall',
                    'nargs': 1 if side == 'orig' else 0,
                    'pop': 4 if side == 'orig' else 0,
                    'arg_masks': [0, 0] if side == 'orig' else [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CAIResponseSet::~CAIResponseSet', 'kind': 'code',
                    'addr': addrs['rsdtor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CAIResponseSet::Choose', 'kind': 'code',
                    'addr': addrs['choose_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': resp2}, 'inline_ok': True})
        m.add_stub({'name': 'CAIResponse::Add', 'kind': 'code',
                    'addr': addrs['add_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0xFFFFFFFF],
                    'default': {'ret': 0}, 'inline_ok': True})
        ile = {'name': 'CAIResponse::InListEnd', 'kind': 'code',
               'addr': addrs['ile_' + side], 'conv': 'thiscall',
               'nargs': 1, 'pop': 4, 'arg_masks': [0, 0xFFFF],
               'default': {'ret': 0}, 'inline_ok': True}
        if inp.get('ile_true'):
            ile['rets'] = [1]
        m.add_stub(ile)
    return m


SETS = {
    # empty list: zero Hold calls, fresh response straight to the epilogue
    'empty': dict(conds=[]),
    # one condition, Hold FALSE: one call, cursor NULL after, back-edge exit
    'one-false': dict(conds=[0]),
    # two conditions, Hold FALSE: two calls, cursor chained through node2
    'two-false': dict(conds=[0, 0]),
    # the flip: Hold rets=[1] on the only call -> full TRUE arm through the
    # InListEnd FALSE `return response` exit (ctor/Choose/Add/SHORT merges/
    # resSet dtor)
    'one-true': dict(conds=[0], hold_true=1),
    # second round decides: Hold FALSE then TRUE on the SECOND call -> the
    # merge must carry the surviving iteration counter (m_responseSetNum = 2
    # at resp+4); a counter reset per round or an increment after the Hold
    # test would read 1
    'two-second-true': dict(conds=[0, 0], hold_rets=[0, 1]),
    # InListEnd TRUE on the only call with the preseeded action list empty ->
    # the response!=NULL guard and the empty-walk exit 0x40eca0/0x40ecab ->
    # je 0x40ef60 (shared resSet dtor) -> pos==NULL -> epilogue, response
    # still returned (walk body behind a non-empty list stays unreached; it
    # would need a caller vtable + the SCRINST chain, other rows)
    'true-empty-walk': dict(conds=[0], hold_true=1, ile_true=1),
}
