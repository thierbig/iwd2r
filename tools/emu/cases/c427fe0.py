"""0x427FE0 CBaldurEngine::UpdateLabel(CUIPanel* pPanel, DWORD nID,
const char* format, ...) -- cdecl varargs member (this on the stack).

Differential contract, per the exe listing 0x427FE0-0x428122: the
compared call lanes are CSound::CSound 0x7A8BB0 (@0x428024), the format
call (sprintf_s 0x7E849E @0x42804B vs ours' _vsnprintf), CUIPanel::
GetControl 0x4D2CA0 (@0x428080), CUIControlLabel::SetText 0x4E46F0
(@0x4280C0), CSound::~CSound 0x7A8E20 (@0x4280E2), and the UtilAssert
0x780C00 tripwire (noreturn stub; 'panel-null' fires "pPanel != NULL"
at 0x42806E line 0x1055, 'label-null' fires "pLabel != NULL" at
0x42809B line 0x1057).  exe frame: SEH + 0x1070 alloca via _alloca_probe
0x7E8370 @0x427FFA (no stub -- both sides execute their real chkstk
natively, the sub esp,eax is the callee's own code); stack args
this@+4 (unread), pPanel@+8, nID@+0xC, fmt@+0x10, va0@+0x14.

IDENTIFICATION (commit 868b2e5a6 reverted the wrong fix 014bc24a6):
the exe's single CSound ctor/dtor pair in this function (ctor 0x7A8BB0
@0x428024, dtor 0x7A8E20 @0x4280E2) is STR_RES::cSound, not a stray
local -- the tail destroys ~CString@[esp+0x88] (0x4280D1), ~CString@
[esp+8] (0x4280F3), ~CSound@[esp+0x10] (0x4280E2), then ~CString@[esp+
0xC] (0x428107): that last CString, destroyed after the CSound and
never constructed by a call, is STR_RES::szText with its trivial MFC
ctor inlined, and the CSound at [esp+0x10] right above it is
STR_RES::cSound.  FetchString pins the member count (lone STR_RES
frame: one CSound dtor 0x427BF9, one CString dtor 0x427C07).  ours'
STR_RES (CStrRes.h) is already { CString szText; CSound cSound; }, so
the port matches with no extra local.  The CSound ctor/dtor stubs stay
COMPARED (c428ad0 precedent) to pin the exactly-one-ctor shape.

Waivers (calls_eq-excluded or masked, by construction):
1. CString representation mechanics are inline_ok invisible on both
   sides (c4876e0 waiver 2 precedent): VC6 hoists the temps defaulted
   from the [0x8C1758] empty singleton (raw dword stores into the stack
   region -- dropped by the write filter), builds the buffer temp with
   CString_Construct 0x7FCC88 (@0x4280AC) and tears down three ~CString
   0x7FCC1A (@0x4280D1/0x4280F3/0x428107); ours re-ctors CString(buffer)
   per site through the compat shim (default/copy/LPCSTR ctor + dtor
   stubs added ours-side; harmless if the compiler inlines them).  The
   formatted text itself never leaves the dropped stack region and
   nothing reads it (both format stubs and the SetText temp are
   stubbed).
2. The format pair is masked on dst (exe stack buffer vs ours stack
   buffer) and compared on size (0x1000 both), fmt and &va0 (both
   shared arg blocks).  exe sprintf_s 0x7E849E is cdecl caller-cleanup
   (add esp,0x10 at 0x428057); ours' _vsnprintf inlines to the
   __stdio_common_vsprintf IAT call at 0x491D2E (options lo/hi +
   locale masked, str/size/fmt/va_list compared), bound kind:'iat'
   (c480480 precedent) -- the stub writes the magic into the slot.
3. UtilAssert noreturn tripwire (c4c70e0 precedent): nLine masked (exe
   pins 0x1055/0x1057; ours uses the real __LINE__), file and pText
   masked, pExpr compared by content -- firing sets prove both sides
   assert the same condition; the noreturn stub halts both machines at
   the call, before the epilogue.
4. GetControl rets a shared fake-label constant on both sides (nothing
   dereferences it); SetText's receiver is that same constant and its
   const CString& arg is a stack temp (masked).

No this-object or arg-block writes on either side (the panel/label
pointers are constants and never dereferenced), so the write-seq and
final-state lanes carry the contract together with the call lanes.
"""

import struct

