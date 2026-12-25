"""CResBitmap::DemandLoadedBitmap (exe 0x77F310).

Parses the bytes the resource already holds: Parse(m_pData), and its answer.

The original:

  0x77F310  mov eax,[ecx+0x8]
  0x77F313  push eax
  0x77F314  call 0x77f1c0
  0x77F319  ret
"""

CASE = {
    'name': 'CResBitmap::DemandLoadedBitmap',
    'short': 'CResBitmap::DemandLoadedBitmap',
    'exe': 0x77F310,
    'ours': ('map', '?DemandLoadedBitmap@CResBitmap@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'stubs': (('CResBitmap::Parse', 'parse', 1),),
    'extra': {
        'parse_orig': 0x77F1C0,
        'parse_ours': ('map', '?Parse@CResBitmap@@QAEHPAX@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'ok': {'mem': {'m_pData': 305419896}, 'ret': {'CResBitmap::Parse': 1}},
    'bad': {'mem': {'m_pData': 0}, 'ret': {'CResBitmap::Parse': 0}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
