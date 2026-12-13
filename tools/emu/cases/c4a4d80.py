"""emu case 0x4A4D80 CGameEffect::sub_4A4D80.

Thiscall (CGameSprite* pSprite, INT nAmount), void return: the damage
number popup.  nAmount < 1 returns before anything is built.  Otherwise
it formats the amount ("HIT_POINTS" SetToken pair), fetches the amount
text via CBaldurEngine::FetchString -- strref 8667 (0x21DB) when
nAmount == 1, 8666 (0x21DA) when nAmount >= 2; the 1<n<2 slot between
the two arms is dead for ints -- into sText, then hands the sprite name,
sText, a RANGE_COLORS[name color] COLORREF, RGB(0xD7,0xD7,0xBE), -1 and
the sprite id twice to CBaldurMessage::DisplayText.

Waivers:

1. CString machinery inline_ok, divergent per-side sets (c5EFCC0 waiver
   4 shape): exe VC6 runtime -- CString_Construct 0x7FCC88 (x2: the
   "HIT_POINTS" token temp and the sAmount buffer temp, calls 0x4a4dc7 /
   0x4a4de6), _itoa 0x7F7A60 (call 0x4a4dd9, caller pops 0xc), the
   trailing op== slot 0x7FCD57 (call 0x4a4e0a) and CString_Destruct
   0x7FCC1A (0x4a4e18 / 0x4a4e25 / 0x4a4e85 / 0x4a4ed4 -- 0x4a4e85 is
   the fetched-temp dtor shared by both arms).  Two VC6 cleanup shapes
   matter for stack balance and are mirrored by the stub pops: SetToken
   0x7FC1A5 rets $0x4 leaving its second LPCSTR (the digits chars,
   `push %eax` 0x4a4df1) on the stack (chained cleanup) which the
   trailing slot's own `ret $0x4` sweeps (the
   `mov ecx,eax; call` pair 0x4a4e08-0x4a4e0a, both rets objdump
   verified; ours' SetToken rets $0x8 normally), and DisplayText
   0x43DF60 rets $0x1c sweeping all 28 bytes (verified 0x43df9a) --
   the epilogue's `add $0x1c,%esp; ret $0x8` 0x4a4ee8-0x4a4eeb confirms
   nothing else is left.  SetToken IS compared (receiver only -- its
   string args are per-side stack temps: exe pushes LPCSTR chars
   pointers 0x4a4df1/0x4a4df7, ours passes CString& temps -- masked)
   but its `pop` is per side; the trailing slot is exe-only
   inline_ok -- vs ours' mfc_string.h
   compat: default ctor 0x8FBB60, literal ctor 0x8FBAF0, CString dtor
   0x8FBB90, compat::detail::FormatArg<int&> 0x48AFC0 and the private
   CString::FormatPrintf 0x8FC4B0 variadic (mfc_string.h:113 Format
   template lowering; the src NOTE at CGameEffect.cpp:1398 documents the
   _itoa divergence).  Every one of those is inline_ok on its own side
   and stays out of the compared stream; the fire counts differ one
   sided and are waived.  The only CString op both sides actually CALL
   is operator= (exe 0x7FCD07 at 0x4a4e4b / 0x4a4e78, ours 0x8FBBA0) --
   that one is a COMPARED stub pinning the assignment sites (one per
   arm, site+count); its source operand is per-side -- the exe pushes
   the FetchString return straight through (`push %eax` 0x4a4e41, the
   stub's fslot token) while ours pushes its own sret temp (a stack
   slot, 'STACK*') -- so arg1 is masked.  Arm selection is carried by
   the COMPARED FetchString strref (0x21DB vs 0x21DA).  The exe-only
   CString_Construct stubs use ret 'ecx' (ctor returns this); the
   resulting [eax] deref at 0x4a4deb reads a per-side stack temp whose
   value feeds only SetToken's masked LPCSTR string-arg slots
   (waiver 4).
2. ours-only getters inline_ok, exe reads them inline: GetId
   (exe `mov ebp,[edi+0x5c]` 0x4a4db7), GetBaseStats (exe embeds the
   stats in the sprite and reads the color byte straight off
   sprite+0x5CA, `xor eax,eax; mov al,[edi+0x5ca]` 0x4a4e96-0x4a4e98),
   GetTlkTable (exe `lea ecx,[eax+0x1cc8]` 0x4a4df8) and
   GetBaldurMessage (exe `lea esi,[ecx+0x4888]` 0x4a4ea6).  The id and
   color are planted per side directly (uc.mem_write never enters the
   compared write log) and still reach the compared stream as
   DisplayText stack args 5/6, 0-based (id twice) and 2 (COLORREF).
3. CCreatureFileHeader layout divergence (standing exe-struct-size
   finding): the name color byte is exe sprite+0x5CA vs ours
   GetBaseStats()+0x26 -- m_colors[2], m_colors at 0x24 asserted via
   layout.our_offsets (src FileFormat.h `/* 0024 */ BYTE m_colors[7]`,
   src reads m_colors[2] at CGameEffect.cpp:1412).  Planted per side at
   each side's own offset with NO field_map; the only observable is the
   compared DisplayText COLORREF (waiver 6), never the offset itself.
   Fixtures restrict the byte to 0..3 (exe indexes 0x85E8D8[eax*4] with
   the zero-extended byte; larger indices would read past the probed
   table head).
4. Amount text literal bytes unobservable: exe builds sAmount with
   _itoa into a stack buffer, ours with the compat Format template --
   neither side's decimal bytes are compared (SetToken's string args
   are per-side -- exe LPCSTR chars pointers, ours CString& temps --
   masked; FormatPrintf/FormatArg are inline_ok).  Arm selection is carried by the COMPARED FetchString
   strref (0x21DB vs 0x21DA), the op== fslot token (waiver 1) and the
   DisplayText arg tuple.
5. g_pBaldurChitin planted identically (exe ds:0x8CF6DC, ours map
   ?g_pBaldurChitin@@3PAVCBaldurChitin@@A) -- exe computes its
   CTlkTable / CBaldurMessage receivers off the global
   (`+0x1cc8` / `+0x4888`), ours scripts the getter stubs to return the
   same two offsets of the same bcblk -- so the SetToken and
   DisplayText receivers compare EQUAL as raw tokens.  DisplayText's
   sText argument (exe `lea eax,[esp+0x48]` 0x4a4eb6, ours
   `lea ecx,[ebp-0x10]`) is a per-side stack slot and is MASKED; the
   name argument is the shared nameslot token returned by the GetName
   stub and is compared (the caller pushes GetName's CString& straight
   through on both sides, no deref).  exe 0x71F760 IS
   CGameSprite::GetName -- 0 stack args, plain `ret` (0x71f799), called
   thiscall with ecx = the sprite (0x4a4eac); the COLORREF and &sText
   slots pushed just before its call (0x4a4eb5/0x4a4eba) sit on the
   stack ACROSS it (VC6 arg-area reuse) and are DisplayText's args 2/3
   at the DisplayText call, swept by its `ret $0x1c` -- so the stub
   records [receiver] on both sides and the two borrowed slots are
   only ever observed as masked DisplayText args.
6. RANGE_COLORS no plant: both images' table heads are byte-identical
   (verified ours 0xC78550 vs exe 0x85E8D8, dwords
   007b7174/004f7da2/006abced/0041a0d3) -- both sides index their own
   live table with the same planted byte and push the same COLORREF,
   which the DisplayText stub compares raw.
7. "HIT_POINTS" literal byte-verified both sides (exe .data 0x8AA6CC vs
   ours .rdata 0xC52710) but never compared -- it feeds the inline_ok
   CString_Construct / literal ctor (waiver 1).  ours' "%d" format
   0xC45634 likewise (FormatPrintf is inline_ok).
8. SEH frames on both sides (exe scope table 0x812088; ours
   __ehhandler$?sub_4A4D80@... 0xbf62cd) with per-side frame layouts --
   frame normalization as 4AB370 waiver 7.  ours' /GS cookie check left
   unstubbed (4AB370 waiver 6 precedent: leaf, writes nothing, not in
   the compared stream).
9. Set coverage: nAmount {0, 1, 2, 3} x color {0, 1, 2, 3} = 16 sets.
   0 exercises the early return (both sides exit before constructing
   anything -- exe `jle 0x4a4edb` 0x4a4da2 sits ahead of the inlined
   sText default-init, ours `cmp edi,1; jl` ahead of the ctor -- so the
   compared stream is empty on both sides); 1 takes the strref 8667
   arm; 2 and 3 take the strref 8666 arm.  The 1<n<2 slot between the
   arms is dead for ints on both sides.
"""

