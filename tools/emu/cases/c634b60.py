"""0x634B60 CUIControlButtonInventoryHistoryImage::CUIControlButtonInventoryHistoryImage [thiscall ctor].

Vanilla (evidence docs/evidence/634B60.md + listing, ret 8 = 2 stack
args): SEH frame, then the base ctor 0x4d47d0 (call at 0x634b90) with
the pushed tuple (panel=[esp+0x28], controlInfo=[esp+0x20], 0, 1) --
here both button literals are immediate (0, 1), no .rdata mouse byte.
Back at 0x634b95 `lea edi,[esi+0x666]; mov ecx,edi; call 0x78a960'
constructs the MEMBER m_imageResRef in place -- Ghidra's render of a
stack temp for CResRef::CResRef() is wrong, ECX is this+0x666.  Then
the derived vtable 0x8558fc at +0 (0x634bb6) and CResRef::operator=
(0x78ad40, call at 0x634bbc) with ECX=this+0x666, arg1 the hidden
by-value sret stack temp, arg2 &DAT_008c5cf8 (the 8 zero bytes of the
empty resref in .rdata): an empty resref is copied over the member.
`ret 8'.

Ours (src/CScreenInventory.cpp 7609) is the same shape:
CUIControlButton(panel, controlInfo, 0, 1) { m_imageResRef = ""; } --
base ctor, member default ctor ??0CResRef@@QAE@XZ, derived vtable,
then the body's `m_imageResRef = ""' picks ??4CResRef@@QAE?AV0@PBD@Z
(exact-match const char* overload) and hands it the "" literal.  Our
operator= memsets the 8 bytes and breaks on the first NUL, so the
member ends 8 zero bytes -- identical to the exe's copy of the rdata
zeros.  The pack-2 relayout (2b47d98c3) makes the member offset +0x666
on both sides.

Stubbed on both sides: only the base ctor (identical no-op thiscall,
pop 16, ret ECX) so the CALL TUPLES pin the arg tuple (panel,
controlInfo, 0, 1).  The two CResRef primitives are deliberately left
native: each side executes its own ctor/operator= from its own image,
and the diff then checks the actual bytes both sides write into the
member at +0x666 (8 zero bytes).  Their per-side divergence (exe
copies arg2, ours memsets then scans) is representation only; the
by-value sret temp each operator= writes lands in the caller's stack
frame and is dropped from the diff with the other stack writes.
vptr_norm zeroes the vtable words (0x8558fc / ours at +0).

Returns 'ptr' (both sides hand `this' back in EAX).  this_size 0x66E:
the compared stores end at the member's last byte +0x66D.

Five sets: ordinary construction with distinct sentinels above both
image spans, NULL panel/controlInfo, dword extremes, alias (one object
for both args), and near-adjacent pointers -- none of the callees
dereference the pointers (base ctor stubbed, operator= touches only
the member and its arg), so the sets pin the call tuples alone.
"""

CASE = {
    'name': 'CUIControlButtonInventoryHistoryImage::CUIControlButtonInventoryHistoryImage',
    'short': 'InvHistoryImage::ctor',
    'exe': 0x634B60,
    'ours': ('map', '??0CUIControlButtonInventoryHistoryImage@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x66E,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'ccb_orig': 0x4D47D0,
              'ccb_ours': ('map', '??0CUIControlButton@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@EE@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x66E)
    # the two pointer args are never dereferenced (the base ctor is a
    # no-op stub and the CResRef primitives touch only the member) --
    # 4-byte blocks whose contents are the sentinels the recorded
    # base-ctor call must show, kept above both image spans so
    # vptr_norm never mistakes them for vtable words (ours ~0x142C000).
    panel = blk_alloc(4)
    if inp.get('alias'):
        control_info = panel                      # one object, both args
    else:
        control_info = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x66E,
                [('panel', panel, 4, 'val'),
                 ('controlInfo', control_info, 4, 'val')])
    m.set_arg('panel', 0, struct.pack('<I', inp.get('panel', 0) & 0xFFFFFFFF))
    if not inp.get('alias'):
        m.set_arg('controlInfo', 0,
                  struct.pack('<I', inp.get('controlInfo', 0) & 0xFFFFFFFF))
    # both sides: the identical base-ctor no-op, call tuple compared
    m.add_stub({'name': 'CUIControlButton::CUIControlButton', 'kind': 'code',
                'addr': addrs['ccb_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 'ecx'})
    # the member CResRef default ctor and operator= run NATIVE from each
    # image (no stub): their writes at this+0x666 are the comparison.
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
    # near-adjacent pointers (a controlInfo inside a panel-sized struct):
    # pins that the two args stay distinct words in the call tuple
    'set5-adjacent': dict(panel=0x21001000, controlInfo=0x21001004),
}
