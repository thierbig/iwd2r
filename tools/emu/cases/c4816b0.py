"""CASE 0x4816B0 CAITrigger::CAITrigger(const CAITrigger&) -> this
(ours ??0CAITrigger@@QAE@ABV0@@Z, src/CAITrigger.cpp:36; thiscall ret 4,
one 'ref' arg = the 0x56-byte source trigger).

Shape: exe copies word [src]->[this] @0x4816CE-0x4816D1 and dword
[src+2]->[this+2] @0x4816D4-0x4816D7, then expresses the CAIObjectType
member construction INLINE: the only store the compiler keeps is the
CString member init `mov edx,[0x8C1758]; mov [ecx],edx` with
ecx=this+6 @0x4816DA-0x4816EB -- the eleven field stores of the default
ctor are dead vs the immediately following Set 0x40B6E0 (which overwrites
+4..+0x15) and are elided.  Then `lea eax,[esi+6]; push; call 0x40B6E0`
(Set field-copy) @0x4816F9, the three flag dwords +0x42/+0x46/+0x4A
@0x4816FE-0x48171C, and two CString copy-assigns `call 0x7FC98F` with
receivers this+0x4E @0x48171F and this+0x52 @0x481730 (0x7FC98F is the
MFC share-or-deep-copy operator=(const CString&): it writes [esi] on
every path @0x7FC99E/0x7FC9B1, so the two ??0CString constructions that
ours performs are dead on the exe side and elided too).  `mov eax,esi`;
`ret 4` @0x481747; no /GS cookie check.

Ours constructs FIRST: eleven arg pushes then `lea ecx,[esi+6];
call 0x41c882` (ILT -> ??0CAIObjectType big ctor) @0x4882B-0x48844, two
real ??0CString calls on this+0x4E/this+0x52 @0x48853/0x48863, then the
same body order -- scalars @0x48872-0x4887E, Set via ILT 0x414e0c
@0x48885, flags @0x4888D-0x4889C, op=CString via ILT 0x40ac63 ->
??4CString@@QAEAAV0@ABV0@@Z 0x9009e0 @0x488A5/0x488B0, `mov eax,[ebp-0x10]`
@0x488B5, `ret 4` @0x488C9 (SEH frame, cookie read [0xeb3640], no check).

Fixture doctrine (c420d10): Set and op=CString are out-of-scope contracts
stubbed under shared names on BOTH sides (plain ret; the field-copy and
share/refcount machinery belong to CAIObjectType/MFC, only the call shape
belongs to this row).  Ours' construction calls (big ctor, two ??0CString)
have no exe-side twin -- the exe expresses construction inline -- so they
are stubbed inline_ok on ours alone, mirroring exactly the stores the exe
compiler elided as dead.  Residual asymmetry: the exe's ONE surviving
inline store at this+6 (value [0x8C1758]) has no ours-side twin, so the
write-seqs differ by that one event while the final states match: vptr_norm
zaps the exe's own-image pointer to 0 and ours never writes this+6 (the
zeroed this block already reads 0).  Expected verdict: EQUAL(state) --
identical final states, the single construction-store event documented as
compiler traffic (inline-vs-call + dead-store elision).

Expected final state: this+0 = src word, this+2 = src dword,
+0x42/+0x46/+0x4A = src flag dwords, everything else 0 on both sides
(Set/op=CString stubbed, construction silenced); return value = this.
"""
import struct

CASE = {
    'name': 'CAITrigger::CAITrigger(const CAITrigger&)',
    'short': 'copy ctor: scalar+flag copies, inline member-cause init (exe) vs big-ctor call (ours), op=CString pairs',
    'exe': 0x4816B0,
    'ours': ('map', '??0CAITrigger@@QAE@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,           # exe sizeof, pinned by src/CAITrigger.h static_asserts
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # exe's [0x8C1758] store at this+6 vs ours' never-written slot
    'returns': 'ptr',
    'extra': {
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set (field-copy)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcs_orig': 0x7FC98F,   # exe MFC operator=(const CString&)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    src = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('src', src, CASE['this_size'], 'ref')])
    # Pre-fill the source trigger: id word, specificID dword, filler in the
    # cause span, three flag dwords, sentinel slots for the two string
    # data pointers (never dereferenced: op=CString is stubbed).
    src_bytes = (struct.pack('<H', inp['id'])
                 + struct.pack('<i', inp['spec'])
                 + bytes([0xAA]) * 0x3C
                 + struct.pack('<III', inp['f1'], inp['f2'], inp['f3'])
                 + struct.pack('<II', 0x11111111, 0x22222222))
    assert len(src_bytes) == CASE['this_size']
    m.set_arg('src', 0, src_bytes)

    def stub(name, addr, nargs, pop, action=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if action is not None:
            d['action'] = action
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    stub('CString::op=CString', addrs['opcs_' + which], 1, 4)
    if side != 'orig':
        # ours-only construction calls; the exe inlines them (0x4816EB)
        # and elides the rest as dead stores vs Set / op=(const CString&).
        stub('CAIObjectType::ctor', addrs['objctor_ours'], 11, 44, inline=True)
        stub('CString::ctor', addrs['cstrctor_ours'], 0, 0, inline=True)
    return m


SETS = {
    'plain': dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
    'zero': dict(id=0, spec=0, f1=0, f2=0, f3=0),
    'max': dict(id=0x7FFF, spec=0x7FFFFFFF, f1=0x7FFFFFFF, f2=0x80000001, f3=0xFFFF),
}
