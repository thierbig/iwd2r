"""0x5DAF30 CScreenCharacter::UpdateInformationPanel() -- fill popup 57
(the information panel): 6 TLK folder labels (FetchString 17088/23998/
36361/41403/41393/11983 -- 0x42c0/5dbe/8e09/a1bb/a1b1/2ecf @5daf79-b2) +
five empty labels (literal "" @5db0ec-f1, no FetchString), disable buttons
33..37 (ebx=21 jle 25 @5db150-6a), sub_5F8C90([this+1846]) / sub_5F91F0
([this+184A]) @5db166-83, then the tail is exe-INLINED UpdateScrollBar
(0x5F9410): g_pBaldurChitin->m_pEngineCharacter @5db1b0-b6, assert 19222,
AdjustScrollBar([g+1852], [g+184E], 11) @5db1d8-ea -- scrollbar args come
from the GLOBAL engine character, the sub_ calls' args from this.

UpdateLabel's exe call site pushes the CScreenCharacter receiver before the
(cdecl) varargs while our static-form build pushes only the 4 declared args;
the stub records 4 slots with all values masked (call COUNT/order still
pinned), while FetchString (strref), GetPanel(57), GetControl ids,
SetEnabled(FALSE), sub_5F8C90/sub_5F91F0 args and AdjustScrollBar args stay
fully compared.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
PCHAR = 0x1B000000

CASE = {
    'name': 'CScreenCharacter::UpdateInformationPanel',
    'short': 'ScreenChar::UpdateInformationPanel',
    'exe': 0x5DAF30,
    'ours': ('map', '?UpdateInformationPanel@CScreenCharacter@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x2200,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getpanel_orig': 0x4D4000,
        'getpanel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
        'fetch_orig': 0x427B60,
        'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
        'ulabel_orig': 0x427FE0,
        'ulabel_ours': ('map', '?UpdateLabel@CBaldurEngine@@SAXPAVCUIPanel@@IPBDZZ'),
        'getcontrol_orig': 0x4D2CA0,
        'getcontrol_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'seten_orig': 0x4D57C0,
        'seten_ours': ('map', '?SetEnabled@CUIControlButton@@QAEXH@Z'),
        'f8c90_orig': 0x5F8C90,
        'f8c90_ours': ('map', '?sub_5F8C90@CScreenCharacter@@QAEXH@Z'),
        'f91f0_orig': 0x5F91F0,
        'f91f0_ours': ('map', '?sub_5F91F0@CScreenCharacter@@QAEXH@Z'),
        'adjust_orig': 0x4E4C80,
        'adjust_ours': ('map', '?AdjustScrollBar@CUIControlScrollBar@@QAEXFFF@Z'),
        'ctd_orig': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2200)
    panel = blk_alloc(0x100)
    ctrl = blk_alloc(0x40)
    scroll = blk_alloc(0x40)
    fslot = blk_alloc(8)
    chars = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2200, [])
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_map(PCHAR, 0x3000)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_pchar_ptr = 0x1C60
        off_1846, off_184A, off_184E, off_1852 = 0x1846, 0x184A, 0x184E, 0x1852
    else:
        import layout
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        off_pchar_ptr = cb['m_pEngineCharacter'][0]
        so = layout.our_offsets(pdb, 'CScreenCharacter')
        off_1846 = so['field_1846'][0]
        off_184A = so['field_184A'][0]
        off_184E = so['field_184E'][0]
        off_1852 = so['field_1852'][0]

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_pchar_ptr, struct.pack('<I', PCHAR))
    vals = (inp['field_1846'], inp['field_184A'], inp['field_184E'],
            inp['field_1852'])
    for off, val in zip((off_1846, off_184A, off_184E, off_1852), vals):
        m.uc.mem_write(this + off, struct.pack('<i', val))
    # g_* keys override the fields on the GLOBAL engine character only
    # (g_pBaldurChitin->m_pEngineCharacter): the exe's inlined UpdateScrollBar
    # tail reads 1852/184E from there (@5db1b0-ea) while the sub_ calls read
    # this (@5db166-83); 'split-sources' plants different values to pin both
    # read sources.
    gkeys = ('g_1846', 'g_184A', 'g_184E', 'g_1852')
    gvals = tuple(inp.get(k, v) for k, v in zip(gkeys, vals))
    for off, val in zip((off_1846, off_184A, off_184E, off_1852), gvals):
        m.uc.mem_write(PCHAR + off, struct.pack('<i', val))

    m.uc.mem_write(chars, b'Label\0')
    m.uc.mem_write(fslot, struct.pack('<I', chars))

    m.add_stub({'name': 'CUIManager::GetPanel', 'kind': 'code',
                'addr': addrs['getpanel_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': panel}})
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, None],
                'default': {'ret': fslot}})
    m.add_stub({'name': 'CBaldurEngine::UpdateLabel', 'kind': 'code',
                'addr': addrs['ulabel_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'default': {'ret': 0}})
    ctrl_rets = [ctrl] * 5
    if inp.get('controls', 1):
        m.add_stub({'name': 'CUIPanel::GetControl', 'kind': 'code',
                    'addr': addrs['getcontrol_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFFFFFF],
                    'rets': ctrl_rets + [scroll], 'default': {'ret': scroll}})
    else:
        m.add_stub({'name': 'CUIPanel::GetControl', 'kind': 'code',
                    'addr': addrs['getcontrol_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFFFFFF],
                    'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlButton::SetEnabled', 'kind': 'code',
                'addr': addrs['seten_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::sub_5F8C90', 'kind': 'code',
                'addr': addrs['f8c90_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenCharacter::sub_5F91F0', 'kind': 'code',
                'addr': addrs['f91f0_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFFFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlScrollBar::AdjustScrollBar',
                'kind': 'code', 'addr': addrs['adjust_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFFFF, 0xFFFF, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    return m


SETS = {
    'normal': dict(**{'field_1846': 2, 'field_184A': 5, 'field_184E': 9,
                      'field_1852': 0}),
    'scroll-edges': dict(**{'field_1846': 0, 'field_184A': 0,
                            'field_184E': 40, 'field_1852': 7}),
    # this fields 2/5/9/0 vs global fields 8/13/21/34: sub_5F8C90 must see 2
    # and sub_5F91F0 must see 5 (this-read), AdjustScrollBar must see
    # (34, 21, 11) (global-read) -- a wrong source on either side DIFFs.
    'split-sources': dict(**{'field_1846': 2, 'field_184A': 5,
                             'field_184E': 9, 'field_1852': 0,
                             'g_1846': 8, 'g_184A': 13, 'g_184E': 21,
                             'g_1852': 34}),
    # NULL controls lane is deliberately absent: with GetControl ret 0 both
    # sides reach the pScrollBar assert (line 3775), but orig's assert path
    # runs CRT rand -> per-thread seed init whose kernel32 IAT imports
    # (TlsGetValue/GetCurrentThreadId @7edb15/23) are unbound in this fixture
    # -- orig runaways in a seed loop; fixture artifact, not behavior.
}
