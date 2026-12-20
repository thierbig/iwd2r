"""0x427EA0 CBaldurEngine::UpdateTextForceColor(CUIControlTextDisplay*
pText, UINT rgbTextColor, const char* format, ...) -- cdecl varargs
static (ours' recovery; exe is QAEX with this on the stack, unread).

Differential contract, per the exe listing 0x427EA0-0x427FD3: the
compared call lanes are CSound::CSound 0x7A8BB0 (@0x427ECF, STR_RES::
cSound -- c427fe0 identification), CUIControlTextDisplay::DisplayString
0x4E20F0 (@0x427F7C, this = esi = pText), CSound::~CSound 0x7A8E20
(@0x427FAC), and the UtilAssert 0x780C00 tripwire (@0x427F1C line
0x1028, 'ptext-null' fires "pText != NULL").  exe frame: SEH prologue
(push -1/scope/fs; sub esp,0x6c; push esi/edi), stack args this@+4
(unread), pText@+8, rgb@+0xC, fmt@+0x10, va0@+0x14.

DisplayString's compared tail (0x427F5E-0x427F74, thiscall ecx=esi):
arg3 = [esi+0xA72] (pText's label color, loaded @0x427F58), arg4 =
[esp+0x8C] = the rgb parameter (@0x427F51 -- this is what "force"
means: the caller's color replaces the object's text color), arg5 =
[0x84C960] (static -1, .rdata image bytes == ours' -1 literal), arg6 =
FALSE, arg7 = TRUE; args 1/2 are the two CString stack temps (masked).

Ours-side offsets are live: pText's m_rgbLabelColor/m_rgbTextColor are
read through layout.our_offsets on the build PDB (exe pins 0xA72/0xA7A
as its own facts), and the case seeds the same color bytes at each
side's own offset of a real mapped pText block -- so the compared
color lanes prove each side reads its own declared member.

Waivers (calls_eq-excluded or masked, by construction):
1. CString representation mechanics are inline_ok invisible on both
   sides (c427fe0 waiver 1): exe CString_Construct 0x7FCC88 x2
   (@0x427F2D buffer static, @0x427F4C "" literal 0x8C5CF8) and three
   CString_Destruct 0x7FCC1A (@0x427F8D/0x427F9B/0x427FBD); ours
   re-ctors CString(buffer)/CString("") per site through the compat
   shim (ctor/dtor stubs added ours-side).
2. Format seam (c427fe0 waiver 2 / c768fa0 precedent): exe sprintf_s
   0x7E849E @0x427EF9 (4 args, caller-cleanup) vs ours' _vsnprintf
   inlining to the __stdio_common_vsprintf IAT call (7 args) -- both
   stubbed inline_ok, per-argument bytes not compared.
3. UtilAssert noreturn tripwire (c4c70e0 precedent): nLine/file/pText
   masked (exe pins 0x1028; ours uses the real __LINE__), pExpr
   compared by content; noreturn halts both machines at the call.
4. DisplayString's two const CString& args are stack temps on both
   sides (different temp slots) -- masked; the __POSITION* return is
   discarded by both bodies, stubbed to a shared fake constant.

No this-object or arg-block writes on either side (the only object
touch, pText's color reads, happens inside each side's own layout), so
the write-seq and final-state lanes carry the contract together with
the call lanes.
"""

import struct

