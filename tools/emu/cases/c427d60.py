"""0x427D60 CBaldurEngine::UpdateTextNoTrim.

The format and its arguments become one text (at most 0x2000 bytes, a static
buffer) that DisplayString gets behind an empty name, with the control's own
label colour (+0xA72) and text colour (+0xA7A), height -1 (0x84c960), no
marker and trim 0.  A NULL control stops at the assertion of line 4098.  Listing
0x427d60..0x427e91.  In the exe a `this` that nobody reads lies in front.

The strings are lib_model's, so both texts are compared as text.
"""
import accessor
import lib_model

CASE = {
    'name': 'CBaldurEngine::UpdateTextNoTrim',
    'short': 'UpdateTextNoTrim',
    'exe': 0x427D60,
    'ours': ('map', '?UpdateTextNoTrim@CBaldurEngine@@SAXPAVCUIControlTextDisplay@@PBDZZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': None, 'control': 'CUIControlTextDisplay'},
    'size': {'this': 0x10, 'control': 0xB00},
    'fields': {
        'label-colour': ('control', 0xA72, ('m_rgbLabelColor',), 4),
        'text-colour': ('control', 0xA7A, ('m_rgbTextColor',), 4),
    },
    'args': [('self', 'exe this'), ('text', 'val'), ('format', 'val'),
             ('word', 'val'), ('number', 'val')],
    'null_page': True,
    'callees': [
        ('CUtil::UtilAssert', 'fail', 'cdecl', ['u32', 'gone', 'cstr', 'u32']),
        ('CUIControlTextDisplay::DisplayString', 'display', 'thiscall',
         ['string', 'string', 'u32', 'u32', 'u32', 'u8', 'u8']),
        ('CSound::CSound', 'sound', 'thiscall', [], 'quiet'),
        ('CSound::~CSound', 'sound_end', 'thiscall', [], 'quiet'),
    ],
    'extra': {
        **lib_model.extra('cstring', 'crt_fmt'),
        'empty_orig': 0x8C1758,
        'fail': 0x780C00,
        'fail_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'display': 0x4E20F0,
        'display_ours': ('map', '?DisplayString@CUIControlTextDisplay@@QAEPAU'
                                '__POSITION@@ABVCString@@0IIHEE@Z'),
        'sound': 0x7A8BB0,
        'sound_ours': ('map', '??0CSound@@QAE@XZ'),
        'sound_end': 0x7A8E20,
        'sound_end_ours': ('map', '??1CSound@@UAE@XZ'),
    },
}
build = accessor.builder(CASE)

W = {'text': '&control', 'format': b'%s has %d gold', 'word': b'Ana', 'number': 37,
     'label-colour': 0x112233, 'text-colour': 0x33BBCC}
SETS = {
    'text': dict(W),
    'negative': dict(W, number=-5),
    'no-arguments': dict(W, format=b'  spaces kept  '),
    'no-control': dict(W, text=0),
    'empty': dict(W, format=b''),
    'long': dict(W, word=b'x' * 5000),
    'other-colours': dict(W, **{'label-colour': 1, 'text-colour': 2}),
}
