"""0x40EA70 CAIConditionResponse::Read(CString sData) (thiscall, by-value
CString; evidence docs/evidence/40EA70.md pending, listing
/tmp/task-146d/40EA70.txt).

Straight-line glue, no branches: the exe builds the marker CString
("CO\n" at 0x40EA7-0x40EAB1 via the char* ctor 0x7FCC88), calls
CAIUtil::ReadBetween (0x421390, cdecl with hidden sret at [esp]: the
by-ref sData and the by-value marker copy), assigns the result into the
sConditionData temp (op=(CString const&) 0x7FCD07), copy-constructs it
(0x7FC98F) and hands the copy to CAICondition::Read on `this` (0x404290,
0x40EAF6-0x40EAF8); then the same shape with "RS\n" (0x40EB04-0x40EB18)
into CAIResponseSet::Read on this+0x1C (0x40E770, 0x40EB4E-0x40EB51).
Five ~CString calls (0x7FCC1A) tear down the temps.  ret 4, no value.

Fixture (c4102b0 shape): all CString plumbing stubbed inline_ok with
pointer-copy/no-op actions (both sides share the 4-byte pchData layout);
the two locals' default ctor is ours-only (exe inlines the empty-static
store) so it is inline_ok too.  ReadBetween is scripted per call with
rets/rets_writes: call 1 returns + stores the planted CO buffer pointer,
call 2 the RS one -- order and values pin which marker feeds which
half.  The two ::Read stubs are compared for real (this unmasked, the
CString arg masked -- caller-stack temp) and each writes its own marker
dword into its receiver, so the final this state proves the receivers
(this+0 / this+0x1C).  Nothing reads the file text, so two sets vary
only the planted file buffer.
"""

import struct

CASE = {
    'name': 'CAIConditionResponse::Read',
    'short': 'CAIConditionResponse::Read',
    'exe': 0x40EA70,
    'ours': ('map', '?Read@CAIConditionResponse@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIConditionResponse',
    'this_size': 0x3C,          # m_condition 0x1C + m_responseSet 0x20
    'members': (),
    'field_mapped': False,
    'extra': {
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cc0_ours': ('map', '??0CString@@QAE@XZ'),
        'cch_orig': 0x7FCC88,
        'cch_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'ceq_orig': 0x7FCD07,
        'ceq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'rb_orig': 0x421390,
        'rb_ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
        'crd_orig': 0x404290,
        'crd_ours': ('map', '?Read@CAICondition@@QAEXVCString@@@Z'),
        'rrd_orig': 0x40E770,
        'rrd_ours': ('map', '?Read@CAIResponseSet@@QAEXVCString@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    argb = blk_alloc(4)
    s_file = blk_alloc(0x40)
    s_co = blk_alloc(0x40)
    s_rs = blk_alloc(0x40)
    s_empty = blk_alloc(0x40)
    FILE_PTR = s_file + 12
    CO_PTR = s_co + 12
    RS_PTR = s_rs + 12
    EMPTY_PTR = s_empty + 12

    def plant(blk, data):
        m_w = struct.pack('<iii', 1, len(data), len(data))
        # mem_write needs the machine; do it after construction below
        return m_w, data + b'\0'

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sData', argb, 4, 'val')])
    for blk, (hdr, data) in ((s_file, plant(0, inp.get('file', b''))),
                             (s_co, plant(0, b'')),
                             (s_rs, plant(0, b'')),
                             (s_empty, plant(0, b''))):
        m.uc.mem_write(blk, hdr)
        m.uc.mem_write(blk + 12, data)
    m.set_arg('sData', 0, struct.pack('<I', FILE_PTR))
    # this prefilled 0xAA: only the two ::Read stub markers may land
    m.set_this(0, struct.pack('<I', 0xAAAAAAAA) * (size // 4))

    # --- CString plumbing, shared names, inline_ok (c4102b0) ---
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['cc0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'action': 'store_this', 'stores': [(0, 4, EMPTY_PTR)],
                    'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': addrs['cch_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'store_this', 'stores': [(0, 4, EMPTY_PTR)],
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(CString const&)', 'kind': 'code',
                'addr': addrs['ceq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})

    # --- ReadBetween: cdecl sret at slot 0 (EAX returns the slot itself,
    # 'ret':'arg0'); call 1 writes the CO block pointer as the result's
    # pchData, call 2 the RS block pointer ---
    m.add_stub({'name': 'CAIUtil::ReadBetween', 'kind': 'code',
                'addr': addrs['rb_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'ret': 'arg0',
                'rets_writes': [[(0, [CO_PTR])], [(0, [RS_PTR])]],
                'inline_ok': True})

    # --- compared ::Read stubs: CString passes BY VALUE as the raw 4-byte
    # pchData (slot 1 unmasked -- both sides hold the same synthetic CO/RS
    # pointer), and each stub plants its marker through ECX into its own
    # receiver (this+0 / this+0x1C), so the compared 'this' write lane
    # proves which member each Read targeted ---
    m.add_stub({'name': 'CAICondition::Read', 'kind': 'code',
                'addr': addrs['crd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': 'store_this', 'stores': [(0, 4, 0xC0DE0001)],
                'ret': 'ecx'})
    m.add_stub({'name': 'CAIResponseSet::Read', 'kind': 'code',
                'addr': addrs['rrd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'action': 'store_this', 'stores': [(0, 4, 0xC0DE0002)],
                'ret': 'ecx'})
    return m


SETS = {
    'set1-file': dict(file=b'CO\ncond\nRS\nresp\n'),
    'set2-empty-file': dict(file=b''),
}
