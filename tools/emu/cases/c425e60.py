"""0x425E60 CBaldurChitin::MessageCallback.

Hands buffer and size to CMessageHandler::ImportantMessage 0x4F73F0 on the
handler at this+0x4980 and returns its answer.
"""
import accessor

CASE = {
    'name': 'CBaldurChitin::MessageCallback',
    'short': 'MessageCallback',
    'exe': 0x425E60,
    'ours': ('map', '?MessageCallback@CBaldurChitin@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',        # the return is compared by `ret`
    'ret': 'u32',
    'objects': {'this': 'CBaldurChitin', 'data': None},
    'extra': {
        'important': 0x4f73f0,
        'important_ours': ('map', '?ImportantMessage@CMessageHandler@@QAEHPAEI@Z'),
    },
    'size': {'data': 0x40},
    'fields': {
        'm_cMessageHandler': ('this', 0x4980, ('m_cMessageHandler',), 4),
    },
    'args': [('pData', 'val'), ('dwSize', 'val')],
    'callees': [('CMessageHandler::ImportantMessage', 'important', 'thiscall', ['addr', 'u32'])],
}

build = accessor.builder(CASE)

SETS = {
    'handled': {'pData': '&data', 'dwSize': 0xc, 'ret': 1},
    'ignored': {'pData': '&data', 'dwSize': 0xffffffff, 'ret': 0},
    'null-data': {'pData': 0, 'dwSize': 0, 'ret': 0x100},
}
