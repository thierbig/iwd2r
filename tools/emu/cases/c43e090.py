"""0x43E090 CMessageDisplayText::~CMessageDisplayText -- member teardown.

exe 0x43E090 (docs/evidence/43E090.md, objdump): SEH frame (push -1 /
push 0x809c13 / fs:[0]), then the VC6-generated member teardown INLINED
-- `lea ecx,[esi+0x10]` call 0x7fcc1a (CString dtor, m_text) then
`lea ecx,[esi+0xc]` call 0x7fcc1a (m_name; declared m_name 0xC, m_text
0x10 in src/CMessage.h:898 so reverse-declaration order), then the base
CMessage dtor's vptr reset `mov [esi],0x847b40` (CMessage's vtable --
the compiler skips the derived vptr store because no virtual runs
inside), SEH restore, plain `ret` (complete-object ??1...UAE@XZ).
ours ??1CMessageDisplayText@@UAE@XZ (CMessage.cpp:13480, empty body)
must tear down the same two members in the same order; ours' codegen
may additionally store the derived vptr on entry, which vptr_norm
leaves as an EQUAL(state) store-scheduling difference at worst.

Fixture (c40e4b0 recipe): the CString dtors are stubbed inline_ok
no-op on both sides (arg_masks [None] so the receivers this+0x10 /
this+0xC are compared -- order and offsets pinned), ours' empty
??1CMessage@@UAE@XZ is a harmless single-side inline_ok stub in case
the out-of-line base dtor fires.  'locked-pch' plants a LOCKED
CStringData (nRefs = -1) buffer under both pchData slots; the dtor
stub never derefs it, the set pins that the stubbed calls still see
the planted receivers.

Sets: 'default' (0xAA-prefilled this) and 'locked-pch'.
"""

CASE = {
    'name': 'CMessageDisplayText::~CMessageDisplayText',
    'short': 'CMessageDisplayText dtor',
    'exe': 0x43E090,
    'ours': ('map', '??1CMessageDisplayText@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayText',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'cmd_ours': ('map', '??1CMessage@@UAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(0, b'\xAA' * CASE['this_size'])

    if inp.get('locked'):
        # one LOCKED CString buffer under both pchData slots (never
        # deref'd -- the dtor stub is a no-op; plant proves receivers)
        sbuf = blk_alloc(0x20)
        m.uc.mem_write(sbuf, b'\xff\xff\xff\xff' + b'\x04\x00\x00\x00'
                       + b'\x04\x00\x00\x00' + b'AB\x00\x00')
        pch = sbuf + 12
        m.uc.mem_write(this + 0xC, pch.to_bytes(4, 'little'))
        m.uc.mem_write(this + 0x10, pch.to_bytes(4, 'little'))

    # --- inert plumbing stubs ---
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None], 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CMessage::~CMessage', 'kind': 'code',
                    'addr': addrs['cmd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None], 'inline_ok': True})
    return m


SETS = {
    'default': dict(),
    'locked-pch': dict(locked=1),
}
