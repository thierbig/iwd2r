"""0x427A90 CBaldurEngine::UpdateCursorShape.

From the listing 0x427a90..0x427abc: the game's temporary cursor (+0x1BA1)
goes to CInfCursor::SetCursor(shape, 0) unless it is 4, which means none and
lets the asked shape through.  Both are widened as bytes.
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::UpdateCursorShape',
    'short': 'UpdateCursorShape',
    'exe': 0x427A90,
    'ours': ('map', '?UpdateCursorShape@CBaldurEngine@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': None, 'baldur': 'CBaldurChitin', 'game': 'CInfGame', 'pointer': None},
    'size': {'this': 0x10, 'pointer': 0x10},
    'globals': {'gbaldur': 'baldur'},
    'fields': {
        'pcursor': ('baldur', 0x1C50, ('m_pObjectCursor',), 4),
        'pgame': ('baldur', 0x1C54, ('m_pObjectGame',), 4),
        'temp': ('game', 0x1BA1, ('m_tempCursor',), 1),
    },
    'args': [('shape', 'val')],
    'callees': [('CInfCursor::SetCursor', 'cursor', 'thiscall', ['u32', 'u8'])],
    'extra': {
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cursor': 0x5972E0,
        'cursor_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
    },
}
build = accessor.builder(CASE)

W = dict(pcursor='&pointer', pgame='&game')
SETS = {'temp %d shape %#x' % (t, s): dict(W, temp=t, shape=s)
        for t in (0, 3, 4, 5, 255) for s in (0, 12, 0xFF, 0x1234)}
