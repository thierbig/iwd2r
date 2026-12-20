"""0x428130 CBaldurEngine::HighlightLabel(CUIPanel* pPanel, DWORD nID,
BOOL bCustomColor, COLORREF rgbForegroundColor) -- static cdecl both
sides (exe's this@+8 unread VC6 artifact dropped; ours S-mangled).

Differential contract, per the exe listing 0x428130-0x4281A0: the
compared call lanes are the UtilAssert 0x780C00 noreturn tripwire
('panel-null' fires "pPanel != NULL" at 0x428149 line 0x1076,
'label-null' fires "pLabel != NULL" at 0x428173 line 0x1078),
CUIPanel::GetControl 0x4D2CA0 (@0x428158, nID compared, receiver the
shared fake-panel constant), and exactly one CUIControlLabel::
SetForegroundColor 0x4E4780 (@0x42818A custom-color arm / @0x42819A
default-white arm with the 0xffffff constant).  No SEH frame, no
locals -- the panel/label pointers are constants and never
dereferenced, so the write-seq and final-state lanes carry the
contract together with the call lanes (c427fe0 precedent, same shape
minus the sound/format machinery).

Fixture: four cdecl value args (panel, nid, bcc, rgb); SETS drive the
bCustomColor branch (ok / white), each null tripwire, and the compared
rgb value.  All four sets must come out EQUAL.
"""

import struct

CASE = {
    'name': 'CBaldurEngine::HighlightLabel',
    'short': 'HighlightLabel',
    'exe': 0x428130,
    # ours is the static-cdecl recovery (S-mangling, no this)
    'ours': ('map', '?HighlightLabel@CBaldurEngine@@SAXPAVCUIPanel@@IHI@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gc': 0x4D2CA0,
        'gc_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'sfc': 0x4E4780,
        'sfc_ours': ('map',
                     '?SetForegroundColor@CUIControlLabel@@QAEXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO
    panel_cell = blk_alloc(4)
    nid = blk_alloc(4)
    bcc = blk_alloc(4)
    rgb = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'cdecl', 0, 0,
                [('panel', panel_cell, 4, 'val'),
                 ('nid', nid, 4, 'val'),
                 ('bcc', bcc, 4, 'val'),
                 ('rgb', rgb, 4, 'val')])
    w = m.uc.mem_write

    # fake panel/label constants -- never dereferenced, only recorded
    panel = 0 if inp.get('panel_null') else 0x62000000
    label = 0 if inp.get('label_null') else 0x62000000
    w(panel_cell, p('<I', panel))
    w(nid, p('<I', 3))
    w(bcc, p('<I', inp['bcc']))
    w(rgb, p('<I', inp['rgb']))

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # UtilAssert noreturn tripwire (c4c70e0 / c427fe0): nLine/file/
    # pText masked, pExpr compared by content; noreturn halts both
    # machines at the call, before the epilogue.
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # CUIPanel::GetControl -- compared receiver/nID, per-set label ret
    m.add_stub({'name': 'gc', 'kind': 'code', 'addr': a('gc'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': label}})
    # CUIControlLabel::SetForegroundColor(COLORREF) -- thiscall, this in
    # ECX (callee pops only the one stack arg); color compared raw
    # (0xffffff default arm or the fixture rgb both sides).
    m.add_stub({'name': 'sfc', 'kind': 'code', 'addr': a('sfc'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None]})
    return m


SETS = {
    'ok': dict(bcc=1, rgb=0x00ff0000),  # lint: ok RGB color value, not an address
    'white': dict(bcc=0, rgb=0x12345678),
    'panel-null': dict(bcc=1, rgb=0x00ff0000, panel_null=True),  # lint: ok RGB color value, not an address
    'label-null': dict(bcc=1, rgb=0x00ff0000, label_null=True),  # lint: ok RGB color value, not an address
}
