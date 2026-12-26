"""CASE 0x50A400 CGameAIBase::SetTrigger(const CAITrigger&) -> void
(ours ?SetTrigger@CGameAIBase@@QAEXABVCAITrigger@@@Z, src/CGameAIBase.cpp:5133
`m_pendingTriggers.AddTail(new CAITrigger(trigger))`; thiscall ret 4, one
'ref' arg = the CAITrigger to append; SEH-framed (c40f050 precedent):
push -1/push 0x818cd9/fs:[0] prologue.  Single-shot: `push 0x56;
call 0x7FC95B` operator new, NULL-guard `test esi,esi; je 0x50a49b`
(new-fail -> xor esi,esi still reaches AddTail -- not driven: ours' new
throws, message_fixture doctrine).  Copy INLINED: id word `mov ax,[edi];
mov [esi],ax`, specificID dword [esi+2]=[edi+2], empty-init
`mov edx,[0x8C1758]; mov [esi+6],edx` (inlined CAIObjectType ctor store),
`call 0x40B6E0` CAIObjectType::Set recv esi+6 arg edi+6, flag dwords
[esi+0x42]/[esi+0x46]/[esi+0x4A], two `call 0x7FC98F` CString copies recv
esi+0x4E/esi+0x52 (source 0x56 => +0x52 is the last CString), then
`push esi; lea ecx,[ebx+0x42e]; call 0x7FBE4E` CPtrList::AddTail(void*),
SEH teardown, `ret 4`.)

Ours (same 4-line body shape as CAICondition::Add 0x404090, whose exe body
is this function's per-node body without the SEH frame): `push 0x56;
call ??2@YAPAXI@Z` (cdecl caller-cleans), NULL guard, `push [ebp+8];
mov ecx,eax; call ??0CAITrigger@@QAE@ABV0@@Z` -- the REAL copy ctor
(src/CAITrigger.cpp:36, whose internals stub per c404090/c4816b0: ours-only
big CAIObjectType ctor + CString default ctor, CAIObjectType::Set +
CString op= paired), then `push eax; mov ecx,esi; call
?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z`.  m_pendingTriggers verified
at ours 0x42E size 0x1C == exe (layout.our_offsets; m_curAction 0x476
static_assert pins the 0x412/0x42E/0x44E trio), so the recorded AddTail
receiver is this+0x42E on BOTH sides.

Fixture doctrine (c404090 clone): the copy's callees (CAIObjectType::Set,
CString op=CString) and the list/new contracts (operator new,
CPtrList::AddTail) are out-of-scope contracts stubbed under shared names
on BOTH sides; the list object itself stays untouched (AddTail stubbed,
no node/plex planting).  operator new is cdecl pop=0 (the CALLER cleans;
a pop=4 stub desyncs ESP past the ret-4 epilogue) and hands back ONE
scripted block rets=[nb1] -- the unmasked 0x56 size arg pins
sizeof(CAITrigger)==0x56 on both sides.  Ours' copy ctor runs REAL so its
construction calls record one-sided, stubbed inline_ok.  Residual
asymmetry = c404090: the exe's ONE inline store of [0x8C1758] at n+6 has
no ours-side twin (big ctor silenced vs Set / op= calls); vptr_norm zaps
the exe's own-image pointer to 0, so write-seqs differ by that event
while final states match.

Expected verdict: EQUAL(state) on all sets (identical final states; the
single construction-store event documented as compiler traffic), same
shape as c404090's plain/zero/extreme plus a SHORT-min edge.

Expected final state: nb1 holds the source trigger's word id, dword
specificID and the three flag dwords +0x42/+0x46/+0x4A, everything else 0
on both sides; `this` untouched (AddTail stubbed), source untouched.
"""
import struct

CASE = {
    'name': 'CGameAIBase::SetTrigger(const CAITrigger&)',
    'short': 'SetTrigger: single-shot new+CAITrigger copy + AddTail(this+0x42E)',
    'exe': 0x50A400,
    'ours': ('map', '?SetTrigger@CGameAIBase@@QAEXABVCAITrigger@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,          # CGameAIBase (sizeof 0x598, blob padded)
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
        'opcs_orig': 0x7FC98F,   # exe MFC CString copy (recv n+0x4E / n+0x52)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x5A0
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
    # __cdecl -- the CALLER cleans (exe `add esp,4`, ours same), so the
    # stub pops 0; a pop=4 here desyncs ESP by 4 and the ret-4 epilogue
    # returns into the 0x12000000 block pool.
    stub('operator::new', addrs['new_' + which], 1, 0, conv='cdecl',
         rets=[nb1])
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
    'short-min': dict(id=0x8000, spec=-2147483648,
                      f1=0x55AA55AA, f2=0xAA55AA55, f3=1),
}
