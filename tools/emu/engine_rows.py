"""Names for the engine calls that the game, item, rules and store cases stub:
address, our symbol, convention and argument kinds (accessor.py's) in one place.

    CASE = engine_rows.case('CInfGame::X', 0x5..., '?X@CInfGame@@...', ret='u32',
                            args=[...], fields={...}, callees=['GetShare', ...])
    build = accessor.builder(CASE)

`callees` names rows of CALLS (or gives accessor rows of its own, with their
addresses in `extra`); `lib` names lib_model groups; `chitin=True` plants
g_pChitin and g_pBaldurChitin at the object 'chitin' whose m_pObjectGame is
`game` ('&this' for a CInfGame function).
"""
import lib_model

SPRITE = 0xB000         # room for a CGameSprite

ARRAY = 'CGameObjectArray'
CALLS = {
    # name: (exe, ours, convention, argument kinds)
    'GetShare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z',
                 'thiscall', ['u32', 'u8', 'out', 'u32']),
    'GetDeny': (0x599C70, '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z',
                'thiscall', ['u32', 'u8', 'out', 'u32']),
    'ReleaseShare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z',
                     'thiscall', ['u32', 'u8', 'u32']),
    'ReleaseDeny': (0x59A010, '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z',
                    'thiscall', ['u32', 'u8', 'u32']),
    # which assertion: by its place in the stream, the texts and lines differ
    'UtilAssert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', 'cdecl', ['gone'] * 4),
    'AddMessage': (0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z', 'thiscall',
                   ['message', 'u32']),
}
FROM_TO = {'to': (4, ('m_targetId',), 4), 'from': (8, ('m_sourceId',), 4)}


def case(name, exe, ours, ret='void', callees=(), lib=(), extra=None, chitin=False, game='&this',
         **kw):
    fields = dict(kw.pop('fields', {}))
    objects = dict(kw.pop('objects', {'this': name.split('::')[0]}))
    size = dict(kw.pop('size', {}))
    out = {'name': name, 'short': name.split('::')[-1], 'exe': exe, 'ours': ('map', ours),
           'convention': 'thiscall', 'this_class': None, 'this_size': 0, 'members': (),
           'field_mapped': False, 'returns': ret if ret in ('u8', 'u16', 'u32') else 'void', 'ret': ret, 'args': [], 'callees': []}
    ex = lib_model.extra(*lib)
    if chitin:
        ex.update({'chitin': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
                   'baldur': 0x8CF6DC,
                   'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')})
        out['globals'] = {'chitin': 'chitin', 'baldur': 'chitin'}
        objects['chitin'] = 'CBaldurChitin'
        out['default'] = {'the-game': game}
        fields['the-game'] = ('chitin', 0x1C54, ('m_pObjectGame',), 4)
    for row in callees:
        if isinstance(row, str):
            exe_at, sym, conv, kinds = CALLS[row]
            ex[row], ex[row + '_ours'] = exe_at, ('map', sym)
            row = (row, row, conv, kinds)
        out['callees'].append(row)
    if kw.get('messages'):
        ex.update({'new': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z')})
        ex.update({'vt %s_ours' % cls: ('map', '??_7%s@@6B@' % cls) for cls, _m in kw['messages'].values()})
    if kw.get('lists'):
        ex.update({'node ??2@YAPAXI@Z_ours': ('map', '??2@YAPAXI@Z'),
                   'node ??3@YAXPAXI@Z_ours': ('map', '??3@YAXPAXI@Z')})
    ex.update(extra or {})
    for obj, cls in objects.items():
        if cls == 'CGameSprite':
            size.setdefault(obj, SPRITE)
        if cls in ('CInfGame', 'CBaldurChitin'):
            size.setdefault(obj, 0x6000)
    out.update(kw, objects=objects, size=size, fields=fields, extra=ex)
    return out


def portraits(label='portrait', exe=0x382E, member='m_characterPortraits'):
    """Fields of the six ids in marching order (or, at +0x3816, in fixed order)."""
    return {'%s%d' % (label, i): ('this', exe + 4 * i, (member, 4 * i), 4) for i in range(6)}


FIXED = dict(label='slot', exe=0x3816, member='m_characters')


def ids(label='portrait', *values):
    """Values for portraits(): the ids given, then -1."""
    return {'%s%d' % (label, i): v for i, v in enumerate(list(values) + [-1] * (6 - len(values)))}


def take(ids_, *sprites, answers=0, call='GetShare', party=None, ret=None, out=None, label='portrait'):
    """The set values of a walk over the party: the ids in order, what each
    `call` answers (a list gives one per call, retries included) and the object
    each call hands out."""
    return {**ids(label, *ids_), 'party': len(ids_) if party is None else party,
            'ret': {call: answers, **(ret or {})}, 'out': {call: list(sprites), **(out or {})}}


PARTY = {**portraits(), 'party': ('this', 0x3846, ('m_nCharacters',), 2),
         'array': ('this', 0x372C, ('m_cObjectArray',), 0)}


def text8(s):
    """A resource name as the number its eight bytes make."""
    return int.from_bytes(s.encode().ljust(8, b'\0'), 'little')


# the open stores of the game that runs the session
STORES = {**{'store%d' % i: ('this', 0x4B48 + 4 * i, ('m_aServerStore', 4 * i), 4) for i in range(12)},
          **{'held%d' % i: ('this', 0x4B78 + i, ('m_nServerStoreDemands', i), 1) for i in range(12)},
          'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
          'host': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1),
          'a-name': ('a', 0, ('m_resRef',), 8), 'b-name': ('b', 0, ('m_resRef',), 8), 'asked': ('want', 0, (), 8)}


def store(asked, session=1, host=1, held=1, a='30AMMO', b='30SALIAH', **places):
    """The set values of a look at the game's twelve open stores."""
    return {**{'store%d' % i: 0 for i in range(12)}, **{'held%d' % i: held for i in range(12)}, **places,
            'open': session, 'host': host, 'a-name': text8(a), 'b-name': text8(b), 'asked': text8(asked), 'name': '&want'}
