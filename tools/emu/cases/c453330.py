"""0x453330 CMessageEndGame::~CMessageEndGame -- member teardown.

exe 0x453330 (objdump): SEH frame (push -1 / push 0x80b0c7 / fs:[0]),
then the VC6-generated teardown INLINED -- esi = this+0x14 (the CAIAction
member) and five CString dtor calls 0x7fcc1a in reverse-declaration
order: esi+0xc6 (m_string2, blk+0xda), esi+0xc2 (m_string1, blk+0xd6),
esi+0x7a (m_acteeID2's CString m_sName at CAIObjectType+0, blk+0x8e),
esi+0x3e (m_acteeID's, blk+0x52), esi+2 (m_actorID's, blk+0x16) -- each
CAIObjectType holds a CString m_sName as its first member and the exe
inlines its destruction straight into the CAIAction teardown -- then the
base CMessage dtor's vptr reset mov [edi],0x847b40, SEH restore, plain
ret.  exe makes NO CAIObjectType dtor calls (POD members, fully inlined).

ours ??1CMessageEndGame@@UAE@XZ (CMessage.cpp:28950, empty body) tears
down the same members through real out-of-line callees: real
??1CAIAction@@QAE@XZ (0x46aaf0) calls the stubbed ??1CString@@QAE@XZ on
the same five receivers in the same order, plus real ??1CAIObjectType
@@QAE@XZ runs whose own stubbed m_sName dtor call lands on the same
receivers; the out-of-line ??1CMessage@@UAE@XZ base dtor call is a
harmless single-side inline_ok stub (exe inlines it to the vptr store).

Fixture (c43e090 recipe): the CString dtors are stubbed NO inline_ok on
both sides -- arg_masks [None] so the receivers are compared and the
calls lane itself pins order and offsets (5/5).  'locked-pch' plants a
LOCKED CStringData (nRefs = -1) buffer under both pchData slots; the
dtor stub never derefs it.

Sets: 'default' (0xAA-prefilled this) and 'locked-pch'.
"""

CASE = {
    'name': 'CMessageEndGame::~CMessageEndGame',
    'short': 'CMessageEndGame dtor',
    'exe': 0x453330,
    'ours': ('map', '??1CMessageEndGame@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageEndGame',
    'this_size': 0xEA,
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
        m.uc.mem_write(this + 0xD6, pch.to_bytes(4, 'little'))
        m.uc.mem_write(this + 0xDA, pch.to_bytes(4, 'little'))

    # --- inert plumbing stubs ---
    # CString dtor: compared on both sides (no inline_ok) -- the calls
    # lane pins the five receivers and their reverse-declaration order.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None]})
    if side == 'ours':
        m.add_stub({'name': 'CMessage::~CMessage', 'kind': 'code',
                    'addr': addrs['cmd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None], 'inline_ok': True})
    return m


SETS = {
    'default': dict(),
    'locked-pch': dict(locked=1),
}
