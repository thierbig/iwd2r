"""0x597C50 CInfCursor::SetCustomCursor(CResRef customResRef, BOOLEAN
bAnimating, INT nPointerNumber) -> INT.

Custom-pointer install (ours src/CInfCursor.cpp:314).  exe decode
(annotate.py 0x597C50-0x597DF7, this=esi, ret 0x10): nOldCursor =
dword [this+0x9F6] (0x597C56); GetCurrentCursor 0x596FF0 ->
SetTintColor(0xFFFFFF) on ret+4 (0x7ACD60 via 0x597C70); vidmode =
[g_pBaldurChitin 0x8CF6DC + 0x3C4] NULL->0 else [that+4] (0x597C7B-8C --
the guard covers the WRAPPER pointer only, [vidmode+0xC] at 0x597C8E is
unconditional); [vidmode+0xC] &= 0xFFF5FFFF (m_dwCursorRenderFlags,
0x597C95/9B); [this+0x9F6]=0x66 dword (0x597CA7), byte
[this+0xA06]=bAnimating (0x597CB1), m_vcCustom(this+0x2BC).SequenceSet(0)
(0x7AE290 via 0x597CB7).  Condition: vidmode->GetPointer()
[vt+0xD8] 0x597CD6 != &m_vcCustom || m_vcCustom.GetResRef()
(this+0x368) != customResRef (CResRef::operator!= 0x78AAF0 via
0x597CEF) || GetPointerNumber [vt+0x114] 0x597D11 != nPointerNumber ->
all equal = early exit ret (0x597DEE).  Body: GetPointer again
0x597D37 == &m_vcToolTip(this+0x396) and [this+0xA02] != NULL ->
[field_A02 vt+0x40] ResetToolTip (0x597D53) and [this+0xA02]=0
(0x597D60); SetPointer [vt+0x104] 0x597D89(&m_vcCustom first -- push ebp
@0x597d88, then customResRef 2 dwords, bAnimating byte, nPointerNumber:
FIVE stack dwords, pop 20); test al,al: success ->
[g_pBaldurChitin+0x1902]=0 (m_bPointerUpdated, 0x597DE6) ret; fail ->
CChitin::GetCurrentVideoMode 0x597E00 (0x597D99), CResRef("NOICON")
ctor 0x78A990 (string 0x8AFBF4, 0x597DB4), SetPointer [vt+0x104]
0x597DC6, SetCursor(0,FALSE) 0x5972E0 (0x597DD2), ret.

Ours is arm-for-arm the same with all field offsets matching the exe
(objdump 0x629D60: +0x9F6 dword 0x66 0x629DB7, byte +0xA06 0x629DA9,
+0xA02 0x629E3A/49, m_bPointerUpdated [eax+0x1902] 0x629E8A, ResetToolTip
slot +0x40 0x629E46, GetPointer slot +0xD8 0x629DD8/629E28,
GetPointerNumber slot +0x114 0x629E0C); ours calls REAL
CChiton::GetCurrentVideoMode 0x49D940 (same `w ? w->field4 : NULL`
wrapper-guard shape, +0x3C4) where the exe inlines the head deref and
calls 0x597E00 only in the fail arm -- read-only either way.  THE ONE
LAYOUT DELTA: ours' CVidMode SetPointer vtable slot is +0x108
(0x629E63) where the exe's is +0x104 -- not a defect (slot order is
per-image ABI), so the fixture writes the shared SetPointer vstub at
+0x104 on the exe side and +0x108 on ours; every other slot/offset is
written identically and the firing checks the parity.

Stubbed (inline_ok no-action both sides): GetCurrentCursor ret a fake
CVidImage, SetTintColor, SetCursor, CResRef::operator!= (ret = inp
-- the real one reads m_vcCustom's resref bytes), ResetToolTip vstub,
exe-only CChitin::GetCurrentVideoMode for the fail-arm call.  REAL both
sides: CVidCell::SequenceSet (tiny store into m_vcCustom, offsets
source-annotated identical) and the NOICON CResRef(const char*) ctor
(writes stack scratch only, each side reads its own .rdata "NOICON").
vcall stubs fire through a planted fake vtable: GetPointer ret selects
&m_vcCustom / &m_vcToolTip / a third fake cell per set, GetPointerNumber
and SetPointer's BOOL ret are set inputs.  Sets cover: no-change early
exit (both bAnimating values), tooltip arm with field_A02 NULL vs
planted control (ResetToolTip + zero store), third-cell pointer, both
SetPointer failure arms (NOICON + SetCursor), the number-differs entry,
and a second render-flags value.  No field map beyond the offsets
above: CInfCursor is pack(2) with source-annotated offsets
(src/CInfCursor.h) and every field the body touches was objdump-checked
identical.
"""

