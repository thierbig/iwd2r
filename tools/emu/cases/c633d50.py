"""0x633D50 CUIControlButtonInventoryHistoryIcon::CUIControlButtonInventoryHistoryIcon [thiscall ctor].

Vanilla (evidence docs/evidence/633D50.md, ret 0x8 = 2 stack args): the
ctor loads the mouse-button byte from .rdata 0x84c920 (LBUTTON = 1) and
zero-extends it, pushes the literal 1, the controlInfo pointer and the
panel pointer, and calls the base ctor 0x4D47D0 (ends 'ret $0x10' at
0x4d4b53).  Back at 0x633d3x it stores the derived vtable 0x85571C at
+0, zeroes +0x662 and +0x666 (the button's field_662 the base set to 1,
then m_pItem = NULL), constructs the embedded CItem with
'lea 0x66a(%esi),%ecx' -> 0x4E7840 (plain 'ret' at 0x4e78da), and
returns this in EAX.  Ours (src/CScreenInventory.cpp) is the same shape
at its own addresses: movzbl of our LBUTTON global 0xc754c8, base ctor
via thunk 0x420171 -> 0x7ede40 (same 'ret $0x10' tail), derived vtable
0xc6d508, CItem via thunk 0x406825 -> 0x6659a0 at this+0x66A, 'ret
$0x8'.  The 14-byte layout divergence this row first showed (ours
+0x670/+0x674/+0x678) was fixed in 2b47d98c3 by packing
CUIControlBase/CUIControlButton/CVidFont/the derived icon class to the
exe's pack-2 layout and narrowing m_nTextLines to WORD -- the compiled
offsets now agree exactly.

The two member-ctor calls are stubbed as identical no-op thiscalls
returning ECX on both sides ('CUIControlButton::CUIControlButton' pop
16 -- the exe base ctor's 'ret $0x10'; 'CItem::CItem' pop 0 -- plain
'ret').  CItem is Bart's lane and stays stubbed, never edited; the stub
CALLS themselves remain in the comparison, pinning the base ctor's full
arg tuple (panel, controlInfo, flags=byte[0x84c920]=1, 1) and WHERE the
embedded CItem lives (ECX = this+0x66A both sides).  vptr_norm zeroes
the vtable words (0x85571C / 0xc6d508) at +0.

Returns 'ptr' -- MSVC ctors hand `this` back in EAX.  this_size 0x66A:
the compared stores end at +0x666, and the stubbed CItem writes nothing,
so the CItem bytes past 0x66A stay out of the comparison by construction
(sizeof(CItem) differs unpacked and is not compared).
"""

CASE = {
    'name': 'CUIControlButtonInventoryHistoryIcon::CUIControlButtonInventoryHistoryIcon',
    'short': 'InvHistoryIcon::ctor',
    'exe': 0x633D50,
    'ours': ('map', '??0CUIControlButtonInventoryHistoryIcon@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x66A,
    'members': (),
    'field_mapped': False,
    'extra': {'ccb_orig': 0x4D47D0,
              'ccb_ours': ('map', '??0CUIControlButton@@QAE@PAVCUIPanel@@PAUUI_Control_Button_st@@EE@Z'),
              'ci_orig': 0x4E7840,
              'ci_ours': ('map', '??0CItem@@QAE@XZ')},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x66A)
    # the two pointer args are never dereferenced (both callees are
    # no-op stubs) -- 4-byte blocks whose contents are the sentinels the
    # recorded base-ctor call must show, kept above both image spans so
    # vptr_norm never mistakes them for vtable words.
    panel = blk_alloc(4)
    if inp.get('alias'):
        control_info = panel                      # one object, both args
    else:
        control_info = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x66A,
                [('panel', panel, 4, 'val'),
                 ('controlInfo', control_info, 4, 'val')])
    m.set_arg('panel', 0, struct.pack('<I', inp.get('panel', 0) & 0xFFFFFFFF))
    if not inp.get('alias'):
        m.set_arg('controlInfo', 0,
                  struct.pack('<I', inp.get('controlInfo', 0) & 0xFFFFFFFF))
    # both sides: the identical member-ctor primitives at their own bodies
    m.add_stub({'name': 'CUIControlButton::CUIControlButton', 'kind': 'code',
                'addr': addrs['ccb_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 'ecx'})
    m.add_stub({'name': 'CItem::CItem', 'kind': 'code',
                'addr': addrs['ci_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 'ecx'})
    return m


SETS = {
    # ordinary construction: distinct panel/controlInfo sentinels above
    # both image spans (ours maps ~0x142C000; vptr_norm zaps in-range
    # values, so a small sentinel would be zeroed on one side only)
    'set1-basic': dict(panel=0x20FF8040, controlInfo=0x20FF8060),
    # NULL panel and controlInfo: the stubs never dereference, the call
    # tuples must still carry the zeros
    'set2-nulls': dict(panel=0, controlInfo=0),
    # dword extremes on both pointers
    'set3-extremes': dict(panel=0xFFFFFFFF, controlInfo=0x80000000),
    # panel and controlInfo are the SAME object: both stub calls must
    # record that one pointer
    'set4-alias': dict(panel=0x20FF8080, alias=True),
    # near-adjacent pointers (a controlInfo inside a panel-sized struct):
    # pins that the two args stay distinct words in the call tuple
    'set5-adjacent': dict(panel=0x21001000, controlInfo=0x21001004),
}
