"""0x40E770 CAIResponseSet::Read(CString sData) -- the "RE\\n" section loader.

Exe (full decode, 181 instrs, single `ret 4` at 0x40e9e6): SEH frame; pre-
loop `v2 = CAIUtil::ReadBetween(sData, CString("RE\\n"))` (0x421390, sret-
first cdecl, caller pops 0xc); loop gate `mov eax,[edx-8]; test; jle exit`
(GetLength on v2); per iteration at 0x40e7fe:
  response = operator_new(0x24) 0x7fc95b; ctor INLINED (CPtrList_Construct
    0x7fb239 on resp+8, blocksize 10, WORD -1 fills at +0..+6);
  response->Read(v2): CString copy ctor 0x7fc98f builds the by-value arg
    temp, then the real CAIResponse::Read 0x40E100;
  Add(*response) INLINED by VC6: operator_new(0x24) -> copy ctor helper
    0x40a130 (vptr 0x847c18 + CPtrList_Construct(copy+8, 10)), CAIResponse::
    Set 0x40dba0(copy, response), movsx word [copy] -> `add [this+0x1c]`
    (m_weightTotal), outer CPtrList::AddTail 0x7fbe4e, inlined
    `delete response` (empty inner list -> RemoveAll 0x7fb278 no-op +
    operator delete 0x7fc984);
  v2 = ReadBetween(sData, CString("RE\\n")) again; `jg 0x40e7fe` back edge.

Ours (src/CAIResponse.cpp:203): the same single RE-loop; Add stays a real
out-of-line call (?Add@CAIResponseSet@@QAEXABVCAIResponse@@@Z), watched
inline_ok so the exe's inlined copy does not unbalance the compared stream.

Compared lanes: CAIUtil::ReadBetween is the loop driver -- both sides run it
as a stub whose scripted sret pages (fake CStringData + CString object)
decide the iteration count, so changing the script flips control flow in
BOTH images (proved by per-set verbose record counts); CAIResponse::Read
0x40E100 runs stubbed but compared (same name both sides, arg temp masked);
CAIResponse::Set is compared with a callable action that writes the SAME
scripted weight WORD into the copy -- that is what equalizes the movsx into
m_weightTotal, because the exe's inline ctor fills 0xffff while ours'
compat ctor leaves 0.  Absorbed inline_ok plumbing: operator new (scripted
rets: exe [resp_i, copy_i, ...]; ours [resp_i, copy_i, fnode_i, ...]),
CString literal/copy ctor + dtor, operator delete (exe cdecl 1-arg / ours
stdcall 2-arg), ours-only memset IAT binding for from-scratch links, and
ours' out-of-line Add via add_watch.

List-state parity: this's outer m_pNodeFree is planted = f1 with the free
ring f1 -> f2 -> ... -> fn -> f1 (fn's pNext loops back to f1), m_pBlocks 0,
so the exe's AddTail pops f1..fn and ends at free = f1 -- exactly ours'
never-written planted value, since ours' compat AddTail ignores the free
list and news its CNode AT f_i through the same operator-new stub.  Nodes
and the fresh responses live in the blk arena, which final_state never
replays; the compared region is the 0x20 `this` (head/tail/count/free/
m_weightTotal).

Sets cover: zero iterations (first ReadBetween already empty -> loop body
never runs), one and two iterations (second append chains off a live tail
and pops the second ring node), a negative weight (movsx 0xffff subtracts),
and three iterations with weight -3 (weightTotal ends at -9).  The flip
proof is zero-iters vs three-iters-negw: the rb rets_writes script is the
only control-flow input, and --verbose shows the differing record counts.
"""

import struct

