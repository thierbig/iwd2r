# Emu differential case: CProjectorSubtitles::Render (0x43F9B0)
#
# Exe flow (decode at 0x43F9B0-0x43FCFF):
#   - 0x43F9CB guard: [m_sText-8] (CString length header) jle -> epilogue.
#   - font chain: [0x8CF6DC] -> +0x1C5C (m_pEngineProjector) -> +0x14A (cFont),
#     reloaded before every font call.
#   - 0x43FA12 CopyRect import [0x8474D8] copies rcRect -> rcClip (live);
#     0x43FA1A second call's destination (local 0x40) never read - dead.
#   - nMaxWidth = [ebx+0x1C] - [ebx+0x14] (rcRect right - left).
#   - GetStringLength(m_sText, 1) 0x792D40 (thiscall, ret in eax).
#   - sBuilding default = INLINE store of exe empty singleton [0x8C1758]
#     (0x43FA4F); sText(m_sText) copy ctor 0x7FC98F at 0x43FA6B ALWAYS.
#   - if width <= ret: rest-fits arm (asLines[0] = sText via op=(CString)
#     0x7FCD07, nLineCount = 1).
#   - else wrap loop, nLine ebp 0..3, inner scan esi: op+=(char) 0x7FCFD1 per
#     char, GetStringLength on the building string each prefix; overflow
#     (jge width) -> inline walk-back byte compare vs 0x20 (dec esi / jns),
#     nIndex < 0 -> line DROPPED (no Left/Right, sBuilding untouched);
#     else Left 0x7FAA72 -> op= asLines[nLine] -> temp dtor, Right 0x7FA9F6
#     -> op= sText -> temp dtor, sBuilding = "" via op=(LPCSTR) 0x7FCD57 with
#     the "" literal 0x8C5CF8; rest-fits -> op= asLines[nLine], nLineCount++,
#     ebp = 4 force exit.  nLineCount <= 0 -> epilogue.
#   - render: y advances by GetFontHeight 0x793050; exe calls it once before
#     the branch plus TWICE per rendered band (0x43FC83 dead - eax
#     overwritten 0x43FC88 - and 0x43FC9B live); ours calls it once plus
#     once per band.  fits arm: centering (maxw - w)/2 via cdq/sub/sar,
#     SetColor 0x7930F0 (push 0,0,m_rgbColor), TextOut 0x793720
#     (push 8, &rcClip, y, x, &m_sText).  multi-line arm: x = 0, per band
#     SetColor + TextOut(pLine, 0, y, &rcClip, 8).
#   - exe dtors sText/sBuilding 0x7FCC1A at 0x43FCAB AFTER rendering; ours
#     destroys both BEFORE rendering (0x493EC5/0x493ED4).  ours resets
#     sBuilding = "" with our own "" literal 0xC494EB.
#
# Ours (0x493D60): same guard, same chain via g_pBaldurChitin at [0xECC284],
# rcClip copied inline (movups, no CopyRect), sBuilding default ctor CALLED
# (0x493E50), sText copy ctor inside the wrap arm only (0x493E45).
#
# SUPPRESSIONS (inline_ok, both sides still execute):
#   - GetFontHeight: exe 1 + 2/band (first dead) vs ours 1 + 1/band; ret
#     drives the y-advance identically.  Compared-arg verdict unchanged.
#   - CopyRect (exe IAT -> nop-pad hook 0x43FCFC, planted): exe 2 calls (2nd
#     dead) vs ours inline movups.  The stub performs the real 16-byte
#     rcRect -> rcClip copy (copy_n, c4765c0 idiom) so the exe's centering
#     and TextOut rect read the same values ours' inline copy produces;
#     only the call record is suppressed.
#   - CString copy ctor: exe unconditional vs ours wrap-arm-only; init_cstr
#     points the object at the planted m_sText buffer so [ptr-8] length
#     reads run for real on both sides.
#   - CString dtor: different interleaving (pre-render vs post-render);
#     all CString objects live in stack frames -> no state signal.
#   - ours default ctor (side-conditional stub): exe inline singleton store;
#     init_cstr gives sBuilding the same planted buffer both sides.
#
# RECEIVER/SOURCE masking: CString receivers and copy sources are frame
# locals at per-side offsets (exe [esp+0x1c]/[esp+0x24]/[esp+0x28], ours
# [ebp-0x4c]/[ebp-0x30]/[ebp-0x48]); arg_masks 0 them.  op=(LPCSTR) derefs
# the "" literal (per-image .rdata) into a 'cstr:' token via arg_cstr.
#
# STRING PLUMBING ARTIFACT (symmetric, documented): += / Left / Right / op=
# stubs do not mutate; both sides read the same case-planted m_sText bytes.
# So op+=(char) sees the full text each band (a real run would see the
# prefix/suffix), band 1+ scan a stale length header, and the walk-back
# byte compares run over the full buffer.  All of that is identical on both
# sides - the branch decisions (overflow index, drop, rest-fits, y
# advance, x centering) and every compared call arg still exercise the real
# control flow.  The sText/sBuilding/Op stack writes drop from the state
# comparison (stack region); no non-stack image stores happen -> vptr_norm
# off.
#
# FLIP: GetStringLength rets (48 vs 320/512) drive bFits through the real
# jge; 'empty' drives the GetLength guard.  'wrap4' drives the four-band
# render loop end (asLines[0..3] TextOut y 16/32/48/64 - the deepest band
# arm); 'negwidth' pins the compare sign: w = -1 with ret 48 takes the
# SIGNED jge (bFits FALSE), every prefix then overflows the signed jg and
# all four bands DROP (zero SetColor/TextOut) - a side reading the width
# unsigned would take the fits arm and render one band.