import struct

# exe listing literals (0x4A4D80 listing, /tmp/t87nsb9w/x4A4D80.txt +
# the 0x4a4e0f-0x4a4ee0 continuation).
EXE_FETCH = 0x427B60    # CBaldurEngine::FetchString(uint) -> CString
EXE_SETTOKEN = 0x7FC1A5  # CTlkTable::SetToken(const CString&, const CString&)
EXE_DISPLAY = 0x43DF60   # CBaldurMessage::DisplayText(...) (ret 0x1c)
EXE_GETNAME = 0x71F760   # CGameSprite::GetName() -> const CString&
EXE_OPASSIGN = 0x7FCD07  # CString::operator=(const CString&)
EXE_CONSTRUCT = 0x7FCC88  # CString_Construct (VC6 runtime)
EXE_CTD = 0x7FCC1A       # CString_Destruct (VC6 runtime)
EXE_ITOA = 0x7F7A60      # _itoa(int, char*, int)
EXE_TRAILING = 0x7FCD57  # trailing op== slot after SetToken
EXE_GPBC = 0x8CF6DC      # ds g_pBaldurChitin

# fixture constants (fixed strings per the G8-TEXT spec; the id is an
# arbitrary non-zero CGameObject id, the color byte 0..3 per waiver 3).
ID_FIX = 0x51AB

