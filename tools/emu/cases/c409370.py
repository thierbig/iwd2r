"""0x409370 CMessageSetTrigger::~CMessageSetTrigger -- the complete dtor.

exe 0x409370 (annotate): three CString_Destruct 0x7FCC1A calls at
this+0x12 (CAITrigger::m_triggerCause::m_sName inside m_trigger) and
this+0x5A/+0x5E (m_string1/m_string2), then the base CMessage vtable
0x847B40 into this+0; SEH scope frame (dropped).  Ours is the
empty-body ~CMessageSetTrigger (src/CMessage.cpp:19289) whose
generated chain is the same three CStrings via the real ~CAITrigger /
~CAIObjectType member dtors (empty bodies, src/CAITrigger.cpp:74,
src/CAIObjectType.cpp:606) plus the base dtor's vtable store.

Fixture (c40dae0 plumbing recipe): the three CString pchData slots all
point at one shared LOCKED buffer (CStringData header nRefs = -1 at
pch-12, MFC locked strings are never freed) and the CString dtors are
stubbed inline_ok no-op on both sides -- ours' compat CString dtor
need not honor the locked convention then.  The member-dtor chain and
the vtable stores stay REAL on both sides; vptr_norm normalizes the
own-image vtables.
"""

import struct

CASE = {
    'name': 'CMessageSetTrigger::~CMessageSetTrigger',
    'short': 'CMessageSetTrigger-dtor',
    'exe': 0x409370,
    'ours': ('map', '??1CMessageSetTrigger@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}

# pchData slots planted with the locked buffer (m_trigger at this+0xC:
# triggerCause name +0x12, strings +0x5A/+0x5E)
PCH_SLOTS = (0x12, 0x5A, 0x5E)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # one LOCKED CString buffer for every planted pchData
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12
    for off in PCH_SLOTS:
        m.uc.mem_write(this + off, struct.pack('<I', PCH))

    m.add_stub({'name': 'CString dtor', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': None,
                'inline_ok': True})
    return m


SETS = {
    # single arm -- member teardown has no inputs
    'set1-teardown': dict(),
}
