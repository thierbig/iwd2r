"""0x40DED0 CAIResponse::Add(const CAIResponse& response) -- deep-copy
append + four SHORT -1 merges.

exe 0x40DED0 (listing): SEH frame (handler 0x804da2); walks response's
list (head [eax+0xc] 0x40deed, next-walk 0x40df00, data [node+8]
0x40df03) and per node: operator new(0xd6) 0x7fc95b (0x40df0b) -- a NULL
result leaves esi=0 (0x40df1b je 0x40dffe xor esi,esi) and STILL
AddTail's (allocation-failure arm; the copy itself at 0x40df29 derefs
the source data pointer unconditionally, so NULL source data faults both
sides and is not drivable), else the CAIAction copy INLINED, identical
to Set's: opcode WORD [edi]->[esi] 0x40df29; the three CAIObjectType
members (+2/+0x3e/+0x7a) each via `mov [ecx],[0x8c1758]` (static empty
pchData, 0 under emu) then CAIObjectType::Set 0x40b6e0 (0x40df47/
0x40df64/0x40df81); scalars +0xb6/+0xba/+0xbe dword-moved; the two
trailing CStrings (+0xc2/+0xc6) via CString_Construct 0x7fc98f
(0x40dfbc/0x40dfd3); scalars +0xca/+0xce/+0xd2 dword-moved; then
push esi; lea ecx,[eax+8]; CPtrList_AddTail 0x7fbe4e (0x40e010); loop
0x40e015 jne 0x40defe.  Merge block 0x40e026: `or edx,-1` then for each
of +0/+2/+4/+6 `cmp word ptr [ecx+N],dx / jne skip / mov si,word ptr
[eax+N] / mov word ptr [ecx+N],si` -- i.e. IF THIS's weight/responseNum/
responseSetNum/scriptNum SHORT is -1, take response's.  SEH restore
0x40e064, ret 4 0x40e06e.

ours (src/CAIResponse.cpp:48) is the same shape decomposed into real
calls: an append walk (GetHeadPosition/GetNext, `new CAIAction(*action)`
through ours' operator new ??2@YAPAXI@Z and REAL user copy ctor --
the same callee set the exe inlines -- AddTail), then `if (m_X == -1)
m_X = response.m_X` for all four SHORTs.  Symmetric plumbing stubs
(c40dd90 recipe): operator new -> scripted per-call returns (exe: one
call per source action, the CAIAction; ours: two per action -- the
action, then the compat AddTail's node -- rets interleave
[dest_i, node_i]); CAIObjectType::Set (exe 0x40b6e0 / ours ?Set@
CAIObjectType@@QAEXABV1@@Z) -> copy_ecx of the 0x3c-byte member;
CString_Construct 0x7fc98f / ours copy ctor and operator= ->
assign_ecx.  All inline_ok: only the write lane + final state compare.

List state (compat-shim scope, c40dd90 recipe): this's list is planted
with `count` live nodes plus a FREE CHAIN of len(src) nodes (m_pNodeFree
at this+0x18 = chain head, terminal link 0; m_pBlocks 0).  The exe's
real AddTail pops the chain (writing +0x18 down to 0); ours' compat
AddTail ignores the free list and `new CNode`s through the same stub at
the popped addresses.  ours never writes +0x18 -- the state compare
starts from Machine.__init__'s PRE-PLANT zero snapshot, so the slot
reads 0 on both sides; m_pBlocks stays unwritten both sides.  Neither
side writes the source response; the guard reads run on the live
planted SHORTs, so every merge hit/miss lands in the write lanes.

Sets: append onto an empty list with all four merges hitting; append as
second/third element with no merge hitting; a mixed merge (weight and
responseSetNum -1, the other two not); two appends onto an empty list
(two pops, two news); a source-empty call (merge block only).
"""

import struct

