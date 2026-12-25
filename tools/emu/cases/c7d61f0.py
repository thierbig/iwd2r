"""0x7D61F0 musicDebug(format, ...).

Formats a message and hands it to the debug function, when there is one.  sprintf
is a model on both sides; the text the debug function gets is compared.
"""

import music_model as mm

CASE = mm.music_case('musicDebug', 0x7D61F0, 'musicDebug', 'void', {
    'vformat_orig': 0x7EAC49, 'vformat_ours': ('import', '__stdio_common_vsprintf')})


def build(side, inp, pe, addrs, ctx):
    m, _st = mm.music_machine(CASE, side, inp, pe, addrs, ctx)
    mm.strings(m, {})
    k = 0 if side == 'orig' else 2             # ours has the options in front
    fmt = 1 if side == 'orig' else 4

    def vformat(mm_, r):
        text = mm.cstr(mm_, r[fmt])
        value = int.from_bytes(mm_.uc.mem_read(r[-1], 4), 'little')
        mm_.uc.mem_write(r[k], (text.replace('%d', str(value))).encode() + b'\0')
        return 1, None
    m.add_stub({'name': 'vformat', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['vformat_' + side], 'conv': 'cdecl', 'nargs': 3 if side == 'orig' else 7,
                'pop': 0, 'action': vformat})
    m.add_stub({'name': 'output', 'kind': 'code', 'addr': mm.READ_FN, 'conv': 'cdecl', 'nargs': 1,
                'pop': 0, 'action': lambda mm_, r: (0, [mm.cstr(mm_, r[0])])})
    return m


SETS = {
    'told': dict(args=('section %d', 42), state=dict(outputFunc=mm.READ_FN)),
    'nobody': dict(args=('section %d', 42)),
}
