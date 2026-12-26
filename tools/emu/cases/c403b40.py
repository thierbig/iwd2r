"""CASE 0x403B40 CAIAction::~CAIAction() -> void
(ours ??1CAIAction@@QAE@XZ, src/CAIAction.cpp:269 empty body -- the whole
teardown is compiler-generated member destruction; thiscall ret 0, no args).

Shape: the exe inlines all three ~CAIObjectType member dtors into ~CAIAction,
so its body is five direct ~CString 0x7FCC1A calls -- receivers this+0xC6
@0x403B5D, +0xC2 @0x403B70, +0x7A @0x403B80, +0x3E @0x403B8D, +2 @0x403B9A
(CAIObjectType's only nontrivial member is its CString at CAIObjectType+0;
exe CAIObjectType ctor 0x40AE80 stores the empty-CString [0x8C1758] into
[esi]) -- then restores the SEH frame and `ret` @0x403BB9.

Ours keeps the real CAIObjectType dtor COMDAT: two direct ~CString calls
(ILT 0x420266 -> ??1CString 0x9009D0) at +0xC6/+0xC2, then ??1CAIObjectType
(ILT 0x40FA29 -> 0x4727C0) at +0x7A/+0x3E and a tail `jmp` for +0x2
(listing 0x46AAF0-0x46AB21; no /GS cookie, no SEH in the leaf).  0x4727C0 is
itself just `jmp 0x420266` -- the ~CString tail -- so letting it run REAL
makes its internal ~CString record with receivers +0x7A/+0x3E/+0x2 (the
inline-vs-call doctrine: never stub a callee whose only job is to record the
inner call; the emu follows the tail-jmp into it).

~CString is stubbed on both sides under the SAME name ('CString::dtor',
plain ret -- the pool/refcount machinery never runs on either side), so the
call stream compares five-vs-five with identical receivers.  Neither side
writes anything observable: exe SEH/stack writes drop (tib/stack regions),
ours writes nothing; final state stays the zeroed this block on both sides.

Expected verdict: EQUAL -- empty write-seq both sides after region drops,
matching five-call stream, void return.
"""
CASE = {
    'name': 'CAIAction::~CAIAction',
    'short': 'dtor: five member ~CString teardowns (exe) vs 2 direct + real CAIObjectType dtors (ours)',
    'exe': 0x403B40,
    'ours': ('map', '??1CAIAction@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,           # exe sizeof, pinned by src/CAIAction.h static_asserts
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
