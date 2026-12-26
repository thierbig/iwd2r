"""Tables for the cases of CGameSprite and what it holds, on top of accessor.py.

A sprite function reads members, asks the game or the rules, and calls its
sisters.  `case()` turns a short description into the CASE and build() of a case
file, with the pieces that come back in every one of them:

  the objects   'this' is the CGameSprite; world=True plants the main object
                with the game behind it, in both globals.
  FUNCS         the functions the bodies call: exe address, our symbol,
                convention, argument kinds (accessor.py's words, or `action`,
                `message` and `ident` below).
  FIELDS        members the bodies reach, at the offset the listing shows.
  MESSAGES      the message classes: exe vtable and our symbol.

A message is compared by its class and by every byte after its vtable, at the
moment it is queued.
"""
import struct

import accessor
import lib_model

T, S, C = 'thiscall', 'stdcall', 'cdecl'
SUCCESS, SHARED, DENIED, BAD = 0, 4, 5, 3    # CGameObjectArray results

def message(m, at, v):
    """A queued message: its class, then its bytes after the vtable."""
    if not v:
        return 'NULL'
    vt = m.lib.u32(v)
    kind = next((n for n in MESSAGES if at('vt ' + n) == vt), 'vtable %#x' % vt)
    m.lib.quiet.add(v)
    return kind, bytes(m.uc.mem_read(v + 4, m.lib.sizes[v] - 4)).hex()


def trigger_message(m, at, v):
    """A queued message whose trigger holds three texts (+0x12, +0x5A, +0x5E)."""
    kind, *data = message(m, at, v)
    if kind != 'CMessageSetTrigger':
        return kind, *data
    cells = (0x12, 0x5A, 0x5E)
    return kind, *(m.lib.get(v + c) for c in cells), ''.join(data[0][2 * (a - 4):2 * (b - 4)] for a, b in zip(
        (4, *(c + 4 for c in cells)), (*cells, m.lib.sizes[v])))


def action(m, at, v):
    """A CAIAction by its non-zero members."""
    return lib_model.decode(m, bytes(m.uc.mem_read(v, 0xD6)))


FUNCS = {
    'UtilAssert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', C, ['gone'] * 4, 'end'),
    'GetDeny': (0x599C70, '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T,
                ['u32', 'u8', 'out', 'u32']),
    'ReleaseDeny': (0x59A010, '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z', T, ['u32', 'u8', 'u32']),
    'GetShare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T,
                 ['u32', 'u8', 'out', 'u32']),
    'AddMessage': (0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z', T,
                   [message, 'u32']),
    'GetCharacterPortraitNum': (0x5AF4E0, '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z', T, ['u32']),
    'PlaySound': (0x7011E0, '?PlaySoundA@CGameSprite@@QAEXEHHH@Z', T, ['u8', 'u32', 'u32', 'u32']),
    'SetAI': (0x40B6E0, '?Set@CAIObjectType@@QAEXABV1@@Z', T, ['addr']),
    'ReleaseShare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z', T,
                     ['u32', 'u8', 'u32']),
}

# A CResHelper on the stack: what it does to CDimm and to the resource.
RESOURCE = {
    'GetResObject': (0x786DF0, '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z', T,
                     ['resref', 'u16', 'u32']),
    'ReleaseResObject': (0x787CE0, '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z', T, ['addr']),
    'Request': (0x77E610, '?Request@CRes@@QAEHXZ', T, []),
    'CancelRequest': (0x77E370, '?CancelRequest@CRes@@QAEHXZ', T, []),
}

# label: (object, exe offset, our member path, bytes)
FIELDS = {
    'chitin.game': ('chitin', 0x1C54, 'm_pObjectGame', 4),
    'chitin.messages': ('chitin', 0x4980, 'm_cMessageHandler', 0),
    'id': ('this', 0x5C, 'm_id', 4),
}

MESSAGES = {
    'CMessageDropPath': 0x84C44C,
    'CMessagePlaySound': 0x84C348,
    'CMessagePartyGold': 0x848C20,
    'CMessageSetDialogResRef': 0x84C430,
    'CMessageSetTrigger': 0x847BB8,
    'CMessageVisibilityMapMove': 0x84C3C4,
    'CMessageChangeDirection': 0x84D050,
    'CMessageDoorStatus': 0x84D4BC,
    'CMessageContainerStatus': 0x848EF0,
    'CMessageTriggerStatus': 0x848C3C,
    'CMessageSetForceActionPick': 0x848C90,
}

