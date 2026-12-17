"""0x40A790 CAIIdList::Find(this, CString name, BOOL caseSensitive) -> CAIId*.

Evidence docs/evidence/40A790.md; survey docs/survey-203-emu-3.md row 106.
Exe body 0x40A790..0x40A8D? (ret 8): trims the by-value CString name,
walks the MFC CPtrList at this+0x1C (node {next@0, data@8}; CAIId
{m_id@0, m_line CString@4}), calls CAIUtil::ReadToChar(node->m_line, '(')
returning a CString by value (sret hidden arg), assigns it to the local
funcName CString, trims funcName, then compares name/funcName via CRT
strcmp 0x7E7A54; caseSensitive == FALSE calls CString::MakeUpper on both
strings before the compare.  Returns the matching CAIId* (or NULL).

Ours (src/CAIIdList.cpp) compiles to the same shape with per-side
CString helper calls: TrimLeft/TrimRight/MakeUpper/op=(CString&)/dtor,
CAIUtil::ReadToChar (map 0x489720), and CString::Compare (inlined byte
loop in compat/mfc_string.cpp at 0x8FC6A0) instead of exe CRT strcmp.
CString helpers are stubbed on both sides with the same names and scripted
results/call records; trim/make-upper are no-ops (all fixture strings are
preseeded trimmed and uppercase, so those helpers are identities), while
ReadToChar is scripted per node via rets_writes into its sret slot and
CString::operator=(const CString&) copies that fixture pointer through
(fixture pages live in the emulator STACK region, so representation writes
drop).  The compare is stubbed on both sides under one name
'CStringCompare': exe cdecl strcmp arguments vs ours thiscall
CString::Compare(ecx=&name stack slot, psz=funcName pointer); arg 0
normalizes to STACK* on both sides, arg 1 is compared by its pointed-to
bytes (arg_cstr), and scripted returns match the preseeded strings.

The list fixture uses deterministic blk_alloc order both sides so every
node/CAIId pointer compares; head is planted at m_idList+4 (this+0x1C on
both layouts).  Sets cover case-sensitive match first/last, no match,
empty list, case-insensitive match with MakeUpper call counts, and an
empty name/funcName match.  Expected verdict EQUAL on every set.
"""

import struct

CASE = {
    'name': 'CAIIdList::Find',
    'short': 'CAIIdList::Find',
    'exe': 0x40A790,
    'ours': ('map', '?Find@CAIIdList@@QBEPAVCAIId@@VCString@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_idList',),
    'field_mapped': False,
    'extra': {
        'triml_orig': 0x7FAF47,
        'triml_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'trimr_orig': 0x7FAEFB,
        'trimr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'upper_orig': 0x7FD0F0,
        'upper_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'rtc_orig': 0x4215F0,
        'rtc_ours': ('map', '?ReadToChar@CAIUtil@@SA?AVCString@@AAV2@D@Z'),
        'cseq_orig': 0x7FCD07,
        'cseq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'csdef_ours': ('map', '??0CString@@QAE@XZ'),
        'strcmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
    },
    'returns': 'ptr',
}

# Fixed stack-region string pages (writes to the emulator stack drop).
NAME_PAGE = 0x10060000
FUNC_BASE = 0x10061000
LINE_BASE = 0x10063000
STRIDE = 0x40


