"""0x5EBC60 CUIControlButtonCharacter5EBC60::CUIControlButtonCharacter5EBC60 [thiscall ctor].

Vanilla (evidence docs/evidence/5EBC60.md + listing, ret 8 = 2 stack
args): SEH frame, then the base ctor CUIControlButton3State::
CUIControlButton3State 0x4d59d0 (call at 0x5ebc97) with the pushed
tuple (panel=[esp+0x1c], controlInfo=[esp+0x30], LBUTTON, 0) -- LBUTTON
is `mov al, byte ptr [0x84c920]' (= 1 in the mapped image), 0 is the
immediate push.  Back at 0x5ebc9c the two member CResRef default ctors
0x78a960 construct m_iconResRef (ECX=esi+0x66e, 0x5ebcac) and then
m_spellResRef (ECX=esi+0x676, 0x5ebcb9) in declaration order; the
derived vtable 0x852288 lands at +0 (0x5ebcca); `mov word ptr
[esi+0x666], 0' (0x5ebcd0) zeroes the base class' m_nSelectedFrame;
then two CResRef::operator= 0x78ad40 calls (0x5ebcd9 / 0x5ebcea) with
ECX=esi+0x676 and esi+0x66e, each arg1 the hidden by-value sret stack
temp, arg2 &DAT_008c5cf8 (the 8 zero bytes of the empty resref in
.rdata): m_spellResRef first, m_iconResRef second.  `ret 8'.

Ours (src/CScreenCharacter.cpp 9806) is the same shape:
CUIControlButton3State(panel, controlInfo, LBUTTON, 0), body
`m_nSelectedFrame = 0; m_spellResRef = ""; m_iconResRef = "";' --
compiler-made member ctors ??0CResRef@@QAE@XZ at +0x66e (m_iconResRef
declared first) and +0x676, word 0 at +0x666, then the body's two
`... = ""' pick ??4CResRef@@QAE?AV0@PBD@Z: spell then icon, exactly
the exe's write order.  Our operator= memsets the 8 bytes and breaks
on the first NUL, so both members end 8 zero bytes -- identical to the
exe's copies of the rdata zeros.  The pack-2 relayout (2b47d98c3) puts
the members at +0x666/+0x66e/+0x676 on both sides.

Stubbed on both sides: only the 3-state base ctor (identical no-op
thiscall, pop 16, ret ECX) so the CALL TUPLES pin (panel,
controlInfo, LBUTTON=1, 0).  The CResRef primitives run NATIVE from
each image and the diff checks the actual bytes both sides write into
the two members; the by-value sret temp each operator= writes lands in
the caller's stack frame and is dropped with the other stack writes.
vptr_norm zeroes the vtable words (0x852288 / ours at +0).

Returns 'ptr' (both sides hand `this' back in EAX).  this_size 0x67E:
the compared stores end at the spell member's last byte +0x67D (the
word at +0x666 stays compared; bytes between it and +0x66e are zero on
both sides whatever write width each compiler picks).

Five sets, all never dereferencing the pointers (base ctor stubbed,
operator= touches only the members): distinct sentinels above both
image spans, NULLs, dword extremes, alias, near-adjacent pointers.
"""

CASE = {
    'name': 'CUIControlButtonCharacter5EBC60::CUIControlButtonCharacter5EBC60',
    'short': 'ButtonCharacter5EBC60::ctor',
    'exe': 0x5EBC60,
    'ours': ('map', '??0CUIControlButtonCharacter5EBC60@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x67E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'ccb3_orig': 0x4D59D0,
              'ccb3_ours': ('map', '??0CUIControlButton3State@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@EE@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x67E)
    # the two pointer args are never dereferenced -- 4-byte blocks whose
    # contents are the sentinels the recorded base-ctor call must show,
    # kept above both image spans so vptr_norm never mistakes them for
    # vtable words (ours ~0x142C000).
    panel = blk_alloc(4)
    if inp.get('alias'):
        control_info = panel                      # one object, both args
    else:
        control_info = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x67E,
                [('panel', panel, 4, 'val'),
                 ('controlInfo', control_info, 4, 'val')])
    m.set_arg('panel', 0, struct.pack('<I', inp.get('panel', 0) & 0xFFFFFFFF))
    if not inp.get('alias'):
        m.set_arg('controlInfo', 0,
                  struct.pack('<I', inp.get('controlInfo', 0) & 0xFFFFFFFF))
    # both sides: the identical base-ctor no-op, call tuple compared
    m.add_stub({'name': 'CUIControlButton3State::CUIControlButton3State',
                'kind': 'code', 'addr': addrs['ccb3_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'action': 'plain', 'ret': 'ecx'})
    # the member CResRef default ctors and operator= run NATIVE from each
    # image (no stub): their writes at +0x66e / +0x676 are the comparison.
    return m


SETS = {
    # ordinary construction: distinct panel/controlInfo sentinels above
    # both image spans
    'set1-basic': dict(panel=0x20FF8040, controlInfo=0x20FF8060),
    # NULL panel and controlInfo: the stub never dereferences, the call
    # tuple must still carry the zeros
    'set2-nulls': dict(panel=0, controlInfo=0),
    # dword extremes on both pointers
    'set3-extremes': dict(panel=0xFFFFFFFF, controlInfo=0x80000000),
    # panel and controlInfo are the SAME object: the stub call must
    # record that one pointer in both slots
    'set4-alias': dict(panel=0x20FF8080, alias=True),
    # near-adjacent pointers: pins that the two args stay distinct words
    # in the call tuple
    'set5-adjacent': dict(panel=0x21001000, controlInfo=0x21001004),
}