GLOBALS = {
    'gbaldur': 0x8CF6DC,
    'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'gchitin': 0x8CF6D8,
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
}


def ident(m, at, v):
    """The number a `const UINT&` points at."""
    return m.lib.u32(v)


def byte(m, at, v):
    """The byte a `const BYTE&` points at."""
    return m.uc.mem_read(v, 1)[0]


def _path(text):
    """'m_a.m_b+0x10' -> ('m_a', 'm_b', 0x10)"""
    if text is None:
        return None
    name, _plus, off = text.partition('+')
    return (*name.split('.'), int(off, 0)) if off else tuple(name.split('.'))


def case(exe, name, ours, fields=(), callees=(), args=(), ret='void', world=False, objects=(),
         libs=('cstring', 'mem', 'mem_ours'), extra=(), virtuals=(), messages=(), size=(),
         fresh=False, **more):
    """(CASE, build) of one function.

    fields    labels of FIELDS, or {label: ([object,] exe offset, our path, bytes)}
    callees   names of FUNCS, or {name: a row like those of FUNCS}
    virtuals  {(object, vtable offset): (name, [argument kinds])}
    messages  names of MESSAGES that may be queued
    fresh     True: the contents of a new block are not compared
    """
    rows, table = {}, {}
    for f in ([fields] if isinstance(fields, dict) else fields):
        rows.update(f if isinstance(f, dict) else {f: FIELDS[f]})
    if world:
        rows['chitin.game'] = FIELDS['chitin.game']
        rows['chitin.messages'] = FIELDS['chitin.messages']
    rows = {k: (v if len(v) == 4 else ('this', *v)) for k, v in rows.items()}
    for c in ([callees] if isinstance(callees, dict) else callees):
        table.update(c if isinstance(c, dict) else {c: FUNCS[c]})
    table.setdefault('UtilAssert', FUNCS['UtilAssert'])
    x = {**lib_model.extra(*libs), **dict(extra)}
    if 'mem' in libs:
        x['m_new_ours'] = ('map', '??2@YAPAXI@Z')       # new[] ends there too
    if 'cstring' in libs:
        x['empty_orig'] = 0x8C1758
    calls = []
    for n, (addr, sym, conv, kinds, *rest) in table.items():
        x['f ' + n], x['f ' + n + '_ours'] = addr, sym if isinstance(sym, tuple) else ('map', sym)
        calls.append((n, 'f ' + n, conv, list(kinds), *rest))
    for (obj, slot), (n, kinds, *rest) in dict(virtuals).items():
        calls.append((n, (obj, slot), 'virtual', list(kinds), *rest))
    for n in messages:
        x['vt ' + n], x['vt ' + n + '_ours'] = MESSAGES[n], ('map', '??_7%s@@6B@' % n)
    objs = {'this': 'CGameSprite'}
    if world:
        objs.update(chitin='CBaldurChitin', game='CInfGame')
        x.update(GLOBALS)
    objs.update(dict(objects))
    out = {
        'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ('map', ours),
        'convention': T, 'this_class': None, 'this_size': 0x7600, 'members': (),
        'field_mapped': False, 'returns': 'void', 'ret': ret,
        'objects': objs,
        'size': {'this': 0x7600, 'game': 0x5400, **dict(size)},
        'fields': {k: (o, off, _path(p), w) for k, (o, off, p, w) in rows.items()},
        'args': list(args), 'callees': calls, 'extra': x, **more,
    }
    if world:
        out['globals'] = {'gbaldur': 'chitin', 'gchitin': 'chitin', **more.get('globals', {})}
    make = accessor.builder(out)

    def build(side, inp, pe, addrs, ctx):
        m = make(side, inp, pe, addrs, ctx)
        if messages or fresh:   # compared where they are queued, not as heap
            def new(_m, a):
                ptr = m.lib.big_block(a[0])
                m.lib.sizes[ptr], m.lib.blocks[ptr] = a[0], len(m.lib.blocks)
                return ptr, [a[0]]
            m.stubs[addrs['m_new_' + side]]['action'] = new
        return m
    return out, build


def string_n(m, a):
    """CString(const char*, int): that many characters, a NUL among them."""
    m.lib.put(a[0], bytes(m.uc.mem_read(a[1], a[2])))
    return a[0], None


STRING_N = {'ctorlen': 0x7FA7F5, 'ctorlen_ours': ('map', '??0CString@@QAE@PBDH@Z')}


def with_game(sets):
    """The same sets, each with the game behind the main object."""
    return {k: {'chitin.game': '&game', **v} for k, v in sets.items()}
