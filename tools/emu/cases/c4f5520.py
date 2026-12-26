"""CASE 0x4F5520 CMessageEnterStoreMode::CMessageEnterStoreMode -> CMessage*
(ours CMessageEnterStoreMode::CMessageEnterStoreMode, src/CMessage.cpp:14671;
thiscall ret 0x18.  Params: [esp+4]=&cAIProprietor, [esp+8]=&cAICustomer,
[esp+0xC]+[esp+0x10]=cResStore BY VALUE (8 bytes -- two stack dwords, Ghidra's
param_3+param_4), [esp+0x14]=caller, [esp+0x18]=target.  this_size 0x8C:
vptr +0, targetId +4, callerId +8, m_cAIProprietor +0xC (0x3C bytes),
m_cAICustomer +0x48, m_cResStore +0x84 (8 bytes).

Shape (exe): the base CMessage ctor is INLINED (vtable 0x847b40 + targetId/
callerId stores), then the two member CAIObjectTypes are constructed by the
11-arg ctor 0x40AE80 with the all-defaults constant list (0 x8, -1, 0, 0 --
44 stack bytes per call), CResRef::CResRef 0x78A960 zeroes this+0x84, the
final vtable 0x84d114 lands, and the body runs CAIObjectType::Set 0x40B6E0
twice (recv this+0xC / this+0x48, arg = the incoming refs) and the SRET
CResRef::operator= 0x78AC30 (recv this+0x84, stack args retslot+&param --
copies the incoming 8 bytes to this+0x84).  Ours mirrors every callee
out-of-line: the 11-arg ctor IS ours' default ctor (src/CAIObjectType.h:418
declares every parameter defaulted; defined at src/CAIObjectType.cpp:535, so
the call site pushes the same constants), Set is out-of-line, and the CResRef
ctor/operator= are out-of-line in CResRef.cpp.

Fixture doctrine (c403fb0): the CAIObjectType contracts are out of scope
(Bart's lane) -- ctor and Set are stubbed under shared names on BOTH sides
(the exe's 0x40AE80/0x40B6E0 vs ours' map-resolved COMDATs), so their
internals (empty-CString store, CString op=) never run on either side and the
comparison is the orchestration: which callee, which receiver, which arg.
The CResRef ops run REAL on both sides (c4f57a0: plain 8-byte copies, no
heap; both sides take the SRET op= with a discarded stack retslot).  The
two CAIObjectType parameter cells are never dereferenced (ctor and Set are
stubbed), so their bytes beyond the planted sentinels are inert.  The exe's
SEH frame writes are stack scratch; the base-vs-final vtable store pair is
normalized by vptr_norm on both sides (each side stores its own image's
constants).

Expected verdict: EQUAL(state) -- identical stub call records (ctor x2 with
the 11-constant list at receivers this+0xC/this+0x48, Set x2 with the incoming
refs) and identical final states (vptr zeroed, targetId/callerId, the 8
resref bytes at this+0x84 via the real op=).
"""
import struct

CASE = {
    'name': 'CMessageEnterStoreMode::CMessageEnterStoreMode',
    'short': 'ctor: stubbed CAIObjectType ctor/Set pairs, real CResRef ctor+op=, '
             'by-value CResRef param (2 stack dwords)',
    'exe': 0x4F5520,
    'ours': 'CMessageEnterStoreMode::CMessageEnterStoreMode',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterStoreMode',
    'this_size': 0x8C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {
        'objctor_orig': 0x40AE80,   # exe CAIObjectType::CAIObjectType (11-arg)
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,       # exe CAIObjectType::Set
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
    },
}

THIS_SIZE = 0x8C
AIOBJ_SIZE = 0x3C


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    prop = blk_alloc(AIOBJ_SIZE)      # &cAIProprietor -- never dereferenced
    cust = blk_alloc(AIOBJ_SIZE)      # &cAICustomer -- never dereferenced
    reslo = blk_alloc(4)              # by-value CResRef, low dword
    reshi = blk_alloc(4)              # by-value CResRef, high dword
    lits = {k: blk_alloc(4) for k in ('caller', 'target')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('cAIProprietor', prop, AIOBJ_SIZE, 'ref'),
                 ('cAICustomer', cust, AIOBJ_SIZE, 'ref'),
                 ('cResStore_lo', reslo, 4, 'val'),
                 ('cResStore_hi', reshi, 4, 'val'),
                 ('caller', lits['caller'], 4, 'val'),
                 ('target', lits['target'], 4, 'val')])

    # By-value CResRef bytes: pushed as two dwords at [esp+0xC]/[esp+0x10];
    # both sides' real op= copies these to this+0x84.
    rr = inp.get('resref', b'mystore01')
    m.uc.mem_write(reslo, rr[:4])
    m.uc.mem_write(reshi, rr[4:8])
    # CAIObjectType param sentinels (inert: ctor and Set are stubbed).
    m.uc.mem_write(prop, struct.pack('<II', 0x03010101, 0x01020304))
    m.uc.mem_write(cust, struct.pack('<II', 0x05050505, 0x06050403))
    for k in ('caller', 'target'):
        m.set_arg(k, 0, struct.pack('<I', inp.get(k, 0) & 0xFFFFFFFF))

    which = 'orig' if side == 'orig' else 'ours'

    def stub(name, addr, nargs, pop, inline=False):
        m.add_stub({'name': name, 'addr': addr, 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
                    'inline_ok': inline})

    stub('CAIObjectType::ctor', addrs['objctor_' + which], 11, 44, inline=True)
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    return m


SETS = {
    'set1-basic': dict(caller=7, target=42, resref=b'mystore01'),
    'set2-zeros': dict(caller=0, target=0, resref=b'\0' * 8),
    'set3-extremes': dict(caller=0xFFFFFFFF, target=0x80000000,
                          resref=b'\xff' * 8),
    'set4-sentinel': dict(caller=0x11223344, target=0x55667788,
                          resref=b'AbCdEfGh'),
}
