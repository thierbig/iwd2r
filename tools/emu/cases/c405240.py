"""0x405240 CMessageAddAction::~CMessageAddAction -- the complete dtor.

exe 0x405240 (annotate): five CString_Destruct 0x7FCC1A calls at
this+0xE/+0x4A/+0x86 (the three CAIObjectType::m_sName inside
m_action) and this+0xCE/+0xD2 (m_string1/m_string2), then the base
CMessage vtable 0x847B40 into this+0; SEH scope frame (dropped).  The
deleting entry 0x405220 tail-calls this.  Ours is the empty-body
~CMessageAddAction (src/CMessage.cpp:10707) whose generated chain is
the same five CStrings via the real ~CAIAction / ~CAIObjectType
member dtors (empty bodies, src/CAIAction.cpp:269,
src/CAIObjectType.cpp:606) plus the base dtor's vtable store.

Fixture (c40dae0 plumbing recipe): the five CString pchData slots all
point at one shared LOCKED buffer (CStringData header nRefs = -1 at
pch-12, MFC locked strings are never freed) and the CString dtors are
stubbed inline_ok no-op on both sides -- ours' compat CString dtor
need not honor the locked convention then.  The member-dtor chain and
the vtable stores stay REAL on both sides; vptr_norm normalizes the
own-image vtables so the comparison still asks "a vptr was stored at
0, derived then base".  The CAIObjectType/CAIAction/CAITrigger dtors
are real compared calls on both sides (exe inlines them into the
member addresses, ours the map-named ??1 chain).
"""

import struct

CASE = {
    'name': 'CMessageAddAction::~CMessageAddAction',
    'short': 'CMessageAddAction-dtor',
    'exe': 0x405240,
    'ours': ('map', '??1CMessageAddAction@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageAddAction',
    'this_size': 0xDC,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}

# pchData slots planted with the locked buffer (m_action at this+0xC:
# actorID name +0xE, acteeID +0x4A, acteeID2 +0x86, strings +0xCE/+0xD2)
PCH_SLOTS = (0xE, 0x4A, 0x86, 0xCE, 0xD2)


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
