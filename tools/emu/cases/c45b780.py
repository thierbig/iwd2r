"""0x45B780 CMessageSetLastObject::CMessageSetLastObject (CMessage.cpp).

The derived ctor: inlined CMessage base (base vtable, m_targetId at +4
from the caller param, m_sourceId at +8 from the target param), a default
CAIObjectType sub-ctor at this+0xC, CAIObjectType::Set copying the
lAttacker argument, the derived vtable, and m_type (WORD) at +0x48 from
the type param.  Exe 0x45B780 rets 0x10 (att ref, WORD type, caller,
target); ours declares caller/target short, so the decorated name differs
(resolved from the build map) and only the low WORD of each param is
read -- the sets pick values that agree at WORD width on both sides.

Boundary: the exe's CAIObjectType default ctor assigns a CString member
whose assign path dereferences an uninitialized string-manager global
(emu fault: virtual call through [eax+4] into unmapped data), so BOTH
sides are stubbed at the CAIObjectType sub-ctor / Set boundary with the
same no-op action.  Symmetric stubbing hides nothing: every byte of the
compared final state outside this+0xC..0x47 comes from real code on both
sides (vptr_norm folds the differing vtable values).

m_sourceId / m_targetId / m_type come from ctx['off'] per side
(field_mapped False: raw offsets, base members included).
"""

CASE = {
    'name': 'CMessageSetLastObject::CMessageSetLastObject',
    'short': 'CMessageSetLastObject::ctor',
    'exe': 0x45B780,
    # ours declares caller/target as short (not the exe's long), so the
    # decorated name differs; resolved from the build map.
    'ours': ('map', '??0CMessageSetLastObject@@QAE@ABVCAIObjectType@@GHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x4C,
    'members': ('m_sourceId', 'm_targetId', 'm_type'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ctor_orig': 0x40AE80,   # exe CAIObjectType::CAIObjectType (11 dwords)
        'ctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set(const CAIObjectType&)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
    },
    'returns': 'ptr',
}

THIS_SIZE = 0x4C
ATT_SIZE = 0x3C


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    att = blk_alloc(ATT_SIZE)
    b_type = blk_alloc(4)
    b_caller = blk_alloc(4)
    b_target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('lAttacker', att, ATT_SIZE, 'ref'),
        ('type', b_type, 4, 'val'),
        ('caller', b_caller, 4, 'val'),
        ('target', b_target, 4, 'val'),
    ])
    # the source CAIObjectType: read only through the stubbed Set, so the
    # fill pattern is decorative but keeps the arg lane honest
    m.uc.mem_write(att, bytes([0x5A]) * ATT_SIZE)
    m.uc.mem_write(att + 0x06, struct.pack('<I', inp['att1']))
    m.uc.mem_write(att + 0x20, struct.pack('<I', inp['att2']))
    m.set_arg('type', 0, struct.pack('<I', inp['type']))
    m.set_arg('caller', 0, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.set_arg('target', 0, struct.pack('<I', inp['target'] & 0xFFFFFFFF))

    def stub(name, addr, nargs, pop, ret=0):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                    'default': {'ret': ret}})

    # COMPARED callees, paired by name across sides (addresses differ).
    # pops = each real callee's ret N: both ctors ret 0x2C (the exe's 11
    # pushed arg dwords match ours); Set is 1 dword on both sides.
    stub('CAIObjectType::ctor', addrs['ctor_' + side], 11, 0x2C, ret=0)
    stub('CAIObjectType::Set', addrs['set_' + side], 1, 4, ret=0)
    return m


import struct

SETS = {
    'set1-plain': dict(type=5, caller=0x11223344, target=-2,
                       att1=0x7F8A9B0C, att2=0x01020304),
    'set2-edge': dict(type=0xFFFF, caller=-1, target=0x30303030,
                      att1=0x80000000, att2=0x42424242),
}