CASE = {
    'name': 'CBaldurEngine::UpdateLabel',
    'short': 'UpdateLabel',
    'exe': 0x427FE0,
    # ours dropped the unread this (static member, cdecl -- exe QAEX's
    # this@+4 is never read), hence S- vs Q-mangling
    'ours': ('map', '?UpdateLabel@CBaldurEngine@@SAXPAVCUIPanel@@IPBDZZ'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'snd': 0x7A8BB0,
        'snd_ours': ('map', '??0CSound@@QAE@XZ'),
        'sndd': 0x7A8E20,
        'sndd_ours': ('map', '??1CSound@@UAE@XZ'),
        'fmt': 0x7E849E,
        # ours' _vsnprintf inlines (stdio.h vsnprintf.h) to a call through
        # the __stdio_common_vsprintf IAT slot (call [0x1036E20] at ours
        # 0x491D2E, slot owned by api-ms-win-crt-stdio-l1-1-0.dll) -- bind
        # that slot (kind 'iat'); the slot holds an unbound hint/name RVA
        # in the emu loader.
        'fmt_ours': ('import', 'api-ms-win-crt-stdio-l1-1-0.dll'
                                 '!__stdio_common_vsprintf'),
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gc': 0x4D2CA0,
        'gc_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'st': 0x4E46F0,
        'st_ours': ('map', '?SetText@CUIControlLabel@@QAEXABVCString@@@Z'),
        # exe-only VC6 temp machinery (waiver 1)
        'strc': 0x7FCC88,
        'strd': 0x7FCC1A,
        # ours-only compat CString shim mechanics (waiver 1)
        'strc0_ours': ('map', '??0CString@@QAE@XZ'),
        'strcp_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'strcs_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'strd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO
    # cdecl stack frame.  exe (QAEX, this on the stack, unread): this,
    # pPanel, nID, fmt, va0.  ours is the static-cdecl recovery: pPanel,
    # nID, fmt, va0 -- same named cells in a shifted order, with ours'
    # unused th LAST so it shifts nothing (the region names line up for
    # the write filter and final_state either way; neither side reads
    # th, and BLK addresses differ across the two builds by design --
    # _norm compares region names, not raw block addresses).
    th = blk_alloc(4)
    panel_cell = blk_alloc(4)
    nid = blk_alloc(4)
    fmtb = blk_alloc(0x20)
    va0 = blk_alloc(4)

    blocks = [
        ('panel', panel_cell, 4, 'val'),
        ('nid', nid, 4, 'val'),
        ('fmt', fmtb, 0x20, 'ref'),
        ('va0', va0, 4, 'ref'),
    ]
    if side == 'orig':
        blocks.insert(0, ('th', th, 4, 'val'))
    else:
        blocks.append(('th', th, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, blocks)
    w = m.uc.mem_write

    # fake panel/label constants -- never dereferenced, only recorded
    panel = 0 if inp.get('panel_null') else 0x62000000
    label = 0 if inp.get('label_null') else 0x62000000
    w(panel_cell, p('<I', panel))
    w(th, p('<I', 0))                       # this: unread on both sides
    w(nid, p('<I', 3))
    w(fmtb, b'HP %d/%d\0' + b'\0' * 0x15)
    w(va0, p('<i', 42))

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # UtilAssert noreturn tripwire (c4c70e0): nLine/file/pText masked,
    # pExpr compared by content; noreturn halts both machines.
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # STR_RES::cSound -- COMPARED pair, pins the exactly-one-ctor shape
    # (identification note above); flipped inline_ok only if ours'
    # trivial ctor inlines.
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # Format seam (waiver 2): the exe's _vsnprintf (CRT statically linked,
    # 4 args) vs ours' __stdio_common_vsprintf inline (UCRT, 7 args) --
    # different arities for the same operation, so both sides are stubbed
    # inline_ok (c768fa0 precedent): dropped from the calls lane, the
    # per-argument bytes are not compared; the formatted result is
    # witnessed by the SetText CString receiver instead.
    if side == 'orig':
        m.add_stub({'name': 'fmt', 'kind': 'code', 'addr': a('fmt'),
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'arg_masks': [0, None, None, None],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # (options_lo, options_hi, str, size, fmt, locale, va_list) --
        # cdecl, caller-cleanup (add esp,0x1C at 0x491D34); CRT options
        # and locale are internal, str is a stack buffer, size/fmt/
        # va_list compared.
        m.add_stub({'name': 'fmt', 'kind': 'iat', 'addr': a('fmt'),
                    'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                    'arg_masks': [0, 0, 0, None, None, 0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
    # CUIPanel::GetControl -- compared receiver/nID, per-set label ret
    m.add_stub({'name': 'gc', 'kind': 'code', 'addr': a('gc'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': label}})
    # CUIControlLabel::SetText(const CString&) (waiver 4); thiscall --
    # this in ECX, so the callee pops ONLY the one stack arg.
    m.add_stub({'name': 'st', 'kind': 'code', 'addr': a('st'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})
    # CString representation mechanics (waiver 1): invisible inline_ok
    if side == 'orig':
        m.add_stub({'name': 'strc', 'kind': 'code', 'addr': a('strc'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'inline_ok': True})
        m.add_stub({'name': 'strd', 'kind': 'code', 'addr': a('strd'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True})
    else:
        for nm, key, nargs in (
                ('CString::CString', 'strc0', 0),
                ('CString::CString(const CString&)', 'strcp', 1),
                ('CString::CString(LPCSTR)', 'strcs', 1),
                ('CString::~CString', 'strd', 0)):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                        'conv': 'thiscall', 'nargs': nargs,
                        'pop': 4 * nargs, 'arg_masks': [0] * (nargs + 1),
                        'inline_ok': True})
    return m


SETS = {
    'ok': {},
    'panel-null': {'panel_null': True},
    'label-null': {'label_null': True},
}
