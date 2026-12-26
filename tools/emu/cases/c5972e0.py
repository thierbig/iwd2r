"""0x5972E0 CInfCursor::SetCursor.

From the listing 0x5972e0..0x5975e6: the shown cell's tint goes back to white and
the grey bits (0xA0000) leave the video mode's flags; then, for another shape or
when forced, shape 100 is the scroll arrow in its direction's sequence, 101 the
tooltip (whose half width is taken from two of its frames), 102 the custom cell
and anything else the cursor cell.  A tooltip that was up tells its control, and
the video mode gets the new cell unless it has it already.

The video mode has CVidInf's real vtable and the control CUIControlBase's, so the
pointer calls and ResetToolTip are dispatched.  Shape 100 also switches the
pointer on and marks it as changed (the shared end at 0x5975b6).
"""
import accessor

CASE = {
    'name': 'CInfCursor::SetCursor',
    'short': 'SetCursor',
    'exe': 0x5972E0,
    'ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CInfCursor', 'baldur': 'CBaldurChitin', 'engine': 'CBaldurEngine',
                'mode': 'CVidInf', 'control': 'CUIControlBase'},
    'size': {'this': 0x1800, 'control': 0x100},
    'globals': {'gbaldur': 'baldur'},
    'vtables': {'mode': 'vt_mode', 'control': 'vt_control'},
    'fields': {
        'active': ('baldur', 0x3C4, ('pActiveEngine',), 4),
        'updated': ('baldur', 0x1902, ('m_bPointerUpdated',), 4),
        'video': ('engine', 0x4, ('pVidMode',), 4),
        'flags': ('mode', 0xC, ('m_dwCursorRenderFlags',), 4),
        'enabled': ('mode', 0xD4, ('m_bPointerEnabled',), 4),
        'tip-active': ('control', 0x3A, ('m_bToolTipActive',), 4),
        'cursors': ('this', 0x108, ('m_vcCursors',), 0),
        'arrow': ('this', 0x1E2, ('m_vcArrow',), 0),
        'custom': ('this', 0x2BC, ('m_vcCustom',), 0),
        'tooltip': ('this', 0x396, ('m_vcToolTip',), 0),
        'cursors-tint': ('this', 0x134, ('m_vcCursors', 'm_paletteAffects', 'rgbTintColor'), 4),
        'arrow-tint': ('this', 0x20E, ('m_vcArrow', 'm_paletteAffects', 'rgbTintColor'), 4),
        'custom-tint': ('this', 0x2E8, ('m_vcCustom', 'm_paletteAffects', 'rgbTintColor'), 4),
        'tooltip-tint': ('this', 0x3C2, ('m_vcToolTip', 'm_paletteAffects', 'rgbTintColor'), 4),
        'tip-5da': ('this', 0x970, ('m_vcToolTip', 'field_5DA'), 2),
        'tip-5dc': ('this', 0x972, ('m_vcToolTip', 'field_5DC'), 2),
        'tip-width': ('this', 0x974, ('m_vcToolTip', 'field_5DE'), 2),
        'tip-state': ('this', 0x978, ('m_vcToolTip', 'field_5E2'), 2),
        'shape': ('this', 0x9F6, ('m_nCurrentCursor',), 4),
        'direction': ('this', 0x9FA, ('m_nDirection',), 4),
        'tip-control': ('this', 0xA02, ('field_A02',), 4),
        'animating': ('this', 0xA06, ('bAnimatingCustom',), 1),
    },
    'args': [('new', 'val'), ('force', 'val')],
    'callees': [
        ('CVidMode::GetPointer', 'getpointer', 'thiscall', []),
        ('CVidMode::SetPointer', 'setpointer', 'thiscall', ['addr', 'u8', 'u32']),
        ('CVidCell::SequenceSet', 'sequence', 'thiscall', ['u16']),
        ('CVidCell::FrameSet', 'frame', 'thiscall', ['u16']),
        ('CVidCell::GetFrameSize', 'framesize', 'thiscall', ['u16', 'u16', 'out', 'u8']),
    ],
    'extra': {
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_mode': 0x85DF88,
        'vt_mode_ours': ('map', '??_7CVidInf@@6B@'),
        'vt_control': 0x84C8A0,
        'vt_control_ours': ('map', '??_7CUIControlBase@@6B@'),
        'getpointer': 0x799F90,
        'getpointer_ours': ('map', '?GetPointer@CVidMode@@UAEPAVCVidCell@@XZ'),
        'setpointer': 0x79A670,
        'setpointer_ours': ('map', '?SetPointer@CVidMode@@UAEHPAVCVidCell@@EH@Z'),
        'sequence': 0x7AE290,
        'sequence_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frame': 0x7ADFF0,
        'frame_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'framesize': 0x7ADD80,
        'framesize_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
    },
}
build = accessor.builder(CASE)

def ask(new, force=0, shape=0, shown=None, direction=0, control='&control', **more):
    # GetPointer answers a cell inside the cursor object
    cell = shown or {100: 'arrow', 101: 'tooltip', 102: 'custom'}.get(shape, 'cursors')
    return dict(active='&engine', video='&mode', new=new, force=force, shape=shape,
                direction=direction, updated=1, enabled=0, flags=0xFFFFFFFF,
                ret={'CVidMode::GetPointer': '@' + cell},
                out={'CVidCell::GetFrameSize': [(33, 10), (-7, 12)]},
                **{'tip-control': control, 'tip-state': 1, 'tip-active': 1}, **more)


SETS = {
    'same-shape': ask(4, shape=4),
    'same-forced': ask(4, 1, shape=4),
    'other-cursor': ask(6, shape=4),
    'minus-one': ask(-1, shape=4),
    'to-custom': ask(102, animating=1),
    'to-custom-still': ask(102, shape=101, animating=0),
    'custom-forced': ask(102, 1, shape=102),
    'to-tooltip': ask(101, shape=2),
    'tooltip-forced': ask(101, 1, shape=101),
    'tooltip-to-cursor': ask(0, shape=101),
    'tooltip-without-control': ask(0, shape=101, control=0),
    'tooltip-to-arrow': ask(100, shape=101, direction=3),
    'arrow-forced': ask(100, 1, shape=100, direction=1),
    'arrow-to-cursor': ask(0, shape=100),
    **{'arrow-direction-%d' % d: ask(100, direction=d) for d in (0, 1, 2, 3, 4, 5, 6, 7, -1)},
}