CASE = {
    'name': 'CAIResponseSet::Read(CString)',
    'short': 'CAIResponseSet::Read',
    'exe': 0x40E770,
    'ours': ('map', '?Read@CAIResponseSet@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIResponseSet',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rb_orig': 0x421390,
        'rb_ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
        'rd_orig': 0x40E100,
        'rd_ours': ('map', '?Read@CAIResponse@@QAEXVCString@@@Z'),
        'st_orig': 0x40DBA0,
        'st_ours': ('map', '?Set@CAIResponse@@QAEXABV1@@Z'),
        'add_ours': ('map', '?Add@CAIResponseSet@@QAEXABVCAIResponse@@@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'clit_orig': 0x7FCC88,
        'clit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cseq_orig': 0x7FCD07,
        'cseq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'mset_ours': ('import', 'memset'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    sdata = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sData', sdata, 4, 'ref')])

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    iters = inp['iters']
    w = inp.get('weight', 7) & 0xFFFF

    # --- rb sret pages: cpage_i carries the CStringData header (nRefs,
    # nDataLength, nAllocLength) with the chars at cpage+12, so the pch the
    # sret slot receives is cpage+12 and GetLength's [pch-8] reads the
    # scripted length.  Final call returns the empty page (len 0) -> the
    # gate fails and the loop exits.
    rb_pages = []
    for _ in range(iters):
        cpage = blk_alloc(0x20)
        m.uc.mem_write(cpage, struct.pack('<iii', -1, 4, 4))
        m.uc.mem_write(cpage + 12, b'RE\r\n')
        rb_pages.append(cpage + 12)
    cpage0 = blk_alloc(0x20)
    m.uc.mem_write(cpage0, struct.pack('<iii', -1, 0, 4))
    empty = cpage0 + 12

    # --- sData: only its length is read, by ours
    text = blk_alloc(0x20) + 12
    m.uc.mem_write(text - 12, struct.pack('<iii', -1, iters + 2, iters + 2))
    m.uc.mem_write(sdata, struct.pack('<I', text))

    # --- list seeding: free ring f1 -> ... -> fn -> f1; planted free = f1.
    newresp = blk_alloc(0x24)       # reserved so the cursor never lands inside
    fnodes = [blk_alloc(12) for _ in range(iters)]
    for i in range(iters):
        nxt = fnodes[(i + 1) % iters]
        m.uc.mem_write(fnodes[i], struct.pack('<III', nxt, 0, 0))
    head = fnodes[0] if iters else 0
    tail = fnodes[-1] if iters else 0
    m.uc.mem_write(this, struct.pack('<7I', 0, 0, 0, 0, head, 0, 10))
    m.uc.mem_write(this + 0x1C, struct.pack('<i', 0))
    # Machine.__init__ zeroed 'this' and snapshotted this_init there; re-
    # snapshot after planting so the planted ring IS the compared baseline.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # --- stubs ----------------------------------------------------------
    resps = ([newresp] if iters else []) \
        + [blk_alloc(0x24) for _ in range(max(iters - 1, 0))]
    copies = [blk_alloc(0x24) for _ in range(iters)]
    rets_o = []
    rets_u = []
    for i in range(iters):
        rets_o.append(resps[i])             # exe: new response
        rets_o.append(copies[i])            # exe: new copy (inlined Add)
        rets_u.append(resps[i])             # ours: new response
        rets_u.append(copies[i])            # ours: new copy (inside Add)
        rets_u.append(fnodes[i])            # ours: AddTail's CNode

    stub('operator new', addrs['opnew_' + side], 'cdecl', 1, 0,
         arg_masks=[0], rets=rets_o if side == 'orig' else rets_u,
         inline_ok=True)
    if side == 'ours':
        # from-scratch links leave the __imp__ memset IAT slot unbound
        # (UC_ERR_INSN_INVALID, d98b45dd5 precedent)
        stub('memset', addrs['mset_ours'], 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        # exe inlines Add's body into Read; ours calls it out-of-line.
        # Watch (native keeps running) + inline_ok absorbs the extra record.
        m.add_watch({'name': 'CAIResponseSet::Add', 'addr': addrs['add_ours'],
                     'conv': 'thiscall', 'nargs': 1, 'arg_masks': [0, 0],
                     'inline_ok': True})

    # loop driver: compared.  The script IS the control flow.
    seq = {'i': 0}

    def _rb_action(mm, raw):
        # sret-first cdecl: raw[0] is the caller's CString result slot; the
        # scripted page pointer lands there and EAX returns the slot address
        # (what the real MSVC sret callee does), so the caller's `push eax;
        # operator=` copies the page pointer into v2 and drives the loop gate.
        i = seq['i']
        seq['i'] += 1
        page = (rb_pages + [empty])[i] if i < len(rb_pages) + 1 else empty
        # the real one cuts the block off; ours stops when the text stays as
        # long as it was (a block without its closing mark)
        mm.uc.mem_write(text - 8, struct.pack('<i', iters + 1 - i))
        mm.uc.mem_write(raw[0], struct.pack('<I', page))
        return raw[0], [0, 0, 0]

    stub('CAIUtil::ReadBetween', addrs['rb_' + side], 'cdecl', 3, 0,
         arg_masks=[0, 0, 0], action=_rb_action, default={'ret': 0})

    # compared callee: response->Read(v2)
    stub('CAIResponse::Read', addrs['rd_' + side], 'thiscall', 1, 4,
         arg_masks=[0, 0])

    # compared callee with a scripted weight write: Set(copy, response)
    # normally copies the weight WORD too, and the exe's inline ctor fills
    # 0xffff there while ours' compat ctor leaves 0 -- equalize by writing
    # the SAME word at the receiver; the movsx/weightTotal lanes then agree.
    def _set_action(mm, raw, _w=w):
        mm.uc.mem_write(raw[0], struct.pack('<H', _w))
        return 0, [0]

    stub('CAIResponse::Set', addrs['st_' + side], 'thiscall', 1, 4,
         action=_set_action)

    # plumbing (inline_ok, both sides)
    stub('CString::CString(char const*)', addrs['clit_' + side], 'thiscall',
         1, 4, arg_masks=[0, 0], inline_ok=True, default={'ret': 0})
    stub('CString::CString(const CString&)', addrs['cc_' + side], 'thiscall',
         1, 4, arg_masks=[0, 0], action='assign_ecx', ret='ecx',
         inline_ok=True)
    stub('CString::operator=', addrs['cseq_' + side], 'thiscall', 1, 4,
         action='assign_ecx', deref=True, default={'ret': 0})
    stub('CString::~CString', addrs['cd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], inline_ok=True)
    stub('operator delete', addrs['opdel_' + side],
         'cdecl' if side == 'orig' else 'stdcall',
         1 if side == 'orig' else 2, 0,
         arg_masks=[0] if side == 'orig' else [0, 0xFF],
         action='free', inline_ok=True)
    return m


SETS = {
    # first ReadBetween already empty: loop body never runs
    'zero-iters': dict(iters=0),
    'one-iter': dict(iters=1, weight=7),
    # second append chains off a live tail and pops ring node 2
    'two-iters': dict(iters=2, weight=7),
    # movsx 0xffff makes weightTotal go DOWN by one
    'negative-weight': dict(iters=1, weight=0xFFFF),
    # flip proof vs zero-iters: only the rb rets script changes
    'three-iters-negw': dict(iters=3, weight=0xFFFD),
}
