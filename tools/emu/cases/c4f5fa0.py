"""0x4f5fa0 CMessageSetLastAttacker::CMessageSetLastAttacker(lAttacker, caller, target) -- ctor.

Evidence docs/evidence/4F5FA0.md + exe disasm: thiscall ret 0xc (SEH
frame); slot 1 = const CAIObjectType& (ref, passed on to Set), slot 2
= caller -> [this+8] (0x4f5fcc), slot 3 = target -> [this+4]
(0x4f5fcf); member m_lAttacker at +0xC (0x4f5fe6) constructed via the
11-arg ctor 0x40AE80 with the ANYONE constants (0,0,0,0,0,0,0,0,-1,0,0)
(0x4f5ff5), then Set 0x40B6E0 from the ref (0x4f600c); base vptr
0x847b40 then derived 0x84d280.  Ours (src/CMessage.cpp:17984, map
??0CMessageSetLastAttacker@@QAE@ABVCAIObjectType@@JJ@Z) default-args
the same 11-arg ctor (??0CAIObjectType@@QAE@EEEEEEEEHEH@Z, header
defaults 0*8/-1/0/0) then m_lAttacker.Set(lAttacker) -- same call
shape.  Both callee bodies end in CString op= (ctor: m_sName = "";
Set: m_sName = type.m_sName) -- allocator traffic out of scope, and
CAIObjectType is another lane's unit anyway -- so ctor (nargs=11,
pop=0x2C) and Set (nargs=1, pop=4) are stubbed under shared names on
both sides; the calls lane still proves arity, order, and that the
same 'arg:src' ref token reaches Set.  vptr_norm covers the vtable
stores.  Sets: plain, zero, extreme.
"""

CASE = {
    'name': 'CMessageSetLastAttacker::CMessageSetLastAttacker',
    'short': 'SetLastAttacker ctor: base + stubbed CAIObjectType ctor/Set',
    'exe': 0x4f5fa0,
    'ours': 'CMessageSetLastAttacker::CMessageSetLastAttacker',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastAttacker',
    'this_size': 0x48,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'aictor_orig': 0x40AE80,
        'aictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'aiset_orig': 0x40B6E0,
        'aiset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    # src: 0x3C-sized cell (sizeof(CAIObjectType)); only its address is
    # recorded ('arg:src' via the Set stub) -- content is unread while Set
    # is stubbed, so a zero fill is fine.
    src = blk_alloc(0x3C)
    args = [('src', src, 0x3C, 'ref')]
    for nm in ('caller', 'target'):
        b = blk_alloc(4)
        args.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm, b, sz, mode in args:
        if mode == 'val':
            m.uc.mem_write(b, struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    m.add_stub({'name': 'CAIObjectType::ctor',
                'addr': addrs['aictor_orig'] if side == 'orig' else addrs['aictor_ours'],
                'conv': 'thiscall', 'nargs': 11, 'pop': 0x2C,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set',
                'addr': addrs['aiset_orig'] if side == 'orig' else addrs['aiset_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-plain': dict(caller=0x13579BDF, target=0x2468ACE0),
    'set2-zero': dict(caller=0, target=0),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000),
}
