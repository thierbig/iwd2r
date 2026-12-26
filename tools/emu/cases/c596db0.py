"""0x596DB0 CInfCursor::CursorUpdate(CVidMode *pVidMode) -> void.

Per-frame pointer refresh (ours src/CInfCursor.cpp:28).  exe decode
(annotate.py 0x596DB0-0x596F57, this=esi, arg edi=[esp+0xC] pVidMode,
ret 4): arg NULL -> tail 0x596F52 plain ret (0x596DD6); [g_pBaldurChitin
0x8CF6DC + 0x1932] != 0 -> same tail (0x596DE0); dword [this] ==
m_bVisible 0 -> hidden arm 0x596DD8: vcall SetPointer(NULL,FALSE,-1)
(exe slot +0x108 @0x596DE0, pushes -1,0,0 = THREE stack dwords, pop 12)
+ dword [pVidMode+0xD4] = m_bPointerEnabled FALSE (0x596DE6).  Else
dispatch on dword [this+0x9F6] m_nCurrentCursor: unsigned ja 0x66 ->
default 0x596F44 (same SetPointer arm, NO m_bPointerEnabled store, NO
flag clear); else byte table 0x596F6C (even 0-46 -> 0, odd 1-45 and
47-99 -> 4, 100/101/102 -> 1/2/3) then jmp [x*4+0x596F58].  Arm 0
0x596E8D: SequenceSet real 0x7AE290 on m_vcCursors(this+0x108) with
m_nState [this+0x9FE]==0 ? cursor : cursor+1 (16-bit); FrameAdvance
vcall slot 0 on m_vcArrow(this+0x1E2) 0x596E7A; byte
[chitin+0x1902] = m_bPointerUpdated FALSE 0x596E83.  Arm 100 0x596E10:
m_nDirection [this+0x9FA] <= 6 unsigned else default, jmp
[eax*4+0x596FD4], constants 0->2 1->1 2->0 3->7 4->6 5->5 6->4 def->3,
each `add esi,0x1E2` -> the SAME SequenceSet/FrameAdvance/flag tail
(exe INLINES SetScrollArrowDirection).  Arm 101 0x596ED8: FrameAdvance
on m_vcToolTip(this+0x396) + flag clear.  Arm 102 0x596EF7: dword
[this+0x364] m_vcCustom.pRes NULL -> UtilAssert 0x780C00 "FALSE" line
0xE9 (0x596F03, noreturn -- EXCLUDED, line/file literals differ by
design); byte [this+0xA06] bAnimatingCustom 0 -> tail 0x596F52 plain
ret with NO flag clear; else FrameAdvance on m_vcCustom(this+0x2BC) +
flag clear.

Ours is arm-for-arm the same (objdump 0x628B50: even 0x628B96 with
cmove state select, 100 0x628BDD, 101 0x628BE4, 102 0x628BEC, default
0x628C06, byte table 0x628C64, dword table 0x628C50, tail 0x628C36,
hidden 0x628C26 with [edi+0xD4]=0, assert arm 0x628C3C line 0x5A).
TWO PER-IMAGE DELTAS, neither a defect: (1) ours' 3-arg SetPointer
vtable slot is +0x104 (0x628C10/26) where the exe's is +0x108 -- the
overloads are slot-swapped between images (mirror image of c597c50's
4-arg slot), so the fixture writes the shared SetPointer vstub at
+0x108 on the exe side and +0x104 on ours; (2) ours calls its REAL
SetScrollArrowDirection 0x629FF0 (via ILT 0x41C5A3, switch constants
source-verified identical incl. default -> 3, src/CInfCursor.cpp:349)
where the exe inlines the same constants -- the real function only
reads [this+0x9FA] and SequenceSets m_vcArrow, so no stub is needed
and the firing checks the parity.

Stubbed (inline_ok no-action both sides): FrameAdvance vcall through a
planted fake CVidCell vtable (slot 0, fixed ret -- all four cells
m_vcCursors/m_vcArrow/m_vcCustom/m_vcToolTip share it and live inside
`this`, so every real store into them compares), and the 3-arg
SetPointer vcall (records NULL,FALSE,-1 both sides).  REAL both sides:
CVidCell::SequenceSet (tiny store into the target cell) and, on ours,
SetScrollArrowDirection.  The chitin block is sized 0x1940 so the
+0x1932 gate field and the +0x1902 flag both exist; the vidmode block
is sized 0xE0 so the +0xD4 m_bPointerEnabled store lands inside it and
is prewritten 1 so the hidden-arm 1->0 is visible.  Sets cover: both
SequenceSet state selects (even cursor 4), the odd/default arm
(cursor 5), the ja boundary just above 0x66 (cursor 0x67), the
ctor-init -1 cursor (0xFFFFFFFF unsigned ja), hidden arm with the
m_bPointerEnabled 1->0, the f1932 gate over a visible pointer, the
arg-NULL plain ret (no SetPointer), direction 0/2/6/default through
the real-vs-inlined switch, tooltip arm, custom arm animating, and
custom arm idle with a prewritten flag staying 1 (no clear).  No field
map beyond the offsets above: CInfCursor is pack(2) with
source-annotated offsets (src/CInfCursor.h) and every field the body
touches was objdump-checked identical.
"""