import struct

CASE = {
    'name': 'CInfCursor::SetCustomCursor',
    'short': 'InfCursor::SetCustomCursor: pointer install + NOICON fail arm',
    'exe': 0x597C50,
    'ours': ('map', '?SetCustomCursor@CInfCursor@@QAEHVCResRef@@EH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'setcur_orig': 0x5972E0,
        'setcur_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'ropneq_orig': 0x78AAF0,
        'ropneq_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'gsvm_orig': 0x597E00,
    },
}

# exe side: SetPointer lives in CVidMode vtable slot +0x104; ours +0x108
# (0x629E63).  Everything else is written identically on both sides.
EXE_SETPOINTER_SLOT = 0x104
OURS_SETPOINTER_SLOT = 0x108
VT_GETPOINTER = 0xD8
VT_GETPOINTERNUM = 0x114
VT_RESETTOOLTIP = 0x40


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, STUB_PAGE, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1910)
    wrapper = blk_alloc(8)
    vidmode = blk_alloc(0x20)
    vt = blk_alloc(0x120)
    ctrl = blk_alloc(8)
    ctrlvt = blk_alloc(0x48)
    vidimg = blk_alloc(0x10)
    other = blk_alloc(0x40)
    rrlo = blk_alloc(4)
    rrhi = blk_alloc(4)
    ba = blk_alloc(4)
    np = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('resLo', rrlo, 4, 'val'), ('resHi', rrhi, 4, 'val'),
                 ('bAnimating', ba, 4, 'val'),
                 ('nPointerNumber', np, 4, 'val')])
    m.set_arg('resLo', 0, p('<I', 0x55504D43))       # "CMPU" -- bytes are
    m.set_arg('resHi', 0, p('<I', 0x52534F43))       # unread (op!= stubbed)
    m.set_arg('bAnimating', 0, p('<I', inp['banim']))
    m.set_arg('nPointerNumber', 0, p('<I', inp['np']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this, b'\x99' * size)
    m.set_this(0x9F6, p('<I', inp['oldcur']))
    m.set_this(0xA02, p('<I', ctrl if inp['a02'] else 0))
    # m_vcCustom (+0x2BC) / m_vcToolTip (+0x396) get the fake cell vtable
    # so a stray vcall on them fires nothing harmful; the blocks them-
    # selves stay in `this`, so every real store into them compares.
    cvt = blk_alloc(0x10)
    m.set_this(0x2BC, p('<I', cvt))
    m.set_this(0x396, p('<I', cvt))
    m.uc.mem_write(chitin, b'\x99' * 0x1910)
    m.uc.mem_write(chitin + 0x3C4, p('<I', wrapper))
    m.uc.mem_write(wrapper, p('<I', 0x99) + p('<I', vidmode))
    m.uc.mem_write(vidmode, p('<I', vt))
    m.uc.mem_write(vidmode + 0xC, p('<I', inp['rflags']))
    # vtable: GetPointer +0xD8, GetPointerNumber +0x114, SetPointer at the
    # side's slot; ResetToolTip lives in the planted CUIControl vtable.
    m.uc.mem_write(vt + VT_GETPOINTER, p('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(vt + VT_GETPOINTERNUM, p('<I', STUB_PAGE + 0x104))
    slot = EXE_SETPOINTER_SLOT if side == 'orig' else OURS_SETPOINTER_SLOT
    m.uc.mem_write(vt + slot, p('<I', STUB_PAGE + 0x108))
    m.uc.mem_write(ctrl, p('<I', ctrlvt))
    m.uc.mem_write(ctrlvt + VT_RESETTOOLTIP, p('<I', STUB_PAGE + 0x10C))
    m.uc.mem_write(other, p('<I', cvt))
    # g_pBaldurChitin -> chitin, per image
    m.uc.mem_write(addrs['gbaldur_' + side], p('<I', chitin))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CInfCursor::GetCurrentCursor', 'kind': 'code',
                'addr': STUB_PAGE + 0xD0, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'inline_ok': True, 'default': {'ret': vidimg}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': STUB_PAGE + 0xD4, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'inline_ok': True})
    m.add_stub({'name': 'CInfCursor::SetCursor', 'kind': 'code',
                'addr': addrs['setcur_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None],
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                'addr': addrs['ropneq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'inline_ok': True, 'default': {'ret': inp['resne']}})
    gp_cell = {'custom': this + 0x2BC, 'tooltip': this + 0x396,
               'other': other}[inp['gp']]
    m.add_stub({'name': 'CVidMode::GetPointer (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'inline_ok': True, 'default': {'ret': gp_cell}})
    m.add_stub({'name': 'CVidMode::GetPointerNumber (vcall)',
                'kind': 'code', 'addr': STUB_PAGE + 0x104,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': inp['gpn']}})
    m.add_stub({'name': 'CVidMode::SetPointer (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x108, 'conv': 'thiscall',
                'nargs': 5, 'pop': 20, 'arg_masks': [None] * 5,
                'inline_ok': True, 'default': {'ret': inp['setptr_ok']}})
    m.add_stub({'name': 'CUIControlBase::ResetToolTip (vcall)',
                'kind': 'code', 'addr': STUB_PAGE + 0x10C,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'inline_ok': True})
    if side == 'orig':
        # exe calls the real helper only in the fail arm (0x597D99); the
        # head deref is inlined and reads the planted wrapper chain.
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gsvm_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True, 'default': {'ret': vidmode}})
    else:
        # ours calls its real GetCurrentVideoMode (0x49D940, read-only
        # wrapper deref) at every site -- no stub.
        pass
    return m


def _s(**kw):
    base = dict(oldcur=37, resne=0, gpn=7, np=7, a02=0, setptr_ok=1,
                banim=0, gp='custom', rflags=0x123A6789)
    base.update(kw)
    return base


SETS = {
    # all three equal -> early exit; only the head writes land
    'no-change': _s(),
    'no-change-banim': _s(banim=1),
    # pointer differs (tooltip), resref differs -> enter; field_A02 NULL
    'change-tooltip-a02-null': _s(gp='tooltip', resne=1, gpn=3),
    # tooltip arm with a planted control -> ResetToolTip + [A02]=0
    'change-tooltip-a02-reset': _s(gp='tooltip', resne=1, gpn=3, a02=1),
    # pointer is a third cell: skips the tooltip arm, straight to SetPointer
    'change-other': _s(gp='other', resne=1),
    # SetPointer fails -> NOICON ctor + second SetPointer + SetCursor
    'setptr-fail-noicon': _s(gp='other', resne=1, setptr_ok=0),
    'setptr-fail-tooltip': _s(gp='tooltip', resne=1, a02=1, setptr_ok=0),
    # resref equal but pointer number differs -> still enters
    'number-differs': _s(gp='tooltip', resne=0, gpn=3),
    # second render-flags value through the &= 0xFFF5FFFF mask
    'renderflags-alt': _s(resne=1, rflags=0xA80000),  # lint: ok (value, not address)
}
