"""0x40DD90 CAIResponse::Add(const CAIAction& action) -- copy + AddTail.

exe 0x40DD90 (listing): operator_new(0xd6) 0x7fc95b, then the CAIAction
copy INLINED: opcode WORD [edi]->[esi]; the three CAIObjectType members
(+2/+0x3e/+0x7a) each via `mov [ecx],[0x8c1758]` (static empty pchData,
0 under emu) then call 0x40b6e0 (thiscall Set-from-source, member copy);
scalars +0xb6/+0xba/+0xbe dword-moved; the two trailing CStrings
(+0xc2/+0xc6) via CString_Construct 0x7fc98f; scalars +0xca/+0xce/+0xd2
dword-moved; new==NULL leaves esi=0 and STILL calls AddTail(NULL).
Tail: push esi; lea ecx,[ebx+8] (the list member at this+8); call
CPtrList_AddTail 0x7fbe4e; ret 4.

ours is the same body decomposed into real calls: ours' operator new
(??2@YAPAXI@Z), ours' REAL user copy ctor CAIAction(const CAIAction&)
(src/CAIAction.cpp:181) which calls ours' CAIObjectType::Set on the
three members and CString operator= on the two strings -- the same
callee set the exe inlines.  Symmetric plumbing stubs (c4102b0 recipe):
operator new -> scripted per-call returns to fixed case blocks (same
addresses both sides; the exe's real CPtrList::AddTail pops the
pre-seeded free node while ours' compat AddTail news its node through
the same stub -- ours' rets hands back that node address on call 2),
CAIObjectType::Set (exe 0x40b6e0 / ours ?Set@CAIObjectType@@
QAEXABV1@@Z) -> copy_ecx of the 0x3c-byte member, CString copy (exe
CString_Construct 0x7fc98f / ours operator= and copy ctor) ->
assign_ecx; CString dtors inline_ok no-op.  All inline_ok: ours inlines
where the exe calls and vice versa, so only the write lane + final
state compare.  The list is pre-seeded with one free node (m_pFree
planted, m_pBlocks 0) so AddTail pops the free node and never enters
MFC's AllocPlex; the free-chain bookkeeping runs REAL on both sides.

The source action's CAIObjectType members are planted with EVERY dword
pointing at one LOCKED CString buffer (header nRefs -1): whichever
dword is that member's CString pchData, it is valid and locked, so
neither side frees or mutates the source; the copies land in the
bump-allocated zeroed block on both sides and compare content-for-
content.  Same for the two trailing CStrings.  Layouts match (ours'
CAIAction pins the exe offsets, src/CAIAction.h).

Sets: add into an empty list (head/tail/count from 0), add as second
element (tail relink + count 2) with edge opcode/scalars.
"""

import struct

CASE = {
    'name': 'CAIResponse::Add(CAIAction const&)',
    'short': 'CAIResponse::Add action',
    'exe': 0x40DD90,
    'ours': ('map', '?Add@CAIResponse@@QAEXABVCAIAction@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIResponse',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'aiset_orig': 0x40B6E0,
        'aiset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ceq_orig': 0x7FCD07,
        'ceq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    # the source action: every CString-bearing dword points at one LOCKED buffer
    src = blk_alloc(0xE0)
    dest = blk_alloc(0xD6)                     # operator new's fixed return
    sbuf = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('action', src, 4, 'ref')])
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    m.uc.mem_write(src, struct.pack('<H', inp.get('opcode', 0)))
    for off in (2, 0x3E, 0x7A):                # the CAIObjectType members
        for i in range(0x3C, 0, -4):
            m.uc.mem_write(src + off + i - 4, struct.pack('<I', PCH))
    SCAL = (0xB6, 0xBA, 0xBE, 0xCA, 0xCE, 0xD2)
    for off, v in zip(SCAL, inp.get('scalars', (1, -1, 0x7FFFFFFF, -2, 5, -5))):
        m.uc.mem_write(src + off, struct.pack('<i', v))
    for off in (0xC2, 0xC6):                   # the trailing CStrings
        m.uc.mem_write(src + off, struct.pack('<I', PCH))

    # pre-seeded list: one free node + existing nodes; AddTail pops m_pFree
    nodes = [blk_alloc(12) for _ in range(inp.get('count', 0) + 1)]
    free = nodes[-1]
    m.uc.mem_write(free, struct.pack('<III', 0, 0, 0))
    for i in range(inp.get('count', 0)):
        nxt = nodes[i + 1] if i + 1 < inp.get('count', 0) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, 0x11))
    head = nodes[0] if inp.get('count', 0) else 0
    tail = nodes[inp.get('count', 0) - 1] if inp.get('count', 0) else 0
    m.uc.mem_write(this + 8, struct.pack('<7I', 0, head, tail,
                                         inp.get('count', 0),
                                         free, 0, 10))

    # --- symmetric plumbing: inline_ok, only writes/final state compare ---
    # operator new: scripted per-call returns to fixed case blocks (same
    # addresses both sides).  The exe allocates ONLY the CAIAction -- its
    # real CPtrList::AddTail pops the pre-seeded m_pNodeFree node; ours'
    # compat AddTail ignores the free list and `new CNode`s through the
    # SAME stub, so ours' second call returns that node's address.  Both
    # sides then end up with the identical node -> data -> action graph.
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': [dest] if side == 'orig' else [dest, free],
                'inline_ok': True})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['aiset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'copy_ecx', 'n': 0x3C, 'ret': 'ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CString copy', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['ceq_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['ceq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    return m


SETS = {
    'add-to-empty': dict(count=0, opcode=42),
    'add-second': dict(count=1, opcode=0xFFFF, scalars=(-1, 0x7FFFFFFF, -2, 5, -5, 0)),
}
