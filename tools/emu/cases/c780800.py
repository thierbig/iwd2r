"""CResText::CResText (exe 0x780800).

The constructor: the base constructor on the same object, the class's own vtable, the parsed
flag and field_54 cleared, and an empty string; EAX is `this`. The base (CRes::CRes) is
stubbed. The exe constructs m_string by storing MFC's shared empty string (the pointer at
0x8C1758); ours runs CString's constructor, stubbed here to do the same. The string is
compared by content.

The original:

  0x780800  push esi
  0x780801  mov esi,ecx
  0x780803  call 0x77e250
  0x780808  mov eax,ds:0x8c1758
  0x78080D  mov [esi+0x58],eax
  0x780810  xor eax,eax
  0x780812  mov [esi+0x50],eax
  0x780815  mov [esi+0x54],eax
  0x780818  mov [esi],0x85db90
  0x78081E  mov eax,esi
  0x780820  pop esi
  0x780821  ret
"""
import struct

CASE = {
    'name': 'CResText::CResText',
    'short': 'CResText::CResText',
    'exe': 0x780800,
    'ours': ('map', '??0CResText@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResText',
    'this_size': 0x58,                       # up to m_string, which is compared by content
    'members': ('m_string',),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_bParsed', 4), ('field_54', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x85DB90,
        'vtbl_ours': ('map', '??_7CResText@@6B@'),
        'string_ours': ('map', '??0CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}

SETS = {
    'dirty-a5': {},
    'dirty-ff': {'raw': b'\xff' * 0x90},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    from machine import blk_alloc
    m = cres_model.build(CASE, side, inp, pe, addrs, ctx)
    text = blk_alloc(16)                     # an empty string of our own, header first
    m.uc.mem_write(text, struct.pack('<4i', 1, 0, 0, 0))

    def ctor(mach, raw):
        mach.uc.mem_write(raw[0], struct.pack('<I', text + 12))
        return raw[0], None

    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code', 'addr': addrs['string_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': ctor})

    def end():
        ptr = struct.unpack('<I', m.uc.mem_read(m.this_addr + ctx['off'][side]['m_string'], 4))[0]
        n = struct.unpack('<i', m.uc.mem_read(ptr - 8, 4))[0]
        return ['m_string', [n, bytes(m.uc.mem_read(ptr, n + 1))]]

    m.at_end.append(end)
    return m
