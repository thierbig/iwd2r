"""0x4F57A0 CMessageFamiliarRemoveResRef::CMessageFamiliarRemoveResRef(&CResRef,B,B,H,H).

Vanilla (evidence docs/evidence/4F57A0.md + disasm): SEH frame (dropped),
base CMessage(H,H) prologue inlined (base vtable 0x847b40 -> this+0,
caller -> this+8, target -> this+4), then the member m_resRef at
this+0xC: default ctor 0x78A960 (zeroes 8 bytes, receiver this+0xC,
REAL on both sides), derived vtable 0x84D1A0 -> this+0, then
CResRef::operator= 0x78AC30 -- the by-value-returning sret form:
copies the source's two dwords to BOTH the ecx receiver (this+0xC) and
the hidden return slot ([esp+4], a stack scratch temp), `ret 8`.
Finally nAlignment (param_2) -> BYTE this+0x14, nLevel (param_3) ->
BYTE this+0x15.  Ours (src/CMessage.cpp:25306) is the same shape through
the out-of-line base ctor; its generated member init default-ctors
m_resRef and the body runs CResRef::operator=(const CResRef&)
(src/CResRef.cpp -- raw 8-byte memcpy, returns by value so ours also
writes an equal-valued retslot).

No stubs: the CResRef ctor/op= run REAL both sides (precedent
c40a1d0/c40a8f0 -- CResRef is a plain 8-byte RESREF with no heap).  The
source resref lives in a planted 8-byte data block reached through a
'val' cell; set1 uses lowercase bytes -- 0x78AC30 copies raw dwords
(no NUL loop, no uppercasing) and ours is a raw memcpy, so lowercase
must survive verbatim on both sides (discriminates against the
uppercasing operator=(const char*) overload 0x78AD40).  vptr_norm makes
the vtable store-order difference final-state neutral; set3 pushes dead
high-word garbage on the BYTE params: both sides must mask at the
declared width.  Returns 'ptr'.  sizeof 0x18 both sides (highest store
BYTE +0x15; ours CMessage.h).
"""

CASE = {
    'name': 'CMessageFamiliarRemoveResRef::CMessageFamiliarRemoveResRef',
    'short': 'MsgFamiliarRemoveResRef::ctor',
    'exe': 0x4F57A0,
    'ours': 'CMessageFamiliarRemoveResRef::CMessageFamiliarRemoveResRef',
    'convention': 'thiscall',
    'this_class': 'CMessageFamiliarRemoveResRef',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    resref = blk_alloc(8)
    lits = {k: blk_alloc(4) for k in
            ('resRef', 'nAlignment', 'nLevel', 'caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('resRef', lits['resRef'], 4, 'val'),
                 ('nAlignment', lits['nAlignment'], 4, 'val'),
                 ('nLevel', lits['nLevel'], 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])
    m.set_arg('resRef', 0, struct.pack('<I', resref))
    for k in ('nAlignment', 'nLevel', 'caller', 'target'):
        m.set_arg(k, 0, struct.pack('<I', inp.get(k, 0) & 0xFFFFFFFF))
    m.uc.mem_write(resref, inp.get('resref_bytes', b'myfam001'))
    return m


SETS = {
    # lowercase survives verbatim: exe 0x78AC30 is a raw dword copy, ours
    # a raw memcpy -- no uppercasing on either side
    'set1-lowercase': dict(nAlignment=3, nLevel=11, caller=7, target=42),
    'set2-zeros': dict(),
    'set3-extremes': dict(nAlignment=0xFFFFFF03, nLevel=0xFFFFFF80,
                          caller=0xFFFFFFFF, target=0x80000000,
                          resref_bytes=b'MYFAM001'),
    'set4-sentinel': dict(nAlignment=0x1F, nLevel=0x2E, caller=0x11223344,
                          target=0x55667788,
                          resref_bytes=b'\0\0\0\0\0\0\0\0'),
}
