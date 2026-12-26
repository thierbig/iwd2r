"""FileReader (exe 0x77EB30), the read callback of the sound decoder.

int cdecl(context, buffer, count).  The context holds the start of the packed sound (+0), the
read position (+4) and the size (+8).  Copies at most what is left, moves the position on, and
returns the number of bytes copied.  A NULL context is an assertion.

The original:

  0x77EB37  test ebx,ebx / jne            the assertion "data != NULL" (0x780C00, line 1129)
  0x77EB53  esi = [ebx+4]; ecx = [ebx+8]; edi = [ebx]
  0x77EB5F  ecx = size - position + start
  0x77EB63  cmp ecx,count / jge           signed; the smaller one is taken
  0x77EB69  rep movs                      to the buffer
  0x77EB7D  [ebx+4] += count; EAX = count

The buffer, the context and the source are compared after the run.  The assertion is compared
by its expression; the line number and the path are each build's own.
"""

CASE = {
    'name': 'FileReader',
    'short': 'FileReader',
    'exe': 0x77EB30,
    'ours': ('map', '?FileReader@@YAHPAX0H@Z'),
    'convention': 'cdecl',
    'this_class': '',
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'u32',
}


def sound(count, at, size=16):
    """A 16-byte sound read up to `at`, and a request for `count` bytes."""
    return {'blk': {'ctx': {0: ('I', '@data'), 4: ('I', ('@data', at)), 8: ('I', size)},
                    'data': {i: ('B', 0x40 + i) for i in range(20)}},
            'args': ['@ctx', ('*', b'\xcc' * 24), count]}


SETS = {
    'start': sound(8, 0),
    'middle': sound(5, 7),
    'exact-end': sound(6, 10),
    'short': sound(12, 10),
    'odd-short': sound(12, 13),
    'at-end': sound(4, 16),
    'all': sound(16, 0),
    'nothing': sound(0, 3),
    'big-count': sound(0x7FFFFFFF, 2),
    'no-context': {'args': [0, ('*', b'\xcc' * 24), 4]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    m = cres_model.build(CASE, side, inp, pe, addrs, ctx)
    m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None], 'arg_cstr': [False, False, True, False]})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy', 'inline_ok': True})
    return m
