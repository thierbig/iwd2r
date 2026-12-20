"""CASE 0x420D10 CAITrigger::CAITrigger(SHORT, const CAIObjectType&, LONG)
-> this (ours ??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z, src/CAITrigger.cpp;
thiscall ret 0xC; sizeof(CAITrigger) == 0x56 pinned by src/CAITrigger.h).

Both sides, same order (listing exe 0x420D10-0x420DB4, ours 0x488900-0x4889C5):
- 11-arg CAIObjectType ctor on the cause member at this+6 (exe 0x40AE80 with
  ebp=0 pushes 0,0,-1,0x8 @0x420D2C-0x420D3C; ours ILT 0x41C882 same
  constants @0x48892B-0x488944) -- stubbed 'CAIObjectType::ctor' both sides,
  call shape compares.
- empty-CString init of m_string1 (this+0x4E) and m_string2 (this+0x52): the
  exe stores [0x8C1758] inline @0x420D54/@0x420D5F; ours calls the real
  ??0CString (ILT 0x416176 -> 0x9009A0 -> Init 0x9014A0 -> EmptyData
  0x901150 = `mov eax,0xEA8CDC; ret`) -- let REAL; the pointer store lands on
  the same field and vptr_norm normalizes both own-image values to 0.
- zero m_flags/+0x46/+0x4A (exe `mov [esi+0x42],ebp` with ebp=0
  @0x420D6B-0x420D71; ours mov 0 @0x48897B-0x488982).
- CString::operator=(const char*) with an empty literal on both strings (exe
  0x7FCD57 push 0x8C5CF8 @0x420D74/@0x420D80; ours ILT 0x41FF3C ->
  ??4CString 0x900A30 push 0xC494EB) -- stubbed 'CString::op=char' both
  sides, action 'assign_ecx' deref=False arg_cstr=[None, True] (the literal
  address is normalized to its content token; the stored literal is an
  own-image pointer, zapped).
- the cause copy-in: exe 0x40B6E0 (field-by-field CAIObjectType copy) /
  ours ?Set@CAIObjectType@@QAEXABV1@@Z (ILT 0x414E0C -> 0x474960) -- stubbed
  'CAIObjectType::Set' both sides (its field-copy semantics are that
  function's own contract, not this ctor's shape).
- arg stores: m_triggerID word -> [this] (exe word ptr [esp+0x24] -> mov
  [esi],ax @0x420D91; ours [ebp+8] @0x4889A4) and m_specificID dword ->
  [this+2] (exe [esp+0x2C] @0x420DA2; ours [ebp+0x10] @0x4889AF), with the
  copy-in call BETWEEN them on both sides (exe @0x420D94, ours @0x4889A7).
- return this (`mov eax,esi` both).  No /GS cookie call in either epilogue;
  ours' cookie load pushes stack only.

Fixtures: 'id'/'spec' scalar cells pushed by value (declared 4 bytes to match
ret 0xC; exe reads arg1 as WORD, so only the low half lands), 'cause' is a
0x3C-byte cell pushed by reference (the stub never derefs it).

Expected verdict: EQUAL -- every store matches in address, value (after
vptr_norm) and order on both sides.
"""
import struct

CASE = {
    'name': 'CAITrigger::CAITrigger(SHORT, const CAIObjectType&, LONG)',
    'short': 'ctor: cause member init + empty strings, copy cause, store id/spec',
    'exe': 0x420D10,
    'ours': ('map', '??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,           # exe sizeof, pinned by src/CAITrigger.h static_asserts
    'members': (),               # never walked beyond the fixed offsets above
    'field_mapped': False,
    'vptr_norm': True,           # empty-CString pointers and op= literals are own-image
    'returns': 'ptr',
    'extra': {
        'objctor_orig': 0x40AE80,   # exe CAIObjectType big ctor (11 args)
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'copyin_orig': 0x40B6E0,    # exe CAIObjectType field-copy (Set shape)
        'copyin_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opchar_orig': 0x7FCD57,    # exe CString::operator=(const char*)
        'opchar_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cause = blk_alloc(0x3C)      # the const CAIObjectType& arg object
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('id', blk_alloc(4), 4, 'val'),
                 ('cause', cause, 0x3C, 'ref'),
                 ('spec', blk_alloc(4), 4, 'val')])
    m.set_arg('id', 0, struct.pack('<I', inp['id'] & 0xFFFF))
    m.set_arg('spec', 0, struct.pack('<i', inp['spec']))

    def stub(name, addr, nargs, pop, action=None, **kw):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        if action is not None:
            d['action'] = action
        d.update(kw)
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    stub('CAIObjectType::ctor', addrs['objctor_' + which], 11, 44)
    stub('CString::op=char', addrs['opchar_' + which], 1, 4,
         action='assign_ecx', deref=False, arg_cstr=[None, True])
    stub('CAIObjectType::Set', addrs['copyin_' + which], 1, 4)
    return m


SETS = {
    'plain': dict(id=21, spec=1),
    'zero': dict(id=0, spec=0),
    'neg': dict(id=0x7FFF, spec=-1),
}
