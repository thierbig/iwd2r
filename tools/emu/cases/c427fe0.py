"""0x427FE0 CBaldurEngine::UpdateLabel.

From the listing 0x427fe0..0x428121: the format and its arguments become one text
(at most 0x1000 bytes, on the stack), the panel's control of that id is looked up
and gets the text with SetText.  A NULL panel and a NULL control stop at the
assertions of lines 4181 and 4183.  In the exe a `this` that nobody reads lies in
front of the arguments.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurEngine::UpdateLabel',
    'short': 'UpdateLabel',
    'exe': 0x427FE0,
    'ours': ('map', '?UpdateLabel@CBaldurEngine@@SAXPAVCUIPanel@@IPBDZZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': None, 'panel': None, 'label': None},
    'size': {'this': 0x10, 'panel': 0x10, 'label': 0x10},
    'args': [('self', 'exe this'), ('ppanel', 'val'), ('id', 'val'),
             ('format', 'val'), ('word', 'val'), ('number', 'val')],
    'callees': [
        ('CUtil::UtilAssert', 'fail', 'cdecl', ['u32', 'gone', 'cstr', 'u32']),
        ('CUIPanel::GetControl', 'control', 'thiscall', ['u32']),
        ('CUIControlLabel::SetText', 'settext', 'thiscall', ['string']),
        ('CSound::CSound', 'sound', 'thiscall', [], 'quiet'),
        ('CSound::~CSound', 'sound_end', 'thiscall', [], 'quiet'),
    ],
    'extra': {
        **lib_model.extra('cstring', 'crt_fmt'),
        'empty_orig': 0x8C1758,
        'fail': 0x780C00,
        'fail_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'control': 0x4D2CA0,
        'control_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'settext': 0x4E46F0,
        'settext_ours': ('map', '?SetText@CUIControlLabel@@QAEXABVCString@@@Z'),
        'sound': 0x7A8BB0,
        'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'sound_end': 0x7A8E20,
        'sound_end_ours': ('map', '??1CSound@@UAE@XZ'),
    },
}
build = accessor.builder(CASE)

W = dict(ppanel='&panel', id=0x10000012, format=b'%s: %d', word=b'Gold', number=37,
         ret={'CUIPanel::GetControl': '&label'})
SETS = {
    'text': dict(W),
    'negative': dict(W, number=-5),
    'no-arguments': dict(W, format=b'plain'),
    'empty': dict(W, format=b''),
    'long': dict(W, word=b'x' * 3000),
    # both assertions, by line and text; the stub lets the function go on
    'no-panel': dict(W, ppanel=0),
    'no-label': dict(W, ret={}),
}
