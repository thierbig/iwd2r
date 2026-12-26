"""0x7AE320 CVidCell::AddResPaletteAffect(nAffectType, rgbAffectColor,
pulsePeriod) -- lazy per-range palette-affect slots (ours
src/CVidCell.cpp:586, evidence docs/evidence/7AE320.md).  void, ret 0xc.

Shape, verified instruction-by-instruction on both listings (exe
0x7ae320..0x7ae3da + jump table 0x7ae3e0, ours 0x81cb50..0x81cbec +
table 0x81cbf4): both sides

  v = nAffectType & 0xffff  (exe `mov eax,[esp+4]; and eax,0xffff`
       0x7ae320-0x7ae325; ours `movzx eax, word ptr [ebp+8]`
       0x7ae? -> 0x81cb53 -- the same truncation)
  switch v, ja default, `jmp [v*4 + table]` (exe table 0x7ae3e0:
       [0]=0x7ae33c [1]=[3]=0x7ae398 [2]=0x7ae364; ours table
       0x81cbf4: [0]=0x81cb66 [1]=[3]=0x81cb8a [2]=0x81cbae)
  case body x3, SAME shape, differing only in the slot pair:
       tint   pRangeTints[0]  this+0x38, period byte this+0x54
              (exe 0x7ae33c-0x7ae361; ours 0x81cb66-0x81cb87)
       add    pRangeAdds[0]   this+0x5c, period byte this+0x78
              (exe 0x7ae398-0x7ae3bd; ours 0x81cb8a-0x81cbab)
       light  pRangeLights[0] this+0x80, period byte this+0x9c
              (exe 0x7ae364-0x7ae395; ours 0x81cbae-0x81cbd8)
       body: if *slot == NULL: *slot = operator new(4)
             (exe `push 4; call 0x7fc95b` scalar operator new,
             cdecl pop 4; ours push 4; ILT 0x408652 ->
             ??2@YAPAXI@Z); then *slot = rgbAffectColor;
             period-byte = pulsePeriod; pop esi; ret 0xc
  default (exe 0x7ae3c0-0x7ae3da, ours 0x81cbdb-0x81cbf1):
       CUtil::UtilAssert(line, file, expr, NULL) -- exe pushes
       0x6a8/0x8bac90/0x8a636c/0 (VC6 ChVidImage.cpp line 1704), ours
       0x266/0xc7cac4/0xc49c60/0 (line 614, its own file).  MECHANISM
       asymmetry, not semantic: ours' compiler treats UtilAssert as
       noreturn (no epilogue after the call -- control never reaches
       the jump-table bytes), the exe emits `add esp,0x10; pop esi;
       ret 0xc` after it.  Stubbed noreturn on BOTH sides (c427ac0
       tripwire rule): the run halts at the call before either
       epilogue, so only the arg lanes are compared.

Slots live at CVidImage::m_paletteAffects (CVIDIMG_PALETTEAFFECT,
CVidPalette.h) -- exe listing literals 0x38/0x54/0x5c/0x78/0x80/0x9c;
ours resolved LIVE from the build PDB off the COMPLETE OBJECT
CVidCell (nested_offset('CVidCell', ('m_paletteAffects',
'pRangeTints')) = 0x38 etc.) and asserted equal -- note the bare
CVidImage record resolves the same members 4 bytes lower (0x34...),
the CVidCell view is the one that matches the compiled code.  No
ours-side offset literals (task rule).

Stub plan:
  operator new -- RECORDED paired, cdecl nargs 1 pop 4, default ret =
  the shared 4-byte slot blob; its presence/absence in the call
  stream IS the lazy-alloc branch observable (a set that pre-plants a
  non-NULL slot must record NO call).
  CUtil::UtilAssert -- RECORDED paired, noreturn: nLine/file lanes
  masked (both sides carry their own line/file), pExpr compared by
  content via arg_cstr (both "FALSE"), 4th arg NULL both sides.
  No /GS cookie on either body (no secure-frame prologue), no other
  calls on either side.

Expected verdict EQUAL on every non-assert set: the only state writes
are this+slot-ptr, the slot blob content, and the period byte --
identical values and addresses both sides.  The noreturn set compares
the terminated UtilAssert record.
"""

import struct
from pathlib import Path

