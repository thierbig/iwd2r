"""0x40A4D0 CAIIdList::LoadList(this, BOOL faster) -> void.

Evidence docs/evidence/40A4D0.md; survey row for the CAI id list loader.
Exe body 0x40A4D0..0x40A784 (ret 4): SEH frame, idLine[256] zeroed via
rep stosd, then `if (pRes) pRes->Request()` inlined (call 0x77E610 only
when pRes != 0, 0x40A50B/0x40A516); inside `if (pRes != NULL)`:
CResText::Demand 0x7808E0 (0x40A527), CResText::GetText sret 0x403320
(0x40A534), CResText::Release 0x780A40 (0x40A544), then the text pipeline
CAIUtil::ReadAfterChar 0x4216D0 / ReadToChar 0x4215F0 (both cdecl with
hidden sret, `add esp,0xC`), per-iteration sscanf 0x7E7B99 with fmt
"%i %s" (0x8A6520) writing &id and idLine, operator new 0x7FC95B for an
8-byte CAIId (0x40A62F, NULL-checked with the ctor stores guarded, then
`mov [edi],edx` would fault -- dead allocation-failure arm, not covered),
maxId / negatives updates, CString helpers (op=(LPCSTR) 0x7FCD57,
TrimLeft 0x7FAF47, TrimRight 0x7FAEFB, op=(const CString&) 0x7FCD07,
dtor 0x7FCC1A) and CPtrList-family AddTail 0x7FBE4E on this+0x18.  The
first line of the text is dropped (ReadAfterChar before the loop), so
the parsed ids come from lines[1:].  Tail (0x40A6B1..): m_pIdArray=NULL,
m_faster = faster && !negatives, and when true m_nArray = maxId+1,
operator new[maxId+1] (0x40A6E6), null fill, then a walk of the planted
m_idList chain storing m_pIdArray[m_id] = node->m_line owner (0x40A713
reads m_pNodeHead at this+0x1C, data at node+8, m_id at caiid+0).

Ours (src/CAIIdList.cpp LoadList) compiles to the same shape; the CRes
and CResHelper helpers are out-of-line in ours (Request is the
CResHelper<CResText,1008> instantiation) while the exe inlines the
pRes gate, so Request is stubbed inline_ok on both sides; AddTail goes
through ours compat CPtrList::AddTail, stubbed no-op on both sides so
the planted chain stays the compared state.  CString helpers are stubbed
(no-op trims/dtor, assign_ecx op=) exactly like c40a790.

The pipeline is driven by real data: ReadAfterChar/ReadToChar are
scripted per call via rets_writes into their sret slots pointing at
fixed CString pages (header at page-12) whose lengths drive the inlined
GetLength loop gate; each ReadToChar page carries the literal line text
and the sscanf stub is a shared Python callable action implementing
"%i %s" semantics that parses those bytes and writes the id/token
through its raw argument pointers on both sides, so maxId, negatives
and node->m_id all flow from real fixture text.  Operator new is
scripted per set (CAIId nodes, then the m_pIdArray block) to fixed
stack-region scratch; the m_faster arm is validated by an at_end probe
recording m_pIdArray/m_nArray/m_faster and the first array slots.

Sets cover pRes == NULL, empty text (0 iterations), one positive id with
faster, a negative id forcing m_faster off, faster == FALSE, id == 0,
and multiple lines (maxId = max).  Expected verdict EQUAL on every set.
"""

import struct

