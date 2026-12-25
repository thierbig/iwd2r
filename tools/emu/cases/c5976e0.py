"""0x5976E0 CInfCursor::SetToolTip(const STRREF&, CUIControlBase*, const CString&).

Exe decode (0x5976E0..0x597733, thiscall, ret 0xC; esi=this, edi=arg1
toolTipRef ref, ebx=arg3 sExtraText ref):
  0x5976EB  cmp dword [edi], -1 ; jne 0x597706      -- toolTipRef != -1
  -- -1 arm: 0x5976F2 mov eax,[ebx] (sExtraText data ptr); push 0x8C5CF8
     (exe's empty-CString data literal); cdecl call 0x7E7A54 (string
     compare); test eax; je 0x597730 -> skip everything when equal
  -- body (0x597706): push ebx/edi, lea ecx,[esi+0x396] (m_vcToolTip),
     call 0x598940 CInfToolTip::SetTextRef(toolTipRef, sExtraText)
     (stdcall pop 8); mov eax,[esp+0x14] (arg2 pControl);
     mov [esi+0xA02],eax (field_A02); mov ecx,[0x8CF6DC]
     (g_pBaldurChitin); mov edx,[ecx+0x1C54] (GetObjectGame inlined);
     mov byte [edx+0x1BA1],0x65 (SetTempCursor(101) inlined); ret 0xC.

Ours (src/CInfCursor.cpp:245) compiles to the same shape at 0x62AAE0:
compare via thunk 0x4171BB -> 0x900FA0 with ours' empty-literal 0xC494EB;
SetTextRef via thunk 0x41C738 -> 0x62A1A0; field_A02 store at [ebx+0xA02];
then call GetObjectGame (0x40C8C9 -> 0x48D420, body `mov eax,[ecx+0x1C54];
ret` -- same offset the exe inlines) and SetTempCursor (0x40C1BC ->
0x649190, body `mov byte [ecx+0x1BA1],al; ret 4` -- the same byte store the
exe inlines).  The out-of-line callables execute in-emulation and produce
the same kept writes, so only the compare and SetTextRef are stubbed.

Fixture: g_pBaldurChitin seeded as an image .data write (exe literal
0x8CF6DC / ours map symbol); chitin/game blobs from blk_alloc; ours-side
member offsets read live via layout.our_offsets (CInfCursor m_vcToolTip,
pinned 0x396 by static_assert); the compare stub's second arg (each image's
own empty-string literal) is masked, the data-marker arg and the ret are
compared, and the ret is scripted per set to drive the -1 arm's branch.
"""

from pathlib import Path

CASE = {
    'name': 'CInfCursor::SetToolTip',
    'short': 'cinfcursor-settooltip',
    'exe': 0x5976E0,
    'ours': '?SetToolTip@CInfCursor@@QAEXABIPAVCUIControlBase@@ABVCString@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA08,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'settextref_orig': 0x598940,
        'settextref_ours': ('map', '?SetTextRef@CInfToolTip@@QAEXABIABVCString@@@Z'),
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
    },
}

# exe-frozen constants (iwd2.exe image)
EXE_G_PBALDURCHITIN = 0x8CF6DC
EXE_CHITIN_GAME = 0x1C54        # CChitin::pActiveGame slot (inlined GetObjectGame)
EXE_GAME_TEMPCURSOR = 0x1BA1    # inlined SetTempCursor(101) byte store
EXE_CURSOR_TOOLTIP = 0x396      # m_vcToolTip offset
EXE_CURSOR_A02 = 0xA02          # field_A02 offset
EMPTY_DATA = 0x0BADF00D         # sExtraText CString data marker, both sides


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    a_ref = blk_alloc(4)           # const STRREF& toolTipRef
    a_ctl = blk_alloc(4)           # pControl (by value)
    a_str = blk_alloc(8)           # const CString& sExtraText
    chitin = blk_alloc(0x1C60)     # spans +0x1C54
    game = blk_alloc(0x1C00)       # spans +0x1BA1

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('toolTipRef', a_ref, 4, 'ref'),
                 ('pControl', a_ctl, 4, 'val'),
                 ('sExtraText', a_str, 8, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tooltip_off = layout.our_offsets(pdb, 'CInfCursor')['m_vcToolTip'][0]
        a02_off = layout.our_offsets(pdb, 'CInfCursor')['field_A02'][0]
        gchitin = addrs['gchitin_ours']
        settextref = addrs['settextref_ours']
        cmp_fn = addrs['cmp_ours']
    else:
        tooltip_off = EXE_CURSOR_TOOLTIP
        a02_off = EXE_CURSOR_A02
        gchitin = addrs['gchitin_orig']
        settextref = addrs['settextref_orig']
        cmp_fn = addrs['cmp_orig']

    # args / seeds
    m.uc.mem_write(a_ref, (inp['strref'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    m.uc.mem_write(a_ctl, (inp['ctl'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    m.uc.mem_write(a_str, EMPTY_DATA.to_bytes(4, 'little') + b'\x00' * 4)
    m.uc.mem_write(gchitin, chitin.to_bytes(4, 'little'))
    m.uc.mem_write(chitin + EXE_CHITIN_GAME, game.to_bytes(4, 'little'))

    # compare stub: cdecl, caller pops (add esp,8 both sides).  arg order
    # both sides: (sExtraText data marker, own-image empty literal) -- the
    # literal differs per image (exe 0x8C5CF8 / ours 0xC494EB), so mask it.
    # cdecl lanes have no receiver slot: index 0 is the first stack arg.
    cmp_spec = {'name': 'CStringNotEmpty', 'kind': 'code',
                'addr': cmp_fn, 'conv': 'cdecl',
                'nargs': 2, 'pop': 0,
                'arg_masks': [None, 0],
                'default': {'ret': 0}}
    if inp['cmp'] is not None:
        cmp_spec['rets'] = [inp['cmp']]
    m.add_stub(cmp_spec)

    # CInfToolTip::SetTextRef stub: receiver this+tooltip_off (equal both
    # sides), toolTipRef ref, sExtraText ref -- all compared.
    m.add_stub({'name': 'CInfToolTipSetTextRef', 'kind': 'code',
                'addr': settextref, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    return m


def _s(**kw):
    d = {'strref': 0x2A, 'ctl': 0xBEEF0001, 'cmp': None}
    d.update(kw)
    return d


SETS = {
    's-ref-set': _s(),
    's-empty-skip': _s(strref=-1, cmp=0),
    's-extra-enter': _s(strref=-1, cmp=1),
    's-ctl-marker2': _s(ctl=0xBEEF0002),
}
