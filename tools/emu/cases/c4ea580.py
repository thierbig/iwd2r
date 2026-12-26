"""0x4EA580 CItem::sub_4EA580: an item's text and who can use it.

From the listing 0x4ea580..0x4ea740.  The type and the ability count are
fetched for nothing (the count stays at +0x14).  With a screen active: the
description (talk table entry of GetDescription), an empty line, and
sub_4EA750 with the colour 0xc8c8, whatever colour is asked for.
"""
import accessor
import engine_rows
import item_rows
from item_rows import header

objects, size, fields = item_rows.real('this')
CASE = engine_rows.case(
    'CItem::sub_4EA580', 0x4EA580, '?sub_4EA580@CItem@@QAEXPAVCUIControlTextDisplay@@I@Z', chitin=True, game=0,
    lib=('cstring', 'mem_ours'), objects={**objects, 'screen': None, 'text': None}, size={**size, 'screen': 16, 'text': 16},
    fields={**fields, 'active': ('chitin', 0x3C4, ('pActiveEngine',), 4)}, args=[('display', 'val'), ('color', 'val')],
    callees=item_rows.QUIET + ['UtilAssert', ('FetchString', 'fetch', 'cdecl', ['out', 'u32']),
             ('UpdateText', 'show', 'cdecl', ['exe only', 'addr', 'cstr', 'gone']),
             ('sub_4EA750', 'users', 'thiscall', ['addr', 'u32'])],
    extra={**item_rows.QUIET_AT,
           'fetch': 0x427B60, 'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
           'show': 0x427C20, 'show_ours': ('map', '?UpdateText@CBaldurEngine@@SAXPAVCUIControlTextDisplay@@PBDZZ'),
           'users': 0x4EA750, 'users_ours': ('map', '?sub_4EA750@CItem@@QAEXPAVCUIControlTextDisplay@@I@Z')})
build = accessor.builder(CASE)


def ask(known, true_text=0x5555, abilities=(1, 2), active='&screen', **over):
    head = header(h50=(0x4444).to_bytes(4, 'little'), h54=(true_text & 0xFFFFFFFF).to_bytes(4, 'little'),
                  h68=len(abilities).to_bytes(2, 'little'))
    return {**item_rows.value('this', known=known, abilities=abilities), 'this-count': 9, 'this-header': head,
            'active': active, 'display': '&text', 'color': 0x123456, 'out': {'FetchString': b'A text.'},
            'ret': {'FetchString': ('arg', 0)}, **over}


SETS = {
    'known': ask(1), 'unknown': ask(0), 'other-flags': ask(0xFFFFFFFE), 'known-without-text': ask(1, -1),
    'no-screen': ask(1, active=0), 'no-name': ask(1, **{'this-name': 0}), 'no-resource': ask(1, **{'this-res-of': 0}),
}
