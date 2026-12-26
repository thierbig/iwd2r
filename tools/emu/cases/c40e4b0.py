"""0x40E4B0 CAIResponseSet::~CAIResponseSet -- the two-level teardown.

exe 0x40E4B0 (listing): SEH frame, then the outer CTypedPtrList walk
INLINED (list member at this+0: vptr +0, head +4, tail +8, count +0xC,
free +0x10, blocks +0x14, blocksize +0x18; LONG m_weightTotal +0x1C;
first node via jmp past the next-reload, `mov ebp,[eax+8]` = response,
spilled to [esp+0x18]).  Per node: NULL response skips straight to the
loop tail; otherwise the member ~CAIResponse is INLINED -- inner walk
(`mov edi,[ebp+0xc]` head, `mov esi,[node+8]` = action, NULL action
skips its teardown) with five CString_Destruct 0x7fcc1a calls at
action +2/+0x3e/+0x7a/+0xc2/+0xc6 then operator delete 0x7fc984
(1-arg cdecl), then RemoveAll 0x7fb278 + list dtor 0x7fb298 on the
response's inner list (resp+8), then `delete response` 0x7fc984.  After
the loop the final RemoveAll/0x7fb298 pair runs with ecx = esi, where
esi = [esp+0x18] -- the spilled (now deleted) response -- i.e. the
compiler's shape re-tears-down the last response's list, a no-op after
the first pass (RemoveAll zeroed head/tail/count, 0x7fb298 zeroed
blocks), while the outer list's own cleanup rides on the same pair.
ours (src/CAIResponse.cpp:144) is the plain walk + `delete response`
(ours' out-of-line ??1CAIResponse, same body as 0x40DAE0) +
m_responseList.RemoveAll(); whether the final list zeroing lands on
this+0 or on the deleted response is what the comparison decides.

Fixture (c40dae0 recipe one level up): every CString pchData slot in
every action points at one shared LOCKED buffer (CStringData nRefs = -1
at pch-12) and the CString dtors are stubbed inline_ok no-op on both
sides; operator delete is stubbed inline_ok with machine 'free' (exe
1-arg cdecl 0x7fc984, ours sized stdcall ??3@YAXPAXI@Z); ours'
~CAIAction stays a harmless single-side inline_ok stub.  All list ops
stay REAL with m_pBlocks = 0 at every level (outer this+0, inner
resp+8) so RemoveAll's FreeChain never heap-frees, and the deleted
objects keep their bytes (stub 'free' does not scrub) so a final
no-op pass over the last response is observable rather than faulting.

Sets: empty set (head NULL -> final pair with esi = this), one response
with one action, NULL response entry, response with empty inner list,
three actions with a NULL middle, and two torn-down responses with a
NULL entry between (last response deleted -> the esi question decided
by the final-state writes).
"""

import struct

CASE = {
    'name': 'CAIResponseSet::~CAIResponseSet',
    'short': 'CAIResponseSet dtor',
    'exe': 0x40E4B0,
    'ours': ('map', '??1CAIResponseSet@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIResponseSet',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'actd_ours': ('map', '??1CAIAction@@QAE@XZ'),
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # one LOCKED CString buffer shared by every planted pchData
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    # resps: list of None (NULL response) or per-response action lists
    # (0 = NULL action, 1 = live CAIAction plant)
    resps = inp.get('resps', [])

    def plant_action(live):
        data = 0
        if live:
            data = blk_alloc(0xE0)
            # exe and ours share the CAIAction layout
            # (src/CAIAction.h pins +2/+0x3e/+0x7a/+0xc2/+0xc6)
            for off in (2, 0x3E, 0x7A, 0xC2, 0xC6):
                m.uc.mem_write(data + off, struct.pack('<I', PCH))
        return data

    def plant_inner(spec):
        # inner list at resp+8; spec entries -> 12-byte nodes
        acts = [plant_action(a) for a in spec]
        nodes = [blk_alloc(12) for _ in acts]
        for i, data in enumerate(acts):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            prv = nodes[i - 1] if i > 0 else 0
            m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, data))
        head = nodes[0] if nodes else 0
        tail = nodes[-1] if nodes else 0
        resp = blk_alloc(0x24)
        m.uc.mem_write(resp + 8, struct.pack('<7I', 0, head, tail, len(acts), 0, 0, 10))
        return resp

    planted = [0 if r is None else plant_inner(r) for r in resps]
    nodes = [blk_alloc(12) for _ in planted]
    for i, data in enumerate(planted):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, data))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    # outer list at this+0; m_pBlocks = 0 -> FreeChain never heap-frees
    m.uc.mem_write(this + 0, struct.pack('<7I', 0, head, tail, len(planted), 0, 0, 10))

    # --- inert plumbing stubs, symmetric, inline_ok ---
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side],
                'conv': 'cdecl' if side == 'orig' else 'stdcall',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [0] if side == 'orig' else [0, 0xFF],
                'action': 'free', 'inline_ok': True})
    if side == 'ours':
        # ours' ~CAIAction fires only if compiled out-of-line inside
        # ours' ~CAIResponse; the exe inlines it -- harmless single-side
        m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                    'addr': addrs['actd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    return m


SETS = {
    'empty-set': dict(resps=[]),
    'one-response-one-action': dict(resps=[[1]]),
    'null-response-entry': dict(resps=[None]),
    'empty-inner': dict(resps=[[]]),
    'null-action-mid': dict(resps=[[1, 0, 1]]),
    'two-responses-null-mid': dict(resps=[[1, 1], None, [1]]),
}