CASE = {
    'name': 'CAIIdList::LoadList',
    'short': 'CAIIdList::LoadList',
    'exe': 0x40A4D0,
    'ours': ('map', '?LoadList@CAIIdList@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_fileName', 'm_idList', 'm_faster', 'm_pIdArray',
                'm_nArray'),
    'field_mapped': False,
    'extra': {
        'req_orig': 0x77E610,
        # ours LoadList inlines the CResHelper<CResText>::Request gate
        # but keeps the inner CRes::Request out-of-line (trace 0x6ec3d0)
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'dem_orig': 0x7808E0,
        'dem_ours': ('map', '?Demand@CResText@@QAEPAXXZ'),
        'gt_orig': 0x403320,
        'gt_ours': ('map', '?GetText@CResText@@QAE?AVCString@@XZ'),
        'rel_orig': 0x780A40,
        'rel_ours': ('map', '?Release@CResText@@QAEHXZ'),
        'rac_orig': 0x4216D0,
        'rac_ours': ('map', '?ReadAfterChar@CAIUtil@@SA?AVCString@@AAV2@D@Z'),
        'rtc_orig': 0x4215F0,
        'rtc_ours': ('map', '?ReadToChar@CAIUtil@@SA?AVCString@@AAV2@D@Z'),
        'scn_orig': 0x7E7B99,
        'scn_ours': ('map', '_sscanf'),
        'newop_orig': 0x7FC95B,
        'newop_ours': ('map', '??2@YAPAXI@Z'),
        'atl_orig': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ctostr_orig': 0x7FCD57,
        'ctostr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'triml_orig': 0x7FAF47,
        'triml_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'trimr_orig': 0x7FAEFB,
        'trimr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'cseq_orig': 0x7FCD07,
        'cseq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'csdef_ours': ('map', '??0CString@@QAE@XZ'),
        # ours materializes `CString text = pRes->GetText()` with an
        # out-of-line copy ctor; the exe direct-constructs into the sret
        # slot (no copy-ctor call in 0x40A4D0..0x40A784)
        'csdefcopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        # fresh from-scratch links route ours' memset(fileName, 0, 0x100)
        # through the __imp__ thunk + unbound IAT slot; bind the slot
        'mset_ours': ('import', 'memset'),
    },
    'returns': 'void',
}

# Fixed stack-region pages (writes the body makes here drop from the
# memory compare; the at_end probe records the compared values instead).
TEXT_PAGE = 0x10068000   # full fixture text (cosmetic; pipeline is stubbed)
LINE_BASE = 0x10068400   # per-parsed-line pages, read by the sscanf action
REM_BASE = 0x10068800    # ReadAfterChar sret pages (drive the loop gate)
NODE_BASE = 0x10068C00   # scripted operator-new results for CAIId nodes
ARRAY_ADDR = 0x10069000  # scripted operator-new result for m_pIdArray
STRIDE = 0x40


def _page(m, addr, text):
    b = text.encode('latin-1')
    m.uc.mem_write(addr - 12, struct.pack('<iii', 0, len(b), len(b)))
    m.uc.mem_write(addr, b + b'\0' * 4)


def _sscanf_action(m, raw):
    # "%i %s": parse the line page bytes, write through the raw &id and
    # idLine pointers.  Shared verbatim by both sides, so the call record
    # proves both sides parsed the same line text the same way.
    line_ptr, _fmt, id_ptr, buf_ptr = raw
    b = bytes(m.uc.mem_read(line_ptr, 64)).split(b'\0')[0]
    i, n = 0, len(b)
    while i < n and b[i] in b' \t':
        i += 1
    sign = 1
    if i < n and b[i] in b'+-':
        if b[i] == 0x2D:
            sign = -1
        i += 1
    v = 0
    while i < n and 0x30 <= b[i] <= 0x39:
        v = v * 10 + (b[i] - 0x30)
        i += 1
    val = sign * v
    while i < n and b[i] in b' \t':
        i += 1
    j = i
    while j < n and b[j] not in b' \t':
        j += 1
    tok = b[i:j]
    m.uc.mem_write(id_ptr, struct.pack('<i', val))
    m.uc.mem_write(buf_ptr, tok + b'\0')
    return 2, ('sscanf', val, tok.decode('latin-1'))