CASE = {
    'name': 'CAIResponse::Add(CAIResponse const&)',
    'short': 'CAIResponse::Add response',
    'exe': 0x40DED0,
    'ours': ('map', '?Add@CAIResponse@@QAEXABV1@@Z'),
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

SCAL = (0xB6, 0xBA, 0xBE, 0xCA, 0xCE, 0xD2)


def make_action(m, PCH, op, sc):
    """A live CAIAction: opcode word, PCH pointers through the object
    members, edge-value scalars."""
    from machine import blk_alloc
    blk = blk_alloc(0xE0)
    m.uc.mem_write(blk, struct.pack('<H', op))
    for off in (2, 0x3E, 0x7A):
        for i in range(0x3C, 0, -4):
            m.uc.mem_write(blk + off + i - 4, struct.pack('<I', PCH))
    for off, v in zip(SCAL, sc):
        m.uc.mem_write(blk + off, struct.pack('<i', v))
    for off in (0xC2, 0xC6):
        m.uc.mem_write(blk + off, struct.pack('<I', PCH))
    return blk


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    src = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('response', src, 4, 'ref')])

    # one LOCKED CString buffer for every planted pchData
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    # the four SHORTs both sides' merge block reads: weight/responseNum/
    # responseSetNum/scriptNum at +0/+2/+4/+6
    for off, v in zip((0, 2, 4, 6), inp.get('this_shorts', (1, 2, 3, 4))):
        m.uc.mem_write(this + off, struct.pack('<H', v & 0xFFFF))
    for off, v in zip((0, 2, 4, 6), inp.get('src_shorts', (9, 8, 6, 4))):
        m.uc.mem_write(src + off, struct.pack('<H', v & 0xFFFF))

    # this's list: live nodes + a free chain of len(src) nodes for the
    # exe's AddTail pops (m_pBlocks 0: no plex allocation on this path)
    acts = ['x'] * inp.get('count', 0)
    sacts = inp.get('src_acts', [])
    nodes = [blk_alloc(12) for _ in acts]
    freen = [blk_alloc(12) for _ in sacts]
    for i, fn in enumerate(freen):
        m.uc.mem_write(fn, struct.pack('<I',
                                       freen[i + 1] if i + 1 < len(freen) else 0))
    for i in range(len(acts)):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, 0x11))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.uc.mem_write(this + 8, struct.pack('<7I', 0, head, tail, len(acts),
                                         freen[0] if freen else 0, 0, 10))

    # source list: live actions only (the copy derefs every data pointer)
    dests = []
    snodes = [blk_alloc(12) for _ in sacts]
    for i, act in enumerate(sacts):
        nxt = snodes[i + 1] if i + 1 < len(snodes) else 0
        prv = snodes[i - 1] if i > 0 else 0
        data = make_action(m, PCH, act['op'], act['sc'])
        dests.append(data)
        m.uc.mem_write(snodes[i], struct.pack('<III', nxt, prv, data))
    shead = snodes[0] if snodes else 0
    stail = snodes[-1] if snodes else 0
    m.uc.mem_write(src + 8, struct.pack('<7I', 0, shead, stail, len(sacts),
                                        0, 0, 10))

    # --- symmetric plumbing: inline_ok, only writes/final state compare ---
    # exe: ONE opnew per source action (the 0xd6 CAIAction); its AddTails
    # pop the seeded free chain.  ours: TWO per action -- the 0xd6 action,
    # then the compat AddTail's 12-byte node -- so ours' rets interleave
    # [dest_i, node_i], handing ours' node news the addresses the exe pops.
    rets_o = []
    rets_u = []
    for i, d in enumerate(dests):
        rets_o.append(d)
        rets_u.append(d)
        rets_u.append(freen[i])
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': rets_o if side == 'orig' else rets_u,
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
        # exe reads the CString::operator=(char const*) import shape when a
        # copy lowers to it; defensive, never fires in this body
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['ceq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    return m


SETS = {
    # append onto an empty list; all four merges hit (this SHORTs all -1)
    'onto-empty-merge-hit': dict(
        count=0, this_shorts=(0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF),
        src_shorts=(9, 8, 6, 4),
        src_acts=[dict(op=42, sc=(1, -1, 0x7FFFFFFF, -2, 5, -5))]),
    # append as third element; no merge hits (distinct non-minus-one SHORTs)
    'onto-populated-merge-miss': dict(
        count=2, this_shorts=(111, 222, 333, 444),
        src_shorts=(0x8000, 7, 2, 0x8001),
        src_acts=[dict(op=0xFFFF, sc=(-1, 0x7FFFFFFF, -2, 5, -5, 0))]),
    # mixed merge: weight and responseSetNum are -1, the other two are not
    'merge-mixed': dict(
        count=1, this_shorts=(0xFFFF, 5, 0xFFFF, 7),
        src_shorts=(9, 8, 6, 4),
        src_acts=[dict(op=1, sc=(-3, 3, 1, -1, 2, -2))]),
    # two appends onto an empty list: two pops, two actions, all merges hit
    'two-appends': dict(
        count=0, this_shorts=(0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF),
        src_shorts=(-1, -2, -3, -4),
        src_acts=[dict(op=0x1234, sc=(-0x80000000, 7, -7, 9, -9, 3)),
                  dict(op=0xABCD, sc=(11, -11, 22, -22, 33, -33))]),
    # source empty: no appends, merge block only (src SHORTs all -1 -> every
    # hit copies -1, i.e. writes nothing new but the lanes must agree)
    'src-empty': dict(
        count=1, this_shorts=(0xFFFF, 0xFFFE, 1, 2),
        src_shorts=(0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF), src_acts=[]),
}
