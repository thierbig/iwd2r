"""CResCRE::Parse (exe 0x401F50): the check of a creature file's first eight bytes.

int thiscall(data).  "CRE " with version "V2.2" or "V2.0" sets m_bParsed and returns 1.  No
data returns the flag as it is (0x401F75).  Anything else is an assertion that names the
creature: "Creature file has invalid header (!CRE ): NAME.CRE" (0x401F98) or "Creature file
version isn't CRE V2.2: NAME.CRE" (0x402096).

The whole text of the assertion is compared; the CString helpers run as working models
(tools/emu/lib_model.py) and the name comes from the key table entry.  CUtil::UtilAssert does
not return in either build, so the exe's `return 0` after it is not reached.
"""
import struct

import lib_model

CASE = {
    'name': 'CResCRE::Parse',
    'short': 'CResCRE::Parse',
    'exe': 0x401F50,
    'ours': ('map', '?Parse@CResCRE@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCRE',
    'this_size': 0x54,
    'members': ('m_bParsed', 'm_pDimmKeyTableEntry'),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'schars_orig': 0x7FA7F5,
        'schars_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        **lib_model.extra('cstring'),
    },
    'returns': 'u32',
}

SETS = {
    'v22': dict(data=b'CRE V2.2'),
    'v20': dict(data=b'CRE V2.0'),
    'v22-again': dict(data=b'CRE V2.2', parsed=1),
    'no-data': dict(data=None),
    'no-data-parsed': dict(data=None, parsed=1),
    'v10': dict(data=b'CRE V1.0'),
    'v21': dict(data=b'CRE V2.1'),
    'v22-lower': dict(data=b'CRE v2.2'),
    'wrong-type': dict(data=b'CHR V2.2'),
    'wrong-type-and-version': dict(data=b'ITM V1.0'),
    'long-name': dict(data=b'CRE V9.9', name=b'ABCDEFGH'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    off = ctx['off'][side]
    this, arg, data, key = blk_alloc(0x80), blk_alloc(4), blk_alloc(0x20), blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    m.uc.mem_write(arg, struct.pack('<I', data if inp['data'] else 0))
    m.uc.mem_write(data, inp['data'] or b'')
    m.uc.mem_write(key, inp.get('name', b'OGREMAGE').ljust(8, b'\0'))
    m.uc.mem_write(this + off['m_pDimmKeyTableEntry'], struct.pack('<I', key))
    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp.get('parsed', 0)))

    def chars(mach, a):
        lib.put(a[0], bytes(mach.uc.mem_read(a[1], a[2])))
        return a[0], None

    m.add_stub({'name': 'CString(chars, n)', 'kind': 'code', 'addr': addrs['schars_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': chars})
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None], 'arg_cstr': [False, False, True, True]})
    m.at_end.append(lambda: ['m_bParsed', [lib.u32(this + off['m_bParsed'])]])
    return m