EXE_NEW = 0x7FC95B          # scalar operator new (??2@YAPAXI@Z)
EXE_UA = 0x780C00           # CUtil::UtilAssert (noreturn tripwire)
EXE_OFF_TINT_PTR = 0x38     # m_paletteAffects.pRangeTints[0]
EXE_OFF_TINT_PER = 0x54     # m_paletteAffects.aRangeTintPeriods[0]
EXE_OFF_ADD_PTR = 0x5C      # m_paletteAffects.pRangeAdds[0]
EXE_OFF_ADD_PER = 0x78      # m_paletteAffects.aRangeAddPeriods[0]
EXE_OFF_LIGHT_PTR = 0x80    # m_paletteAffects.pRangeLights[0]
EXE_OFF_LIGHT_PER = 0x9C    # m_paletteAffects.aRangeLightPeriods[0]

CASE = {
    'name': 'CVidCell::AddResPaletteAffect',
    'short': 'lazy-allocate the palette-affect slot selected by '
             'nAffectType (0 tint / 1,3 add / 2 light), store the '
             'COLORREF and pulse period; other values assert',
    'exe': 0x7AE320,
    'ours': ('map', '?AddResPaletteAffect@CVidCell@@QAEXGIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ua_orig': EXE_UA,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

SETS = {
    'tint-alloc':  dict(at=0, color=0x12345678, per=7),
    'add-alloc':   dict(at=1, color=0x9ABCDEF0, per=11),
    'light-alloc': dict(at=2, color=0x13572468, per=3),
    # case 3 shares the add slot body (table [3] = [1])
    'case3-add':   dict(at=3, color=0x9ABCDEF0, per=5),
    # slot pre-planted non-NULL -> NO operator new in the stream,
    # stores still overwrite color + period
    'reuse-tint':  dict(at=0, color=0x12345678, per=1, pre=True),
    # the USHORT truncation: 0x10002 must land in the light case
    'trunc-word':  dict(at=0x10002, color=0x13572468, per=9),
    # default arm: UtilAssert noreturn tripwire on both sides
    'default-assert': dict(at=4, color=0, per=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack

    if side == 'orig':
        offs = (EXE_OFF_TINT_PTR, EXE_OFF_TINT_PER, EXE_OFF_ADD_PTR,
                EXE_OFF_ADD_PER, EXE_OFF_LIGHT_PTR, EXE_OFF_LIGHT_PER)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        nest = lambda p: layout.nested_offset(pdb, 'CVidCell',
                                              ('m_paletteAffects', p))
        offs = (nest('pRangeTints'), nest('aRangeTintPeriods'),
                nest('pRangeAdds'), nest('aRangeAddPeriods'),
                nest('pRangeLights'), nest('aRangeLightPeriods'))
        assert offs == (EXE_OFF_TINT_PTR, EXE_OFF_TINT_PER,
                        EXE_OFF_ADD_PTR, EXE_OFF_ADD_PER,
                        EXE_OFF_LIGHT_PTR, EXE_OFF_LIGHT_PER), offs
    tint_ptr, tint_per, add_ptr, add_per, light_ptr, light_per = offs

    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    slot = blk_alloc(4)                    # the operator new(4) target
    at = blk_alloc(4)
    col = blk_alloc(4)
    per = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nAffectType', at, 4, 'val'),
                 ('rgbAffectColor', col, 4, 'val'),
                 ('pulsePeriod', per, 4, 'val')])
    m.set_arg('nAffectType', 0, pack('<I', inp['at']))
    m.set_arg('rgbAffectColor', 0, pack('<I', inp['color']))
    m.set_arg('pulsePeriod', 0, pack('<I', inp['per']))

    # 'reuse-tint': the tint slot starts non-NULL -> alloc arm skipped
    if inp.get('pre'):
        m.uc.mem_write(this + tint_ptr, pack('<I', slot))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # THE alloc observable: same slot blob both sides -> the recorded
    # retval normalizes equal, and the final-state diff sees *slot =
    # rgbAffectColor land at the same address.  A reused slot records
    # NO call (a spurious alloc DIFFs the stream).  pop 0: the call
    # sites are cdecl (`add esp,4` at exe 0x7ae34a / ours after the
    # ILT call) -- a nonzero pop here double-cleans and the function's
    # final ret 0xc lands on the nAffectType stack slot.
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         default={'ret': slot})
    # default arm only (c427ac0 tripwire): line/file carry each side's
    # own constants -> masked; pExpr compared by content; noreturn
    # halts both machines at the call, before either epilogue
    stub('CUtil::UtilAssert', addrs['ua_' + side], 'cdecl', 4, 0,
         arg_masks=[0, 0, 0, 0],
         arg_cstr=[False, False, True, False],
         noreturn=True)
    return m
