"""CASE 0x404090 CAICondition::Add(const CAITrigger&) -> void
(ours ?Add@CAICondition@@QAEXABVCAITrigger@@@Z, src/CAICondition.cpp:37;
thiscall ret 4, one 'ref' arg = the CAITrigger to append; single-shot --
exe is Set's per-node body without the list walk: `push 0x56; mov ebx,ecx;
call 0x7FC95B` operator new @0x4040A8-0x4040AC, cdecl caller-cleans
`add esp,4` @0x4040B3, NULL-guard `test esi,esi; je 0x40412b`
@0x4040BA-0x4040C4, copy INLINED: id word `mov ax,[edi]; mov [esi],ax`
@0x4040CB-0x4040CE, specificID @0x4040D1-0x4040D4, empty-CString init
`mov edx,[0x8C1758]; mov [esi+6],edx` @0x4040D7-0x4040E4, `call 0x40B6E0`
CAIObjectType::Set recv esi+6 arg edi+6 @0x4040EF, flags +0x42/+0x46/+0x4A
@0x4040F4-0x404110, two `call 0x7FC98F` op=CString recv esi+0x4E/esi+0x52
@0x404112/0x404123, then AddTail: `push esi; mov ecx,ebx; call 0x7FBE4E`
@0x40412D-0x404138 (this = ebx, m_triggerList at +0, no vptr), `ret 4`
@0x40414D).

Ours ?Add@CAICondition@@QAEXABVCAITrigger@@@Z @0x4A24F0 (map, verified in
the current build bytes; same 4-line body shape as Set, no loop):
`push 0x56; call 0x409a2a` (ILT -> ??2@YAPAXI@Z, cdecl caller-cleans
`add esp,4` @0x4A251D), NULL guard `test eax,eax; je 0x4a253a`
@0x4A252A-0x4A252C, `xor eax,eax` @0x4A253A, `push [ebp+8]; mov ecx,eax;
call 0x415cda` (ILT -> ??0CAITrigger@@QAE@ABV0@@Z 0x488800) -- the REAL
copy ctor, whose internals stub per c4816b0 (ours-only big ctor + two
??0CString inline_ok) -- then `push eax; mov ecx,esi; call 0x422e8a`
(ILT -> ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z, recv = esi = this)
@0x4A253C-0x4A2546.  Same `ret 4` @0x4A255A.

Fixture doctrine (c403fb0 clone, single-shot): the copy's callees
(CAIObjectType::Set, CString op=CString) and the list/new contracts
(operator new, CPtrList::AddTail) are out-of-scope contracts stubbed under
shared names on BOTH sides.  operator::new is `conv='cdecl', pop=0`
(callee-cleanup counting: the CALLER cleans; a pop=4 stub desyncs ESP and
the ret-4 epilogue returns into the block pool) and hands back ONE
scripted block (rets [nb1]).  Ours' copy ctor runs REAL so its
construction calls record one-sided, stubbed inline_ok.  Residual
asymmetry = c403fb0/c4816b0: the exe's ONE inline store of [0x8C1758] at
n+6 @0x4040D7-0x4040E4 has no ours-side twin (big ctor silenced vs Set /
op= calls); vptr_norm zaps the exe's own-image pointer to 0, so the
write-seqs differ by that event while final states match.

Expected verdict: EQUAL(state) on all sets (identical final states, the
single construction-store event documented as compiler traffic; unlike
c403fb0's empty set there is always one construction here -- the arg is a
single trigger), same shape as c403fb0's plain/extreme.

Expected final state: nb1 holds the source trigger's word id, dword
specificID and the three flag dwords +0x42/+0x46/+0x4A, everything else 0
on both sides; `this` untouched (AddTail stubbed), source untouched.
"""
import struct

CASE = {
    'name': 'CAICondition::Add(const CAITrigger&)',
    'short': 'Add: single-shot new+CAITrigger copy (exe inline ctor vs ours real ctor) + AddTail(this)',
    'exe': 0x404090,
    'ours': ('map', '?Add@CAICondition@@QAEXABVCAITrigger@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAICondition',
    'this_size': 0x10,           # vptr + m_pHead + m_pTail + m_nCount (CPtrList base)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # exe's [0x8C1758] store at n+6 vs ours' never-written slot
    'returns': 'void',
    'extra': {
        'new_orig': 0x7FC95B,    # exe operator new import thunk
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set (field-copy)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcs_orig': 0x7FC98F,   # exe MFC operator=(const CString&)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x10
TRIG_SIZE = 0x56

def _trig(t):
    """0x56-byte CAITrigger image: id word, specificID dword, filler in the
    cause span, three flag dwords, sentinel slots for the two string data
    pointers (never dereferenced: op=CString is stubbed)."""
    return (struct.pack('<H', t['id'])
            + struct.pack('<i', t['spec'])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', t['f1'], t['f2'], t['f3'])
            + struct.pack('<II', 0x11111111, 0x22222222))

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nb1 = blk_alloc(TRIG_SIZE)                 # operator::new rets[0]
    srcc = blk_alloc(TRIG_SIZE)                # source trigger (arg)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('src', srcc, TRIG_SIZE, 'ref')])
    m.uc.mem_write(srcc, _trig(inp))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False,
             rets=None, ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': ret},
             'inline_ok': inline}
        if rets is not None:
            d['rets'] = rets
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    # out-of-scope contracts, paired on both sides.  operator new is
    # __cdecl -- the CALLER cleans (exe `add esp,4` @0x4040B3, ours same),
    # so the stub pops 0; a pop=4 here desyncs ESP by 4 and the ret-4
    # epilogue returns into the 0x12000000 block pool.
    new_rets = [nb1]
    if inp.get('newfail'):
        # operator new returns NULL: both sides must take the new-NULL arm
        # (exe 0x4040BA test esi,esi / je 0x40412b -> 0x40412b xor esi,esi
        # -> AddTail(NULL); ours 0x4A252A test eax,eax / je 0x4A253A ->
        # 0x4A253A xor eax,eax -> push eax -> AddTail) and skip the copy
        # entirely -- Add appends exactly one trigger, so there is no
        # second node to still copy (contrast Set's newfail).
        new_rets = [0]
    stub('operator::new', addrs['new_' + which], 1, 0, conv='cdecl',
         rets=new_rets)
    stub('CPtrList::AddTail', addrs['addtail_' + which], 1, 4)
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    stub('CString::op=CString', addrs['opcs_' + which], 1, 4)
    if side != 'orig':
        # ours-only construction calls inside the real copy ctor; the exe
        # inlines them and elides the rest as dead stores vs Set / op=.
        stub('CAIObjectType::ctor', addrs['objctor_ours'], 11, 44, inline=True)
        stub('CString::ctor', addrs['cstrctor_ours'], 0, 0, inline=True)
    return m

def _zero():
    return dict(id=0, spec=0, f1=0, f2=0, f3=0)

SETS = {
    'plain': dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
    'zero': _zero(),
    'extreme': dict(id=0x7FFF, spec=0x7FFFFFFF,
                    f1=0x7FFFFFFF, f2=0x80000001, f3=0xFFFF),
    'newfail': dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC, newfail=True),
}
