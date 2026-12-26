"""CResSpell::Parse (exe 0x401BD0) - thiscall(void* pData), ret 4.

- 0x401BEC no data: returns m_bParsed.
- 0x401C01 the file must start with "SPL ", 0x401D24 then "V2.0"; otherwise an
  assert that names the file.  The text is built for real and compared.
- 0x401E84 m_pEffects = data + header.effectsOffset (+0x6A), 0x401E8C
  m_pAbilities = data + header.abilityOffset (+0x64), m_bParsed = 1, returns 1.

m_pHeader is set before the checks (0x401BFE).
"""
import struct

import lib_model

CASE = {
    'name': 'CResSpell::Parse', 'short': 'CResSpell::Parse',
    'exe': 0x401BD0, 'ours': ('map', '?Parse@CResSpell@@QAEHPAX@Z'),
    'convention': 'thiscall', 'this_class': 'CResSpell', 'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': False, 'returns': 'u32',
    'extra': {'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'sized_orig': 0x7FA7F5, 'sized_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              **lib_model.extra('cstring')},
}


def build(side, inp, pe, addrs, ctx):
    import spell_model
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, arg = blk_alloc(0x60), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x60, [('pData', arg, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    kw = {k: inp[k] for k in ('sig', 'ver', 'abilities') if k in inp}
    file = spell_model.plant(m, side, ctx, this, inp.get('parsed', 0),
                             data=spell_model.spl(**kw))
    m.uc.mem_write(arg, struct.pack('<I', file if inp.get('data', 1) else 0))

    def sized(_m, a):
        lib.put(a[0], bytes(m.uc.mem_read(a[1], a[2])))
        return a[0], None
    m.add_stub({'name': 'CString(char*, n)', 'kind': 'code', 'addr': addrs['sized_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': sized})
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0], 'arg_cstr': [False, False, True, True]})
    return m


SETS = {
    'load': dict(),
    'load-again': dict(parsed=1),
    'one-ability': dict(abilities=((0, 1),)),
    'no-data': dict(data=0),
    'no-data-parsed': dict(data=0, parsed=1),
    'no-data-parsed-value': dict(data=0, parsed=5),
    'not-a-spell': dict(sig=b'ITM '),
    'lower-case': dict(sig=b'spl '),
    'old-version': dict(ver=b'V1  '),
}
