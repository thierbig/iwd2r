"""0x424AA0 CBaldurChitin::FlipFullScreenMode.

From the listing 0x424aa0..0x424bcc: the full-screen byte is flipped and copied
to the byte behind it; with `save` the ini gets "Full Screen" 0 when the window
is back, or else the window's place in "Screen Position X" and "Y" (`%d`, so a
place left of the main screen is negative) and "Full Screen" 1.  Answers the new
state.  The ini name comes from this object's virtual GetIniFileName.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::FlipFullScreenMode',
    'short': 'FlipFullScreenMode',
    'exe': 0x424AA0,
    'ours': ('map', '?FlipFullScreenMode@CBaldurChitin@@UAEEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',          # BOOLEAN: only the low byte is the answer
    'ret': 'u8',
    'objects': {'this': 'CBaldurChitin'},
    'vtables': {'this': 'vt'},
    'fields': {
        'full': ('this', 0xE1, ('m_bFullscreen',), 1),
        'full-copy': ('this', 0xE2, ('m_nNextFullscreen',), 1),
        'x': ('this', 0x108, ('m_ptScreen', 'x'), 4),
        'y': ('this', 0x10C, ('m_ptScreen', 'y'), 4),
    },
    'args': [('save', 'val')],
    'callees': [('WritePrivateProfileStringA', 'wpps', 'win32', ['cstr'] * 4)],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'vt': 0x847F90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'wpps': 0x847308,
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
    },
}
build = accessor.builder(CASE)

W = dict(full=0, x=-1280, y=37, save=1)
SETS = {
    'to-full': dict(W),
    'to-window': dict(W, full=1),
    'full-other-mark': dict(W, full=2),
    'to-full-unsaved': dict(W, save=0),
    'to-window-unsaved': dict(W, full=1, save=0),
}
