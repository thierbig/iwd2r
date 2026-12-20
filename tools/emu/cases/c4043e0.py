"""CASE 0x4043E0 CAITrigger::~CAITrigger() -> void
(ours ??1CAITrigger@@QAE@XZ 0x488AF0; thiscall ret 0, no args; the whole
teardown is compiler-generated member destruction).

Shape: exe = SEH-scoped body with THREE direct ~CString 0x7FCC1A calls --
receivers this+0x52 @0x404400-0x404408, this+0x4E @0x40440D-0x404415,
this+6 @0x40441A-0x404425 (CAIObjectType's only nontrivial member is its
CString at CAIObjectType+0 = CAITrigger+6) -- then SEH restore
@0x40442A-0x40442F, `add esp,0x10`, `ret` @0x404439.  No /GS cookie check.

Ours 0x488AF0 keeps the ~CAIObjectType teardown as a tail-jmp: two direct
~CString calls via ILT 0x420266 -> ??1CString@@QAE@XZ 0x9009D0 on +0x52 and
+0x4E, then `pop esi; jmp 0x40FA29` (ILT -> ??1CAIObjectType 0x4727C0,
itself just `jmp 0x420266` -- the ~CString tail) for +6.  Per the
inline-vs-call doctrine (c403b40) that callee's only job is to record the
inner call, so it runs REAL: the emu follows the tail-jmp and the internal
~CString records with receiver +6, giving a three-vs-three call stream with
identical receivers (+0x52, +0x4E, +6).

~CString is stubbed on both sides under the SAME name ('CString::dtor',
plain ret -- the pool/refcount machinery never runs on either side).
Neither side writes anything observable: exe SEH/stack writes drop
(tib/stack regions), ours writes nothing; final state stays the zeroed
this block on both sides.

Expected verdict: EQUAL -- empty write-seq both sides after region drops,
matching three-call stream, void return.
"""
CASE = {
    'name': 'CAITrigger::~CAITrigger',
    'short': 'dtor: three member ~CString teardowns (exe) vs 2 direct + real CAIObjectType dtor tail (ours)',
    'exe': 0x4043E0,
    'ours': ('map', '??1CAITrigger@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,           # exe sizeof, pinned by src/CAITrigger.h static_asserts
    'members': (),               # the dtor never reads the members (stubbed ~CString)
    'field_mapped': False,
    'vptr_norm': False,          # no own-image pointer stores on either side
    'returns': 'void',
    'extra': {
        'dtor_orig': 0x7FCC1A,     # exe ~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    def stub(name, addr, nargs, pop, action=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if action is not None:
            d['action'] = action
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CString::dtor', addrs['dtor_' + which], 0, 0)
    return m


SETS = {
    'plain': dict(),
}
