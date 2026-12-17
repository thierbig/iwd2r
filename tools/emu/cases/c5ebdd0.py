"""0x5EBDD0 CUIControlButtonCharacter5EBC60::SetSpell(CResRef cResRef) --
known-spell button spell/icon update (thiscall, 8-byte CResRef by value).

If m_spellResRef != cResRef: m_spellResRef = cResRef; m_iconResRef = "";
then if m_spellResRef != "": CSpell local, SetResRef(m_spellResRef,1,1),
Demand -> pRes; when pRes != NULL the icon is taken (GetIcon, CopyToString,
last char -> 'B', m_iconResRef assignment) and GetGenericName/SetToolTipStrRef
(GetGenericName, -1, -1) runs; Release; else SetToolTipStrRef(-1,-1,-1).
The missing-resource branch is driven (Demand stub leaves pRes NULL, as the
exe's inline CSpell init does); the found-icon branch's CString/CResRef
CopyToString/SetAt machinery is left undriven.  CResRef operations run real
on both sides (same 8-byte layout); the CSpell/CResHelper/SetToolTip seams
are stubbed; this.m_spellResRef and m_iconResRef bytes are compared.
"""

import struct
from pathlib import Path

TVT = 0x21000000

CASE = {
    'name': 'CUIControlButtonCharacter5EBC60::SetSpell',
    'short': 'ButtonCharacter5EBC60::SetSpell',
    'exe': 0x5EBDD0,
    'ours': ('map', '?SetSpell@CUIControlButtonCharacter5EBC60@@QAEXVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x680,
    'members': (),
    'field_mapped': False,
    'extra': {
        'setres_orig': 0x4699F0,
        'setres_ours': ('map', '?SetResRef@?$CResHelper@VCResSpell@@$0DOO@@@QAEXABVCResRef@@HH@Z'),
        'demand_orig': 0x54A380,
        'demand_ours': ('map', '?Demand@CSpell@@QAEHXZ'),
        'gname_orig': 0x54ACD0,
        'gname_ours': ('map', '?GetGenericName@CSpell@@QBEIXZ'),
        'release_orig': 0x54A3C0,
        'release_ours': ('map', '?Release@CSpell@@QAEHXZ'),
        'ct_orig': 0x7FCC1A,
        'ct_ours': ('map', '??1CString@@QAE@XZ'),
        'spctor_ours': ('map', '??0CSpell@@QAE@XZ'),
        'spdtor_ours': ('map', '??1CSpell@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x680)
    lo = blk_alloc(4)
    hi = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x680,
                [('cResRef_lo', lo, 4, 'val'), ('cResRef_hi', hi, 4, 'val')])
    m.uc.mem_map(TVT, 0x1000)
    cur = inp.get('cur', b'')[:8].ljust(8, b'\0')
    arg = inp.get('arg', b'')[:8].ljust(8, b'\0')
    icon = inp.get('icon', b'')[:8].ljust(8, b'\0')
    m.uc.mem_write(this + 0x676, cur)
    m.uc.mem_write(this + 0x66E, icon)
    m.uc.mem_write(lo, arg[:4])
    m.uc.mem_write(hi, arg[4:8])
    # vtable slot +0x44 = SetToolTipStrRef
    tip_addr = STUB_PAGE + 0x330
    m.uc.mem_write(this, struct.pack('<I', TVT))
    m.uc.mem_write(TVT + 0x44, struct.pack('<I', tip_addr))

    m.add_stub({'name': 'CResHelper<CResSpell>::SetResRef', 'kind': 'code',
                'addr': addrs['setres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSpell::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp.get('demand', 0)}})
    m.add_stub({'name': 'CSpell::GetGenericName', 'kind': 'code',
                'addr': addrs['gname_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp.get('strref', 0x1234)}})
    m.add_stub({'name': 'CSpell::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'SetToolTipStrRef', 'kind': 'code',
                'addr': tip_addr, 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ct_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CSpell::CSpell', 'kind': 'code',
                    'addr': addrs['spctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'action': 'store_this',
                    'stores': [(0, 4, 0), (4, 4, 0)],
                    'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CSpell::~CSpell', 'kind': 'code',
                    'addr': addrs['spdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
    return m


SETS = {
    'same-resref-noop': dict(cur=b'MAGICMIS', arg=b'MAGICMIS',
                             icon=b'ICON1\0\0\0'),
    'empty-to-spell-missing': dict(cur=b'', arg=b'MAGICMIS'),
    'spell-to-empty': dict(cur=b'MAGICMIS', arg=b'',
                           icon=b'ICON1\0\0\0'),
    'spell-to-other-missing': dict(cur=b'SPELL1\0\0', arg=b'SPELL2\0\0',
                                   icon=b'ICON2\0\0\0', strref=0x7777),
}