def _page(m, addr, text):
    b = text.encode('latin-1')
    m.uc.mem_write(addr - 12, struct.pack('<iii', 0, len(b), len(b)))
    m.uc.mem_write(addr, b + b'\0' * 4)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    # deterministic fixture allocation order both sides -> same addresses
    this = blk_alloc(CASE['this_size'])
    funcs = inp['funcs']
    nodes, caiids = [], []
    for i in range(len(funcs)):
        node = blk_alloc(0x10)
        cid = blk_alloc(0x10)
        nodes.append(node)
        caiids.append(cid)

    nameblk = blk_alloc(4)
    csblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', nameblk, 4, 'val'),
                 ('caseSensitive', csblk, 4, 'val')])

    # CString data pages (header at page-12, chars at page)
    _page(m, NAME_PAGE, inp['name'])
    m.set_arg('name', 0, struct.pack('<I', NAME_PAGE))
    m.set_arg('caseSensitive', 0, struct.pack('<I', inp['cs']))

    func_ptrs = []
    for i, fn in enumerate(funcs):
        p = FUNC_BASE + i * STRIDE
        _page(m, p, fn)
        func_ptrs.append(p)
        lp = LINE_BASE + i * STRIDE
        _page(m, lp, fn + '(')
        # CAIId { m_id@0, m_line CString@4 } / list node {next@0,prev@4,data@8}
        m.uc.mem_write(caiids[i], struct.pack('<II', 100 + i, lp))
        m.uc.mem_write(nodes[i], struct.pack('<III',
            nodes[i + 1] if i + 1 < len(nodes) else 0, 0, caiids[i]))

    head = ctx['off'][side]['m_idList'] + 4   # CPtrList m_pNodeHead
    m.set_this(head, struct.pack('<I', nodes[0] if nodes else 0))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # CString helper stubs (no-ops; fixture strings are preseeded trimmed
    # and uppercase so trim/upper are identities in the driven sets)
    stub('CString::TrimLeft', addrs['triml_' + side], 'thiscall', 0, 0)
    stub('CString::TrimRight', addrs['trimr_' + side], 'thiscall', 0, 0)
    stub('CString::MakeUpper', addrs['upper_' + side], 'thiscall', 0, 0)
    stub('CString::~CString', addrs['csdtor_' + side], 'thiscall', 0, 0)
    if side == 'ours':
        stub('CString::CString()', addrs['csdef_ours'], 'thiscall', 0, 0,
             inline_ok=True)

    # CAIUtil::ReadToChar(sret, CString& line, char '(') -- static cdecl,
    # hidden sret first stack arg; scripted per-node result pointer.
    rt_writes = [[(0, [p])] for p in func_ptrs]
    stub('CAIUtil::ReadToChar', addrs['rtc_' + side], 'cdecl', 3, 0,
         ret='arg0', rets_writes=rt_writes, default={'ret': 0})

    # funcName = ReadToChar result (copy the fixture pointer through)
    stub('CString::operator=(const CString&)', addrs['cseq_' + side],
         'thiscall', 1, 4, action='assign_ecx', deref=True,
         default={'ret': 0})

    # compare: exe CRT strcmp(name, funcName) vs ours
    # CString::Compare(this=&name stack slot, psz=funcName)
    if side == 'orig':
        stub('CStringCompare', addrs['strcmp_orig'], 'cdecl', 2, 0,
             arg_cstr=[False, True], rets=list(inp['cmp_rets']),
             default={'ret': 1})
    else:
        stub('CStringCompare', addrs['cmp_ours'], 'thiscall', 1, 4,
             arg_cstr=[None, True], rets=list(inp['cmp_rets']),
             default={'ret': 1})
    return m


def _s(name, funcs, cmp_rets, cs=0):
    return dict(name=name, funcs=tuple(funcs), cmp_rets=tuple(cmp_rets), cs=cs)


SETS = {
    # case-sensitive, match first node
    's01-cs-match-first': _s('ATTACK', ('ATTACK', 'MOVE'), (0, 1), cs=1),
    # case-sensitive, skip first then match second
    's02-cs-match-second': _s('MOVE', ('ATTACK', 'MOVE'), (1, 0), cs=1),
    # case-sensitive no match, walks all three nodes -> NULL
    's03-cs-no-match': _s('CAST', ('ATTACK', 'MOVE', 'IDLE'), (1, 1, 1),
                          cs=1),
    # empty list: no loop, NULL
    's04-empty-list': _s('ATTACK', (), (), cs=1),
    # case-insensitive match third node: MakeUpper fires 2x per iteration
    's05-ci-match-third': _s('IDLE', ('ATTACK', 'MOVE', 'IDLE'),
                             (1, 1, 0), cs=0),
    # empty name / empty funcName match with case-sensitive compare
    's06-cs-empty-name': _s('', ('', 'OTHER'), (0, 1), cs=1),
}
