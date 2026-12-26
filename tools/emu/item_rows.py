"""Cases for the CItem members that read the item file: one row each.

    CASE, build, SETS = item_rows.item('GetItemType', 0x4E97E0, '?...', 'u16')

The item lies in a compared object with its name (+0xc), resource (+8), flags
(+0x20) and use counts; the resource's header (+0x58) is a block in which every
byte is different, so that a read at the wrong place or of the wrong width
shows.  The sets of every row: a plain item, one without a name, one without a
resource, a resource whose Demand fails (the assertion ends the run), each of
the header variants in `headers` and whatever `more` adds.
"""
import accessor
import engine_rows
from engine_rows import text8

HEADER = bytes((0x81 + 29 * i) & 0xFF for i in range(0x74))
CALLS = {
    'Demand': (0x4015B0, '?Demand@CResItem@@QAEPAXXZ', []),
    'Release': (0x401BA0, '?Release@CRes@@QAEHXZ', []),
    'GetDemands': (0x77E550, '?GetDemands@CRes@@QAEHXZ', []),
    'CancelRequest': (0x77E370, '?CancelRequest@CRes@@QAEHXZ', []),
    'Request': (0x77E610, '?Request@CRes@@QAEHXZ', []),
    'GetAbility': (0x4015F0, '?GetAbility@CResItem@@QAEPAUItem_ability_st@@H@Z', ['u32']),
    'GetAbilityEffectNo': (0x401690, '?GetAbilityEffectNo@CResItem@@QAEHH@Z', ['u32']),
    'GetAbilityEffect': (0x401630, '?GetAbilityEffect@CResItem@@QAEPAUItem_effect_st@@HH@Z', ['u32', 'u32']),
}


def header(**at):
    """HEADER with some values: h1c=(bytes)."""
    out = bytearray(HEADER)
    for k, v in at.items():
        out[int(k[1:], 16):int(k[1:], 16) + len(v)] = v
    return bytes(out)


def item(name, exe, sym, ret, args=(), headers=None, more=None, callees=(), objects=None, fields=None,
         size=None, extra=None, given=None, base=True, **kw):
    ex = dict(extra or {})
    rows = ['UtilAssert']
    for c in ('Demand', 'Release') + tuple(callees):
        if isinstance(c, str):
            ex[c], ex[c + '_ours'] = CALLS[c][0], ('map', CALLS[c][1])
            c = (c, c, 'thiscall', CALLS[c][2])
        rows.append(c)
    answer = ret == 'resref'
    case = engine_rows.case(
        'CItem::' + name, exe, sym, ret='addr' if answer else ret, callees=rows, extra=ex,
        lib=('mem_ours',),
        objects={'this': 'CItem', 'res': 'CResItem', 'header': None, **({'answer': None} if answer else {}), **(objects or {})},
        size={'this': 0x200, 'res': 0x200, 'header': len(HEADER), 'answer': 8, **(size or {})},
        args=([('into', 'val')] if answer else []) + list(args),
        fields={'name': ('this', 0xC, ('cResRef',), 8), 'res-of': ('this', 8, ('pRes',), 4),
                'abilities': ('this', 0x14, ('m_nAbilities',), 4), 'flags': ('this', 0x20, ('m_flags',), 4),
                **{'use%d' % i: ('this', 0x16 + 2 * i, ('m_useCount%d' % i,), 2) for i in (1, 2, 3)},
                'wear': ('this', 0x1E, ('m_wear',), 2),
                'header-of': ('res', 0x58, ('m_pHeader',), 4),
                **({'text': ('answer', 0, (), 8)} if answer else {}), **(fields or {})}, **kw)
    plain = {'name': text8('00SWDL01'), 'res-of': '&res', 'abilities': 0x55, 'flags': 0xFFFFFFFE, 'use1': 0x8101,
             'use2': 0x8202, 'use3': 0x8303, 'wear': 0x8404, 'header-of': '&header', 'header': HEADER,
             'ret': {'Demand': 1, 'Release': 0, 'GetDemands': 1, **{c[0]: 0 for c in rows if c[0] not in (
                 'Demand', 'Release', 'GetDemands', 'UtilAssert')}},
             **({'into': '&answer', 'text': text8('oldtext')} if answer else {}), **(given or {})}
    case['default'] = {**case.get('default', {}), **plain}
    sets = {'plain': {}, 'no-name': {'name': 0}, 'no-resource': {'res-of': 0},
            'not-loaded': {'ret': {**plain['ret'], 'Demand': 0}}} if base else {}
    for k, h in (headers or {}).items():
        sets[k] = {'header': h}
    for k, s in (more or {}).items():
        if 'ret' in s:
            s = {**s, 'ret': {**plain['ret'], **s['ret']}}
        sets[k] = s
    return case, accessor.builder(case), sets


# --- items whose own member functions run for real -------------------------
QUIET = [('Demand', 'Demand', 'thiscall', [], 'quiet'), ('Release', 'Release', 'thiscall', [], 'quiet'),
         ('GetDemands', 'GetDemands', 'thiscall', [], 'quiet')]
QUIET_AT = {k: v for n in ('Demand', 'Release', 'GetDemands')
            for k, v in ((n, CALLS[n][0]), (n + '_ours', ('map', CALLS[n][1])))}


def real(*names):
    """(objects, size, fields) for items with a resource, a header and two abilities."""
    objects, size, fields = {}, {}, {}
    for n in names:
        objects.update({n: 'CItem', n + '-res': 'CResItem', n + '-header': None, n + '-abilities': None})
        size.update({n: 0x200, n + '-res': 0x200, n + '-header': 0x74, n + '-abilities': 0x70})
        fields.update({
            n + '-name': (n, 0xC, ('cResRef',), 8), n + '-res-of': (n, 8, ('pRes',), 4),
            n + '-count': (n, 0x14, ('m_nAbilities',), 4), n + '-known': (n, 0x20, ('m_flags',), 4),
            n + '-header-of': (n + '-res', 0x58, ('m_pHeader',), 4),
            n + '-abilities-of': (n + '-res', 0x50, ('m_pAbilities',), 4),
            n + '-parsed': (n + '-res', 0x5C, ('m_bParsed',), 4)})
    return objects, size, fields


def value(n, kind=0, flags=0, known=1, abilities=(), name='00TEST'):
    """The set values of a real() item: its type, file flags, own flags, abilities' types."""
    out = b''.join(t.to_bytes(2, 'little').ljust(0x38, b'\x5a') for t in abilities).ljust(0x70, b'\x5b')
    return {n + '-name': text8(name), n + '-res-of': '&%s-res' % n, n + '-count': len(abilities), n + '-known': known,
            n + '-header-of': '&%s-header' % n, n + '-abilities-of': '&%s-abilities' % n, n + '-parsed': 1,
            n + '-header': header(h1c=kind.to_bytes(2, 'little'), h18=flags.to_bytes(4, 'little'),
                                  h68=len(abilities).to_bytes(2, 'little')), n + '-abilities': out}
