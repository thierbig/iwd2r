"""0x4289C0 CBaldurEngine::OnMouseWheel.

From the listing 0x4289c0..0x428ac1.  No lines: nothing.  With a current scroll
bar (+0xFA) whose panel is shown (dword +0xF4) and which is shown itself (byte
+0x1E), each tick is one OnPageUp(lines) when `forward`, one OnPageDown(lines)
otherwise; the calls go through CUIControlScrollBar's real vtable.  Without one,
both remembered bars (+0xFE, +0x102) have to be there.

Not run: the wheel on the remembered bars.  The exe calls a function that takes
an argument without giving one (0x428a73), nothing ever stores those bars, and
ours passes 0 there on purpose (see the source comment).
"""
import accessor

CASE = {
    'name': 'CBaldurEngine::OnMouseWheel',
    'short': 'OnMouseWheel',
    'exe': 0x4289C0,
    'ours': ('map', '?OnMouseWheel@CBaldurEngine@@UAEXHHIG@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurEngine', 'bar': 'CUIControlScrollBar', 'panel': 'CUIPanel',
                'forward-bar': 'CUIControlScrollBar', 'back-bar': 'CUIControlScrollBar'},
    'size': {'this': 0x200, 'bar': 0x200, 'panel': 0x200, 'forward-bar': 0x200, 'back-bar': 0x200},
    'vtables': dict.fromkeys(('bar', 'forward-bar', 'back-bar'), 'vt'),
    'fields': {
        'current': ('this', 0xFA, ('m_pCurrentScrollBar',), 4),
        'forward-one': ('this', 0xFE, ('field_FE',), 4),
        'back-one': ('this', 0x102, ('field_102',), 4),
        'bar-panel': ('bar', 0x6, ('m_pPanel',), 4),
        'bar-shown': ('bar', 0x1E, ('m_bActive',), 1),
        'panel-shown': ('panel', 0xF4, ('m_bActive',), 4),
        'fpanel': ('forward-bar', 0x6, ('m_pPanel',), 4),
        'fshown': ('forward-bar', 0x1E, ('m_bActive',), 1),
        'bpanel': ('back-bar', 0x6, ('m_pPanel',), 4),
        'bshown': ('back-bar', 0x1E, ('m_bActive',), 1),
    },
    'args': [('forward', 'val'), ('ticks', 'val'), ('lines', 'val'), ('flags', 'val')],
    'callees': [
        ('OnPageUp', 'up', 'thiscall', ['u32']),
        ('OnPageDown', 'down', 'thiscall', ['u32']),
        ('OnScrollButtonUp', 'button', 'thiscall', ['u8']),
    ],
    'extra': {
        'vt': 0x84CDB4,
        'vt_ours': ('map', '??_7CUIControlScrollBar@@6B@'),
        'up': 0x4E5110,
        'up_ours': ('map', '?OnPageUp@CUIControlScrollBar@@UAEXI@Z'),
        'down': 0x4E5130,
        'down_ours': ('map', '?OnPageDown@CUIControlScrollBar@@UAEXI@Z'),
        'button': 0x4E5220,
        'button_ours': ('map', '?OnScrollButtonUp@CUIControlScrollBar@@UAEXE@Z'),
    },
}
build = accessor.builder(CASE)

W = {'current': '&bar', 'forward-one': '&forward-bar', 'back-one': '&back-bar',
     'bar-panel': '&panel', 'bar-shown': 1, 'panel-shown': 1, 'fpanel': '&panel', 'fshown': 1,
     'bpanel': '&panel', 'bshown': 1, 'forward': 1, 'ticks': 2, 'lines': 3, 'flags': 0}


def ask(**kw):
    return dict(W, **{k.replace('_', '-'): v for k, v in kw.items()})


NONE = dict(current=0)
SETS = {
    'up': ask(),
    'down': ask(forward=0),
    'forward-minus-one': ask(forward=-1),
    'five-ticks': ask(ticks=5, lines=0x12345),
    'no-lines': ask(lines=0),
    'no-ticks': ask(ticks=0),
    'negative-ticks': ask(ticks=-2),
    'hidden-bar': ask(bar_shown=0),
    'hidden-panel': ask(panel_shown=0),
    'panel-high-byte': ask(panel_shown=0x100),
    # the remembered bars: the ways that end before a call
    'one-forward': ask(back_one=0, **NONE),
    'one-back': ask(forward_one=0, forward=0, **NONE),
    'remembered-no-lines': ask(lines=0, **NONE),
    'remembered-no-ticks': ask(ticks=0, **NONE),
    'remembered-no-ticks-back': ask(ticks=-1, forward=0, **NONE),
    'remembered-hidden': ask(fshown=0, **NONE),
    'remembered-hidden-back': ask(bshown=0, forward=0, **NONE),
    'remembered-panel-hidden': ask(panel_shown=0, **NONE),
}
