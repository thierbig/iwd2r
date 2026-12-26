"""0x4EA750 CItem::sub_4EA750: who can, or cannot, use the item.

From the listing 0x4ea750..0x4ebf36.  Nothing when both sets of flags (+0x1e of
the header, and GetNotUsableBy2) are empty or no screen is active.  Otherwise
the names of races, alignments, classes and kits go to one of two lists, and one
list is shown under its heading (talk table 31530 or 31531).  The sets put every
bit of the first flags alone and against each group, and every kit bit with and
without the wizard's 0x400, through both sides; FetchString answers a text with
the entry's number in it, so the compared text shows every name and its place.
"""
import accessor
import engine_rows
import item_rows
from item_rows import header

objects, size, fields = item_rows.real('this')
CASE = engine_rows.case(
    'CItem::sub_4EA750', 0x4EA750, '?sub_4EA750@CItem@@QAEXPAVCUIControlTextDisplay@@I@Z', chitin=True, game=0,
    lib=('cstring', 'mem_ours'), objects={**objects, 'screen': None, 'text': None}, size={**size, 'screen': 16, 'text': 16},
    fields={**fields, 'active': ('chitin', 0x3C4, ('pActiveEngine',), 4)}, args=[('display', 'val'), ('color', 'val')],
    callees=item_rows.QUIET + ['UtilAssert', ('FetchString', 'fetch', 'cdecl', ['out', 'u32']),
             ('UpdateTextForceColor', 'heading', 'cdecl', ['exe only', 'addr', 'u32', 'cstr', 'cstr']),
             ('UpdateTextNoTrim', 'names', 'cdecl', ['exe only', 'addr', 'cstr', 'cstr'])],
    extra={**item_rows.QUIET_AT,
           'fetch': 0x427B60, 'fetch_ours': ('map', '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z'),
           'heading': 0x427EA0,
           'heading_ours': ('map', '?UpdateTextForceColor@CBaldurEngine@@SAXPAVCUIControlTextDisplay@@IPBDZZ'),
           'names': 0x427D60, 'names_ours': ('map', '?UpdateTextNoTrim@CBaldurEngine@@SAXPAVCUIControlTextDisplay@@PBDZZ')})
build = accessor.builder(CASE)


def ask(first, kits=0, active='&screen', **over):
    more = {'h%x' % (0x29 + 2 * i): bytes([kits >> 24 - 8 * i & 0xFF]) for i in range(4)}
    return {**item_rows.value('this'), 'this-header': header(h1e=first.to_bytes(4, 'little'), **more), 'active': active,
            'display': '&text', 'color': 0xC8C8, 'out': {'FetchString': lambda raw: b'<%d>' % raw[1]},
            'ret': {'FetchString': ('arg', 0)}, **over}


GROUPS = {'evil': 0xE000, 'lawful': 0x31000, 'races': 0x3F800000, 'classes': 0x3FF, 'wizard': 0x400}
KITS = [0x40 << i for i in range(8)]
SETS = {
    'anyone': ask(0), 'no-screen': ask(1, active=0), 'no-name': ask(1, 0x40, **{'this-name': 0}), 'all': ask(0xFFFFFFFF, 0xFFFFFFFF),
    **{'bit-%#x' % (1 << i): ask(1 << i) for i in range(32)},
    **{'all-but-%#x' % (1 << i): ask(0xFFFFFFFF ^ 1 << i, 0xFFFFFFFF) for i in range(32)},
    **{'only-' + n: ask(g) for n, g in GROUPS.items()}, **{'all-but-' + n: ask(0xFFFFFFFF ^ g, 0x3FC0) for n, g in GROUPS.items()},
    **{'kits-%#x-%#x' % (k, f): ask(f, k) for f in (0, 0x400, 0x7FF, 0x3BF, 0x3FFFFFFF)
       for k in KITS + [0x3FC0, 0x1FC0, 0x3F80, 0x2000 | 0x40, 0x4000, 0x3F]},
}