CASE = {
    'name': 'CBaldurEngine::UpdateTextForceColor',
    'short': 'UpdateTextForceColor',
    'exe': 0x427EA0,
    # ours dropped the unread this (static member, cdecl -- exe QAEX's
    # this@+4 is never read), hence S- vs Q-mangling
    'ours': ('map', '?UpdateTextForceColor@CBaldurEngine@@'
                    'SAXPAVCUIControlTextDisplay@@IPBDZZ'),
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
        # the __stdio_common_vsprintf IAT slot -- bind that slot
        # (kind 'iat', c427fe0 waiver 2)
        'fmt_ours': ('import', 'api-ms-win-crt-stdio-l1-1-0.dll'
                               '!__stdio_common_vsprintf'),
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'ds': 0x4E20F0,
        'ds_ours': ('map', '?DisplayString@CUIControlTextDisplay@@QAEPAU'
                           '__POSITION@@ABVCString@@0IIHEE@Z'),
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

# exe-side facts (exe disassembly only): pText member offsets the exe
# reads.  ours' equivalents are read live in build().
EXE_LABEL_REL = 0xA72
EXE_TEXT_REL = 0xA7A


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO

    # live ours-side member offsets (never pinned)
    label_rel, text_rel = EXE_LABEL_REL, EXE_TEXT_REL
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CUIControlTextDisplay')
        label_rel = offs['m_rgbLabelColor'][0]
        text_rel = offs['m_rgbTextColor'][0]

    # cdecl stack frame.  exe (QAEX, this on the stack, unread): this,
    # pText, rgb, fmt, va0.  ours is the static-cdecl recovery: pText,
    # rgb, fmt, va0 -- same named cells in a shifted order, with ours'
    # unused th LAST so it shifts nothing (c427fe0 pattern).
    th = blk_alloc(4)
    # pText must be REAL mapped memory: the exe derefs it at +0xA72 and
    # ours at its own live offset.  The object is plain bump-heap scratch
    # (identical allocation order on both sides, so heap tokens line up);
    # the pushed argument is a 4-byte 'val' pointer cell holding its
    # address -- or NULL for the 'ptext-null' set.
    obj_size = max(EXE_TEXT_REL + 4, text_rel + 4) + 0x10
    ptext_cell = blk_alloc(4)
    ptext_obj = blk_alloc(obj_size)
    rgb_cell = blk_alloc(4)
    fmtb = blk_alloc(0x20)
    va0 = blk_alloc(4)

    blocks = [
        ('ptext', ptext_cell, 4, 'val'),
        ('rgb', rgb_cell, 4, 'val'),
        ('fmt', fmtb, 0x20, 'ref'),
        ('va0', va0, 4, 'ref'),
    ]
    if side == 'orig':
        blocks.insert(0, ('th', th, 4, 'val'))
    else:
        blocks.append(('th', th, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, blocks)
    w = m.uc.mem_write

    # the object's colors, seeded at each side's own member offset --
    # identical values so the compared color lanes flow on both sides
    label_color = 0x00FFFFFF
    text_color = 0x00C0C0C0  # lint: ok RGB color value, not an address
    w(ptext_obj + label_rel, p('<I', label_color))
    w(ptext_obj + text_rel, p('<I', text_color))

    w(th, p('<I', 0))                       # this: unread on both sides
    ptext = 0 if inp.get('ptext_null') else ptext_obj
    w(ptext_cell, p('<I', ptext))
    w(rgb_cell, p('<I', inp['rgb']))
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
    # (c427fe0 identification)
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code', 'addr': a('snd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code', 'addr': a('sndd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # Format seam (waiver 2): both sides inline_ok, dropped from the lane
    if side == 'orig':
        m.add_stub({'name': 'fmt', 'kind': 'code', 'addr': a('fmt'),
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'arg_masks': [0, None, None, None],
                    'default': {'ret': 0}, 'inline_ok': True})
    else:
        # (options_lo, options_hi, str, size, fmt, locale, va_list) --
        # cdecl caller-cleanup; CRT options/locale and the stack buffer
        # masked, size/fmt/va_list compared (but the whole stub is
        # inline_ok anyway)
        m.add_stub({'name': 'fmt', 'kind': 'iat', 'addr': a('fmt'),
                    'conv': 'cdecl', 'nargs': 7, 'pop': 0,
                    'arg_masks': [0, 0, 0, None, None, 0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
    # CUIControlTextDisplay::DisplayString (waiver 4): thiscall -- this
    # in ECX, callee pops the 7 stack args.  raw[0]=this (pText, both
    # sides ecx), raw[1..2] = the two CString temps (masked), raw[3] =
    # label color, raw[4] = rgb param, raw[5] = -1 marker, raw[6] =
    # FALSE, raw[7] = TRUE.
    fake_pos = 0x62000000      # __POSITION* ret, discarded by both bodies
    m.add_stub({'name': 'ds', 'kind': 'code', 'addr': a('ds'),
                'conv': 'thiscall', 'nargs': 7, 'pop': 0x1C,
                'arg_masks': [None, 0, 0, None, None, None, None, None],
                'default': {'ret': fake_pos}})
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


W = dict(rgb=0x00FF8000)  # lint: ok RGB color value, not an address

SETS = {
    # pText real, forced color flows through the arg lane into arg4
    'ok': dict(W),
    # a second forced color: same stream, rgb lane flows
    'alt-rgb': dict(W, rgb=0x00102030),
    # NULL pText: both sides trip "pText != NULL" and halt at UtilAssert
    'ptext-null': dict(W, ptext_null=True),
}