CASE = {
    'name': 'CProjectorSubtitles::Render',
    'short': 'Render',
    'exe': 0x43F9B0,
    'ours': ('map', '?Render@CProjectorSubtitles@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectorSubtitles',
    'this_size': 0x24,  # exe: operator new(0x24) at 0x43ED4B (EngineActivated)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': False,  # not polymorphic: this+0 is m_sText, no vtable
    'image': [],
    'extra': {
        'gsl': 0x792D40,
        'gsl_ours': ('map', '?GetStringLength@CVidFont@@QAEHABVCString@@E@Z'),
        'gfh': 0x793050,
        'gfh_ours': ('map', '?GetFontHeight@CVidFont@@QAEFE@Z'),
        'sc': 0x7930F0,
        'sc_ours': ('map', '?SetColor@CVidFont@@QAEXIIH@Z'),
        'to': 0x793720,
        'to_ours': ('map', '?TextOut@CVidFont@@QAEHABVCString@@HHABVCRect@@H@Z'),
        'opac': 0x7FCFD1,
        'opac_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'left': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'right': 0x7FA9F6,
        'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'cto': 0x7FCD07,
        'cto_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctostr': 0x7FCD57,
        'ctostr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ccopy': 0x7FC98F,
        'ccopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto0_ours': ('map', '??0CString@@QAE@XZ'),
        'cr': 0x43FCFC,  # exe-only CopyRect hook site (nop pad)
        'iat_cr': 0x8474D8,  # exe CopyRect IAT cell
        'empty_cell': 0x8C1758,  # exe CString empty singleton
        'gchb': 0x8CF6DC,
        'gchb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
}

# fits: width 320 > ret 48 -> single TextOut(&m_sText, x=(320-48)/2, 16,
# rcClip, 8).
SETS = {
    'fits': {'text': b'Hello', 'w': 320, 'color': 0x40C080, 'fh': 16,
             'gsl': [48]},
    # boundary: ret == width -> wrap taken (jge), prefix scan never
    # overflows -> rest-fits band 0 -> multi-line arm, x = 0, y = 16.
    'boundary': {'text': b'abcdef', 'w': 320, 'color': 0x40C080, 'fh': 16,
                 'gsl': [320, 1, 2, 3, 4, 5, 6]},
    # two bands: band 0 overflows at prefix 7, walk-back finds the space at
    # index 3 -> Left(3) / Right(5); band 1 rest-fits; nLineCount = 2,
    # TextOut y = 16 then 32.
    'wrap2': {'text': b'abc defgh', 'w': 320, 'color': 0x40C080, 'fh': 16,
              'gsl': [512, 1, 2, 3, 4, 5, 6, 400,
                      1, 2, 3, 4, 5, 6, 7, 8, 9]},
    # no space anywhere: all four bands drop (nIndex walks to -1) ->
    # nLineCount = 0 -> NO SetColor/TextOut at all.
    'drop': {'text': b'abcdefgh', 'w': 320, 'color': 0x40C080, 'fh': 16,
             'gsl': [512] + [1, 2, 3, 4, 5, 6, 7, 400] * 4},
    # four bands: bands 0-2 overflow and split at the spaces at 3/9/18
    # (esi=7/10/19 walk straight onto the space), band 3 rest-fits at
    # esi=25 -> nLineCount = 4 -> four SetColor + four TextOut bands
    # (asLines[0..3] slot addressing, y 16/32/48/64 via GetFontHeight).
    'wrap4': {'text': b'abc defgh ijklmnop qrstuv', 'w': 320,
              'color': 0x40C080, 'fh': 16,
              'gsl': [512]
                      + [1, 2, 3, 4, 5, 6, 400]
                      + [1, 2, 3, 4, 5, 6, 7, 8, 9, 400]
                      + list(range(1, 19)) + [400]
                      + list(range(1, 26))},
    # negative clip width: the bFits compare is the SIGNED jge at
    # 0x43fa28 (cmp ebp,edi = GetStringLength ret vs width; bFits TRUE
    # only when len < width, then jne 0x43fa7b skips the band loop).
    # At w=-1 ret 48 the jge is taken -> bFits FALSE -> the wrap loop
    # at 0x43fa83 runs, every prefix length (exhausted rets -> 0)
    # overflows the signed jg (0 > -1), the walk-back dec esi/jns
    # finds no space in 'Hello', all four bands DROP, nLineCount = 0,
    # no SetColor/TextOut.  A side whose compare treats the width as
    # unsigned (48 < 0xFFFFFFFF -> fits arm) would render one band and
    # DIFF on call counts.  Decides the compare sign.
    'negwidth': {'text': b'Hello', 'w': -1, 'color': 0x40C080, 'fh': 16,
                 'gsl': [48]},
    # empty text: GetLength guard early-out, zero calls.
    'empty': {'text': b'', 'w': 320, 'color': 0x40C080, 'fh': 16,
              'gsl': []},
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from struct import pack

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    st = blk_alloc(0x40)  # m_sText buffer: [st]=len, [st+4]=-1, chars st+8
    sb = blk_alloc(0x40)  # sBuilding buffer (walk-back reads these bytes)
    proj = blk_alloc(0x200)
    fnt = blk_alloc(0x10)

    eproj = 0x1C5C  # exe fact: CBaldurChitin::m_pEngineProjector
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        eproj = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineProjector'][0]
    FONT = 0x14A  # CVidFont* slot, pinned both sides (header static_asserts)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.uc.mem_write(this + 0, pack('<I', st + 8))       # m_sText.m_pchData
    m.uc.mem_write(this + 0x10, pack('<I', inp['color']))  # m_rgbColor
    for off, v in ((0x14, 0), (0x18, 0), (0x1C, inp['w']), (0x20, 64)):
        m.uc.mem_write(this + off, pack('<i', v))      # rcRect (pinned +0x14)

    for buf in (st, sb):
        m.uc.mem_write(buf, pack('<ii', len(inp['text']), -1))
        m.uc.mem_write(buf + 8, inp['text'] + b'\0')

    # font chain: g_pBaldurChitin -> m_pEngineProjector (self-ref; only the
    # font slot at +0x14A is dereferenced) -> cFont
    m.uc.mem_write(a('gchb'), pack('<I', proj))
    m.uc.mem_write(proj + eproj, pack('<I', proj))
    m.uc.mem_write(proj + FONT, pack('<I', fnt))

    # exe-only plants: sBuilding's inline init reads the empty singleton;
    # the CopyRect IAT cell must reach our nop-pad hook.
    if side == 'orig':
        m.uc.mem_write(a('empty_cell'), pack('<I', sb + 8))
        m.uc.mem_write(a('iat_cr'), pack('<I', a('cr')))

    # GetStringLength drives the branch (scripted rets per set); keep nIndex
    # masks off so the recorded width arg proves the compare.
    m.add_stub({'name': 'CVidFont::GetStringLength', 'kind': 'code',
                'addr': a('gsl'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, None], 'rets': list(inp['gsl'])})
    m.add_stub({'name': 'CVidFont::GetFontHeight', 'kind': 'code',
                'addr': a('gfh'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': inp['fh']}})
    m.add_stub({'name': 'CVidFont::SetColor', 'kind': 'code',
                'addr': a('sc'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None], 'default': {'ret': 0}})
    # keep x/y/slot8 unmasked: they prove the fits centering vs multi-line 0
    # and the per-band y advance.
    m.add_stub({'name': 'CVidFont::TextOut', 'kind': 'code',
                'addr': a('to'), 'conv': 'thiscall', 'nargs': 5, 'pop': 20,
                'arg_masks': [0, 0, None, None, 0, None],
                'default': {'ret': 0}})
    # the char operand is the wrap-scan signal (recorded per call)
    m.add_stub({'name': 'CString::operator+=(char)', 'kind': 'code',
                'addr': a('opac'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::Left', 'kind': 'code',
                'addr': a('left'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::Right', 'kind': 'code',
                'addr': a('right'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('cto'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    # "" literal lives in each image's own .rdata: deref to bytes
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('ctostr'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_cstr': [None, True], 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ccopy'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'inline_ok': True,
                'action': 'init_cstr', 'val': st + 8})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['cto0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': 'init_cstr',
                    'val': sb + 8})
    if side == 'orig':
        m.add_stub({'name': 'user32!CopyRect', 'kind': 'code',
                    'addr': a('cr'), 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'arg_masks': [0, 0], 'inline_ok': True,
                    'action': 'copy_n', 'n': 16})

    return m
