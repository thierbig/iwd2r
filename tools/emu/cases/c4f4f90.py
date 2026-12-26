"""CASE 0x4F4F90 CMessageAddAction::CMessageAddAction(const CAIAction&,
LONG caller, LONG target) -> void
(ours CMessageAddAction::CMessageAddAction, src/CMessage.cpp;
thiscall ret 0xC, stack [action ptr][caller][target]; single-shot --
exe: vptr 0x847b40 then derived 0x847b24, +4=target +8=caller, then the
CAIAction default ctor INLINED at m_action (this+0xC): three
`call 0x40AE80` CAIObjectType::CAIObjectType(0,...,0xffffffff,0,0) recv
this+0xE/this+0x4A/this+0x86, zero stores (word this+0xC, dwords
this+0xC2/this+0xC6/this+0xCA), empty-CString traffic (own-image pointer
stores at this+0xCE/this+0xD2, vptr_norm fodder), then the memberwise
copy also inlined: `call 0x40B6E0` CAIObjectType::Set x3, dword copies
this+0xC2<-[a+0xB6] this+0xC6<-[a+0xBA] this+0xCA<-[a+0xBE]
this+0xD6<-[a+0xCA] this+0xDA<-[a+0xCE] this+0xDE<-[a+0xD2], two
`call 0x7FCD07/0x7FCD57` CString op= recv this+0xCE/this+0xD2, word
this+0xC<-[a], SEH prologue/epilogue).

Ours: mem-init calls the REAL ??0CAIAction@@QAE@XZ default ctor (sets
m_actionID/specificID2/3, internalFlags, op=("") strings, implicit
CAIObjectType ctors) then `m_action = action` -- the REAL
??4CAIAction@@QAEAAV0@ABV0@@Z (NOTE: Uninline.) whose body is
Set x3 + scalar dwords + CString op= x2.

Fixture doctrine (c404090 clone): out-of-scope callees stubbed under
shared names on BOTH sides -- CAIObjectType::Set, CString op=CString
(exe import thunks 0x7FCD07/0x7FCD57), CAIObjectType::ctor (exe real
0x40AE80, ours map).  Ours-only construction calls inside the real
CAIAction default ctor stubbed inline_ok (??0CAIObjectType@@,
??0CString@@, and ??4CString@@ op=(const char*) for the "" inits) -- the
exe inlines all of that; vptr_norm zaps the exe's own-image empty-CString
pointer stores to 0 so the dest strings end 0 on both sides (op= stubbed
never dereferences the source sentinels).  Ours' CAIAction default ctor
and operator= run REAL -- they are the reconstruction under test.

Expected verdict: EQUAL(state) x3 (vptr + construction-store asymmetry
documented as compiler traffic; final states identical).

Expected final state: this+4=target this+8=caller, m_action: word
this+0xC = source id, dwords this+0xC2/+0xC6/+0xCA = source
specificID/2/3, this+0xCE/this+0xD2 = 0 (stubbed strings), this+0xD6/
this+0xDA = source dest.cx/cy, this+0xDE = source internalFlags; the
three CAIObjectType spans and padding stay 0 (Set/ctor stubbed on both
sides); source untouched.
"""
import struct

CASE = {
    'name': 'CMessageAddAction::CMessageAddAction(const CAIAction&, LONG, LONG)',
    'short': 'AddAction ctor: vptr + base + in-place CAIAction copy (exe inline vs ours real op=)',
    'exe': 0x4F4F90,
    'ours': 'CMessageAddAction::CMessageAddAction',
    'convention': 'thiscall',
    'this_class': 'CMessageAddAction',
    'this_size': 0xE4,           # CMessage 0xC + CAIAction 0xD6, padded
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # exe's own-image empty-CString ptr stores vs ours' stubbed silence
    'returns': 'void',
    'extra': {
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set (field-copy)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcs_orig': 0x7FCD07,   # exe MFC operator=(const CString&) thunks
        'opcs2_orig': 0x7FCD57,
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'objctor_orig': 0x40AE80,  # exe CAIObjectType::CAIObjectType(0,...,0xffffffff,0,0)
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
        'opcsz_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),  # m_string1 = ""
    },
}

THIS_SIZE = 0xE4
ACT_SIZE = 0xD6

def _act(t):
    """0xD6-byte CAIAction image: id word, filler across the three
    CAIObjectType spans (Set/ctor stubbed: never dereferenced), five
    scalar dwords, sentinel slots for the two string data pointers
    (op= stubbed: never dereferenced), dest point, flags dword."""
    return (struct.pack('<H', t['id'])
            + bytes([0xAA]) * 0xB4
            + struct.pack('<IIII', t['spec'] & 0xFFFFFFFF,
                          t['spec2'] & 0xFFFFFFFF,
                          t['spec3'] & 0xFFFFFFFF, 0)
            + struct.pack('<II', 0x11111111, 0x22222222)
            + struct.pack('<II', t['destx'] & 0xFFFFFFFF,
                          t['desty'] & 0xFFFFFFFF)
            + struct.pack('<I', t['flags']))

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    act = blk_alloc(ACT_SIZE)                  # source action (arg)
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('action', act, ACT_SIZE, 'ref'),
                 ('caller', cb, 4, 'val'), ('target', tb, 4, 'val')])
    m.uc.mem_write(act, _act(inp))
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False,
             rets=None, ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': ret},
             'inline_ok': inline}
        if rets is not None:
            d['rets'] = rets
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    # out-of-scope contracts, paired on both sides.
    stub('CAIObjectType::ctor', addrs['objctor_' + which], 11, 44)
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    stub('CString::op=CString', addrs['opcs_orig'] if side == 'orig'
         else addrs['opcs_ours'], 1, 4)
    if side == 'orig':
        # exe's CAIAction default-ctor shape clears the two CString members
        # with operator=(const CString&) against a static empty CString
        # (0x8c5cf8); ours uses operator=(LPCTSTR) instead (one-sided, above).
        # Same no-op result, different call -> one-sided, not compared.
        stub('CString::initOp', addrs['opcs2_orig'], 1, 4, inline=True)
    else:
        # ours-only construction calls inside the real CAIAction default
        # ctor; the exe inlines all of them.
        stub('CString::ctor', addrs['cstrctor_ours'], 0, 0, inline=True)
        stub('CString::op=LPCTSTR', addrs['opcsz_ours'], 1, 4, inline=True)
    return m

def _zero():
    return dict(id=0, spec=0, spec2=0, spec3=0, destx=0, desty=0, flags=0,
                caller=0, target=0)

SETS = {
    'plain': dict(id=21, spec=-1, spec2=0xA, spec3=0xB,
                  destx=100, desty=200, flags=0xC,
                  caller=0x11, target=0x22),
    'zero': _zero(),
    'extreme': dict(id=0x7FFF, spec=0x7FFFFFFF, spec2=0x80000001,
                    spec3=-2, destx=0x7FFFFFFE, desty=0x80000002,
                    flags=0xFFFF00FF, caller=0x89ABCDEF, target=0x2345678A),
}