def _cstring_copy_action(m, raw):
    # ours-only CString copy ctor: *this->m_pchData = src->m_pchData.
    # rec=None makes machine.py mark the record inline_ok (absorbed from
    # the compared stream -- exe direct-constructs into the GetText sret),
    # mirroring the spec-level inline_ok used by action-less stubs.
    from unicorn.x86_const import UC_X86_REG_ECX
    this = m.uc.reg_read(UC_X86_REG_ECX)
    m.uc.mem_write(this, struct.pack('<I', raw[0]))
    return this, None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda k: addrs[k + '_' + side]
    BLK_PTR[0] = BLK_LO

    parsed = inp['lines']
    n = len(parsed)

    # deterministic fixture allocation order both sides -> same addresses
    this = blk_alloc(CASE['this_size'])
    nodes, caiids = [], []
    for _ in range(max(n, 1)):
        node = blk_alloc(0x10)
        cid = blk_alloc(0x10)
        nodes.append(node)
        caiids.append(cid)
    fastblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('faster', fastblk, 4, 'val')])

    off = ctx['off'][side]
    head = off['m_idList'] + 4          # CPtrList m_pNodeHead
    # base layout: vptr@0, bLoading@4, pRes@8, CResRef@0xC (12 bytes),
    # so pRes sits 12 bytes below m_fileName (header comments 0014/0018)
    pres_off = off['m_fileName'] - 12
    m.uc.mem_write(this + pres_off, struct.pack('<I', inp['pres']))
    # planted chain: CAIId {m_id@0, m_line@4} and CPtrList node
    # {next@0, prev@4, data@8}; contents are part of the heap compare
    chain = inp['chain']
    for i in range(max(n, 1)):
        cid = chain[i] if i < len(chain) else 0
        m.uc.mem_write(caiids[i], struct.pack('<II', cid, 0))
        m.uc.mem_write(nodes[i], struct.pack('<III',
            nodes[i + 1] if i + 1 < len(nodes) else 0, 0, caiids[i]))
    m.set_this(head, struct.pack('<I', nodes[0]))

    # text pages: one per parsed line for sscanf, ReadAfterChar sret
    # pages driving the inlined GetLength loop gate
    full = ''.join(l + '\n' for l in inp['all_lines'])
    _page(m, TEXT_PAGE, full)
    for i, line in enumerate(parsed):
        _page(m, LINE_BASE + i * STRIDE, line)
    rem_ptrs = []
    if n:
        rem_ptrs.append((REM_BASE + 0 * STRIDE,
                         '\n'.join(parsed) + '\n'))
        for i in range(n):
            rem_ptrs.append((REM_BASE + (i + 1) * STRIDE,
                             '\n'.join(parsed[i + 1:]) + '\n'
                             if i + 1 < n else ''))
    else:
        rem_ptrs.append((REM_BASE, ''))
    for addr, txt in rem_ptrs:
        _page(m, addr, txt)

    # scripted operator new: one CAIId per parsed line, then the array
    new_rets = [NODE_BASE + i * STRIDE for i in range(n)]
    if inp['faster'] and not inp['neg']:
        new_rets.append(ARRAY_ADDR)
    m.set_arg('faster', 0, struct.pack('<I', inp['faster']))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # CRes helper calls: exe inlines the CResHelper::Request pRes gate
    # (call only when pRes != 0), ours calls the out-of-line helper
    # always -> one-sided count absorbed by inline_ok on both stubs
    stub('CResHelper::Request', a('req'), 'thiscall', 0, 0,
         arg_masks=[0], inline_ok=True)
    stub('CResText::Demand', a('dem'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    stub('CResText::Release', a('rel'), 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0})
    # ours inlines the header-defined CResText::GetText (CResText.h:11)
    # and materializes the return with the out-of-line copy ctor; the exe
    # direct-constructs into the sret slot -> gt is exe-side only, absorbed
    # by inline_ok, and the ours-only copy ctor absorbs ours' side
    stub('CResText::GetText', a('gt'), 'thiscall', 1, 4,
         rets_writes=[[(0, [TEXT_PAGE])]], ret='arg0', inline_ok=True)

    # CString helpers (no-ops; trim/upper-free pipeline, c40a790 pattern)
    stub('CString::operator=(LPCSTR)', a('ctostr'), 'thiscall', 1, 4,
         default={'ret': 0})
    stub('CString::TrimLeft', a('triml'), 'thiscall', 0, 0)
    stub('CString::TrimRight', a('trimr'), 'thiscall', 0, 0)
    stub('CString::~CString', a('csdtor'), 'thiscall', 0, 0,
         inline_ok=True)
    if side == 'ours':
        stub('CString::CString()', addrs['csdef_ours'], 'thiscall', 0, 0,
             inline_ok=True)
        stub('CString::CString(const CString&)',
             addrs['csdefcopy_ours'], 'thiscall', 1, 4,
             action=_cstring_copy_action, inline_ok=True)
        # ours' memset(fileName, 0, 0x100) at 0x472465 goes through the
        # __imp__ thunk; a from-scratch link leaves the IAT slot unbound
        # (jumps into garbage -> UC_ERR_INSN_INVALID), so bind it
        stub('memset', addrs['mset_ours'], 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})

    # text pipeline: sret-first cdecl, script the sret slot to the next
    # remaining-text page (ReadAfterChar) / the literal line (ReadToChar)
    rac_writes = [[(0, [p])] for p, _ in rem_ptrs]
    stub('CAIUtil::ReadAfterChar', a('rac'), 'cdecl', 3, 0,
         ret='arg0', rets_writes=rac_writes, default={'ret': 0})
    rtc_writes = [[(0, [LINE_BASE + i * STRIDE])] for i in range(n)]
    stub('CAIUtil::ReadToChar', a('rtc'), 'cdecl', 3, 0,
         ret='arg0', rets_writes=rtc_writes, default={'ret': 0})

    # sscanf("%i %s", &id, idLine): shared Python callable action
    stub('sscanf', a('scn'), 'cdecl', 4, 0, action=_sscanf_action)

    # op=(const CString&) copies the sret page pointer through
    stub('CString::operator=(const CString&)', a('cseq'), 'thiscall',
         1, 4, action='assign_ecx', deref=True, default={'ret': 0})

    # operator new: scripted per set (CAIId nodes then the id array)
    stub('operator new', a('newop'), 'cdecl', 1, 0,
         rets=list(new_rets), default={'ret': 0})

    # AddTail: stubbed no-op on both sides so the planted chain is the
    # compared list state; the per-iteration call record is load-bearing
    stub('CPtrList::AddTail', a('atl'), 'thiscall', 1, 4,
         default={'ret': 0})

    # walk probe: m_pIdArray / m_nArray / m_faster + first array slots
    def _probe():
        arr = struct.unpack('<I', bytes(m.uc.mem_read(
            m.this_addr + off['m_pIdArray'], 4)))[0]
        na = struct.unpack('<i', bytes(m.uc.mem_read(
            m.this_addr + off['m_nArray'], 4)))[0]
        fa = struct.unpack('<I', bytes(m.uc.mem_read(
            m.this_addr + off['m_faster'], 4)))[0]
        slots = []
        if arr and na > 0:
            k = min(na, 12)
            slots = list(struct.unpack('<%dI' % k, bytes(
                m.uc.mem_read(arr, 4 * k))))
        return ('end', arr, na, fa, tuple(slots))
    m.at_end.append(_probe)
    return m