CASE = {
    'name': 'CGameEffect::sub_4A4D80',
    'short': 'damage popup: "HIT_POINTS" SetToken + amount strref '
             '(8667 at one, else 8666) into sText, then DisplayText(name, '
             'sText, RANGE_COLORS[color], 0xBED7D7, -1, id, id); '
             'thiscall (CGameSprite*, int)',
    'exe': 0x4A4D80,
    'ours': ('map',
             '?sub_4A4D80@CGameEffect@@QAEXPAVCGameSprite@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'fetch': EXE_FETCH,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'settoken': EXE_SETTOKEN,
        'settoken_ours': ('map', '?SetToken@CTlkTable@@QAEXABVCString@@0@Z'),
        'display': EXE_DISPLAY,
        'display_ours': ('map',
                         '?DisplayText@CBaldurMessage@@'
                         'QAEHABVCString@@0IIHHH@Z'),
        'getname': EXE_GETNAME,
        'getname_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'opassign': EXE_OPASSIGN,
        'opassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctd': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'gpbc': EXE_GPBC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # one-sided entries: ours-only getters + CString/CRT lowering
        # (waivers 1/2), exe-only VC6 runtime (waiver 1).  Registered
        # only on the side that owns them.
        'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
        'gstats_ours': ('map',
                        '?GetBaseStats@CGameSprite@@'
                        'QAEPAVCCreatureFileHeader@@XZ'),
        'gtlk_ours': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'gbmsg_ours': ('map',
                       '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'cdef_ours': ('map', '??0CString@@QAE@XZ'),
        'clit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'formatarg_ours': ('map',
                           '??$FormatArg@AAH@detail@compat@@YA?A_PAAH@Z'),
        'formatprintf_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'construct': EXE_CONSTRUCT,
        'itoa': EXE_ITOA,
        'trailing': EXE_TRAILING,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct

    import machine as mmod
    from machine import Machine, blk_alloc

    # same blk_alloc sequence on both sides -> identical block addresses
    # (c50d660 pattern)
    mmod.BLK_PTR[0] = mmod.BLK_LO
    dummy = blk_alloc(0x40)
    sprite = blk_alloc(0x5D0)   # exe reads +0x5C (id) and +0x5CA (color)
    statsblk = blk_alloc(0x10)  # ours GetBaseStats() stand-in
    bcblk = blk_alloc(4)        # g_pBaldurChitin token
    amountblk = blk_alloc(4)
    fslot = blk_alloc(8)        # FetchString's CString temp
    chars = blk_alloc(16)
    nameslot = blk_alloc(8)     # GetName()'s CString& stand-in

    m = Machine(side, pe, addrs[side], 'thiscall', dummy, 0x40,
                [('pSprite', sprite, 4, 'ref'),
                 ('nAmount', amountblk, 4, 'val')])
    m.set_arg('nAmount', 0, struct.pack('<i', inp['amount']))

    # name color byte (waivers 2/3): per-side offset, direct plant --
    # observable only through the compared DisplayText COLORREF.
    if side == 'ours':
        from pathlib import Path

        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        colors = layout.our_offsets(pdb, 'CCreatureFileHeader')['m_colors']
        assert colors[0] == 0x24
        color_off = colors[0] + 2   # src reads m_colors[2]
        m.uc.mem_write(statsblk + color_off, bytes([inp['color']]))
    else:
        m.uc.mem_write(sprite + 0x5CA, bytes([inp['color']]))
    # exe-inline GetId (waiver 2): exe reads the id off the sprite.
    if side == 'orig':
        m.uc.mem_write(sprite + 0x5C, struct.pack('<I', ID_FIX))

    # g_pBaldurChitin (waiver 5): same token both sides; exe computes
    # TlkTable/BaldurMessage receivers off it, ours scripts the getters.
    m.uc.mem_write(addrs['gpbc' if side == 'orig' else 'gpbc_ours'],
                   struct.pack('<I', bcblk))

    # FetchString's fixed return (c5EFCC0 waiver-3 shape): slot dword =
    # chars pointer, chars identical bytes both sides; the caller derefs
    # [eax] for the LPCTSTR.
    m.uc.mem_write(fslot, struct.pack('<I', chars))
    m.uc.mem_write(chars, b'Damage\0')

    amap = lambda key: addrs[key if side == 'orig' else key + '_ours']
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': amap('fetch'),
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, None],
                'default': {'ret': fslot}})
    # exe SetToken 0x7FC1A5 rets $0x4 (0x7fc204): VC6 chained cleanup --
    # the second pushed CString& stays on the stack and is swept by the
    # immediately-following trailing slot's own `ret $0x4` (0x7fcd57's
    # epilogue, reached via `mov ecx,eax; call` 0x4a4e08-0x4a4e0a), so
    # the caller's ESP is restored only after BOTH calls; ours pops both
    # args normally (`ret $0x8`, listing 0x7e9105).  pop is per side.
    m.add_stub({'name': 'CTlkTable::SetToken', 'kind': 'code',
                'addr': amap('settoken'),
                'conv': 'thiscall', 'nargs': 2,
                'pop': 4 if side == 'orig' else 8,
                'arg_masks': [None, 0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::DisplayText', 'kind': 'code',
                'addr': amap('display'),
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [None, None, 0, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetName', 'kind': 'code',
                'addr': amap('getname'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': nameslot}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': amap('opassign'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': amap('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        # ours-only getters + CString/CRT lowering (waivers 1/2):
        # inline_ok, the exe reads the same values inline.
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': amap('getid'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': ID_FIX}})
        m.add_stub({'name': 'CGameSprite::GetBaseStats', 'kind': 'code',
                    'addr': amap('gstats'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': statsblk}})
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': amap('gtlk'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': bcblk + 0x1CC8}})
        m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage',
                    'kind': 'code', 'addr': amap('gbmsg'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': bcblk + 0x4888}})
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': amap('cdef'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'CString::CString(LPCSTR)', 'kind': 'code',
                    'addr': amap('clit'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'inline_ok': True})
        m.add_stub({'name': 'compat::detail::FormatArg<int&>',
                    'kind': 'code', 'addr': amap('formatarg'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'CString::FormatPrintf', 'kind': 'code',
                    'addr': amap('formatprintf'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [0, 0, 0], 'inline_ok': True})
    else:
        # exe-only VC6 runtime (waiver 1).
        m.add_stub({'name': 'CString_Construct', 'kind': 'code',
                    'addr': amap('construct'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'inline_ok': True,
                    'ret': 'ecx'})
        m.add_stub({'name': '_itoa', 'kind': 'code',
                    'addr': amap('itoa'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None, 0, None], 'inline_ok': True})
        m.add_stub({'name': 'CString_trailing_op_slot', 'kind': 'code',
                    'addr': amap('trailing'),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0], 'inline_ok': True})
    return m


# waiver 9: amount {0 early return, 1 -> strref 8667, 2/3 -> strref
# 8666} x name color byte {0..3}; the 1<n<2 slot is dead for ints.
SETS = {}
for _amount in (0, 1, 2, 3):
    for _color in (0, 1, 2, 3):
        SETS['a%d-c%d' % (_amount, _color)] = dict(amount=_amount,
                                                   color=_color)