import struct

CASE = {
    'name': 'CInfCursor::CursorUpdate',
    'short': 'InfCursor::CursorUpdate: dispatch arms + hidden SetPointer',
    'exe': 0x596DB0,
    'ours': ('map', '?CursorUpdate@CInfCursor@@QAEXPAVCVidMode@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# exe side: 3-arg SetPointer lives in CVidMode vtable slot +0x108;
# ours +0x104 (0x628C10/26) -- overloads slot-swapped between images.
EXE_SETPOINTER_SLOT = 0x108
OURS_SETPOINTER_SLOT = 0x104


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, STUB_PAGE, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1940)
    vidmode = blk_alloc(0xE0)
    vt = blk_alloc(0x120)
    cvt = blk_alloc(0x10)
    pres = blk_alloc(0x10)
    pv = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pvidmode', pv, 4, 'val')])
    m.set_arg('pvidmode', 0, p('<I', vidmode if inp['pv'] else 0))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this, b'\x99' * size)
    m.set_this(0x0, p('<I', inp['vis']))            # m_bVisible
    m.set_this(0x9F6, p('<I', inp['cur']))          # m_nCurrentCursor
    m.set_this(0x9FA, p('<I', inp['dir']))          # m_nDirection
    m.set_this(0x9FE, p('<I', inp['state']))        # m_nState
    m.set_this(0xA06, p('<B', inp['anim']))         # bAnimatingCustom
    m.set_this(0x364, p('<I', pres if inp['pres'] else 0))
    # the four CVidCells get the shared fake vtable (slot 0 = FrameAdvance)
    for off in (0x108, 0x1E2, 0x2BC, 0x396):
        m.set_this(off, p('<I', cvt))
    m.uc.mem_write(cvt, p('<I', STUB_PAGE + 0x110))
    m.uc.mem_write(chitin, b'\x99' * 0x1940)
    m.uc.mem_write(chitin + 0x1932, p('<I', inp['f1932']))
    if inp['flagpre']:
        m.uc.mem_write(chitin + 0x1902, p('<B', 1))
    m.uc.mem_write(vidmode, p('<I', vt))
    m.uc.mem_write(vidmode + 0xD4, p('<I', 1))      # m_bPointerEnabled
    # vtable: only the 3-arg SetPointer slot is read, at the side's slot
    slot = EXE_SETPOINTER_SLOT if side == 'orig' else OURS_SETPOINTER_SLOT
    m.uc.mem_write(vt + slot, p('<I', STUB_PAGE + 0x114))
    # g_pBaldurChitin -> chitin, per image
    m.uc.mem_write(addrs['gbaldur_' + side], p('<I', chitin))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CVidCell::FrameAdvance (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x110, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'inline_ok': True, 'default': {'ret': 1}})
    m.add_stub({'name': 'CVidMode::SetPointer (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x114, 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None] * 3,
                'inline_ok': True, 'default': {'ret': 1}})
    # REAL both sides: CVidCell::SequenceSet; on ours also the real
    # SetScrollArrowDirection (ILT 0x41C5A3 -> 0x629FF0).  No stubs.
    return m


def _s(**kw):
    base = dict(pv=1, vis=1, f1932=0, cur=4, dir=0, state=0, anim=1,
                pres=1, flagpre=0)
    base.update(kw)
    return base


SETS = {
    # arm 0 (even cursor): SequenceSet(cursor) vs SequenceSet(cursor+1)
    'even-state0': _s(),
    'even-state1': _s(state=1),
    # odd cursor -> default arm: SetPointer(NULL,FALSE,-1), flag NOT cleared
    'odd-default': _s(cur=5),
    # ja boundary just above 0x66 -> default arm
    'big-default': _s(cur=0x67),
    # ctor-initialized -1 (0xFFFFFFFF) -> unsigned ja -> default arm
    'cur-neg1': _s(cur=0xFFFFFFFF),  # lint: ok (value, not address)
    # hidden: SetPointer arm + m_bPointerEnabled 1->0, flag NOT cleared
    'hidden': _s(vis=0),
    # chitin +0x1932 set: plain ret BEFORE the visible check, no SetPointer
    'f1932-gate': _s(f1932=1),
    # arg NULL: plain ret, no SetPointer (distinct from the hidden arm)
    'argnull': _s(pv=0),
    # arm 100 through the real-vs-inlined direction switch
    'dir0': _s(cur=100, dir=0, flagpre=1),
    'dir2': _s(cur=100, dir=2),
    'dir6': _s(cur=100, dir=6),
    'dir-default': _s(cur=100, dir=7),
    # arm 101: FrameAdvance on m_vcToolTip + flag clear
    'tooltip101': _s(cur=101, flagpre=1),
    # arm 102 animating: FrameAdvance on m_vcCustom + flag clear
    'custom102-anim': _s(cur=102, flagpre=1),
    # arm 102 idle: plain ret, prewritten flag must STAY 1 (no clear)
    'custom102-noanim': _s(cur=102, anim=0, flagpre=1),
}