def _s(name, lines, faster, chain, neg=False, pres=0x600DC0DE):
    all_lines = ('IDS',) + lines if lines else ()
    return dict(name=name, lines=tuple(lines), faster=faster, neg=neg,
                pres=pres, all_lines=all_lines, chain=tuple(chain))


SETS = {
    # pRes == NULL: block skipped entirely (all tail fields stay 0)
    's01-null-res': _s('null-res', (), 1, (0,)),
    # empty text: GetText/Release/ReadAfterChar run, loop 0 iterations,
    # m_faster arm still runs with maxId=0 -> m_nArray=1
    's02-empty-text': _s('empty-text', (), 1, (0,)),
    # one positive id with faster: maxId=5, m_nArray=6, array[5] set
    's03-one-line-faster': _s('one-line-faster', ('5 GOBLIN',), 1, (5,)),
    # negative id: negatives set -> m_faster forced FALSE, no array arm
    's04-negative-id': _s('negative-id', ('-3 DRAGON',), 1, (0,), neg=True),
    # faster == FALSE: m_faster 0 even with a valid id
    's05-faster-false': _s('faster-false', ('2 ANT',), 0, (0,)),
    # id == 0 edge: array slot 0 written; chain carries ids 0 and 3
    's06-zero-id': _s('zero-id', ('0 SLIME', '3 BAT'), 1, (0, 3)),
    # multiple lines: maxId = 9, m_nArray = 10, slots 1/9/4 filled
    's07-multi-line-maxid': _s('multi-line-maxid',
                               ('1 A', '9 B', '4 C'), 1, (1, 9, 4)),
}
