"""CAIScriptFile::ParseTrigger (exe 0x410B40) - SHORT thiscall(CString sData),
ret 4: one condition of a script from its text, "Name(parameters)" or
"!Name(parameters)", added to the current block.

Like ParseAction (c415080.py): every parameter list is driven whole and with
each parameter empty or missing in turn, and the trigger that reaches
CAICondition::Add is compared by content.  An unknown list reports an error and
still adds the trigger.  A name that is quoted but empty is taken as given (no
error), and text behind the closing bracket stays in the last parameter (each
arm drops the last character only).

Real on both sides: ReadToChar, ReadAfterChar, GetParameter, GetConstFile and
the CAITrigger and CAIObjectType bodies.  ParseInt, ParseObjectType, GetIdLine,
DecodeTriggerID and ParseError answer from the text they are given and are
compared by it (tools/emu/script_model.py); DecodeTriggerType is scripted.

A trigger here is spelled T<type>(...); X has no identifier.
"""
import struct

import lib_model
import script_model

CASE = {
    'name': 'CAIScriptFile::ParseTrigger',
    'short': 'CAIScriptFile::ParseTrigger',
    'exe': 0x410B40,
    'ours': ('map', '?ParseTrigger@CAIScriptFile@@QAEFVCString@@@Z'),
    'convention': 'thiscall', 'this_class': 'CAIScriptFile', 'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'idline_orig': 0x414F40,
        'idline_ours': ('map', '?GetIdLine@CAIScriptFile@@QAE?AVCString@@AAVCAIIdList@@AAV2@@Z'),
        'triggerid_orig': 0x41CDB0,
        'triggerid_ours': ('map', '?DecodeTriggerID@CAIScriptFile@@QAEFVCString@@@Z'),
        'triggertype_orig': 0x414FA0,
        'triggertype_ours': ('map', '?DecodeTriggerType@CAIScriptFile@@QAEFVCString@@AAH@Z'),
        'objecttype_orig': 0x41D3C0,
        'objecttype_ours': ('map', '?ParseObjectType@CAIScriptFile@@QAE?AVCAIObjectType@@AAVCString@@@Z'),
        'add_orig': 0x404090,
        'add_ours': ('map', '?Add@CAICondition@@QAEXABVCAITrigger@@@Z'),
        **script_model.EXTRA,
        **lib_model.extra('cstring', 'mem_ours'),
    },
    'returns': 'u16',
}

O, I, S = 'object', 'int', 'string'
PARAMS = {
    4: (O,), 5: (), 6: (I,), 9: (O, I), 11: (S,), 12: (S, I), 13: (S, S, I), 14: (I, I), 15: (S, O),
    18: (S, S), 19: (O, I, I), 22: (S, O, I), 24: (S, O, I, I, I), 29: (O, I, I, I),
    30: (S, S, S, S, I), 33: (S, S, I, I),
    # not triggers: 1 a point, 8 two objects, 45 past the end
    1: (I,), 8: (O, O), 45: (O, I),
}


def text(kind, i):
    return {O: b'[obj%d]' % i, I: b'int%d' % i, S: b'"str%d"' % i}[kind]


def line(number, params):
    return b'T%d(' % number + b','.join(params) + b')'


SETS = {
    'empty': dict(data=b''),
    'only-not': dict(data=b'!'),
    'no-bracket': dict(data=b'T4'),
    'no-name': dict(data=b'(1)'),
    'unknown-name': dict(data=b'X(1)'),
    'nothing-after': dict(data=b'T5('),
    'nothing-inside': dict(data=b'T5()'),
    'not': dict(data=b'!T4([a])'),
    'not-twice': dict(data=b'!!T4([a])'),
    # the comma count is only a warning; it reads the text, not the identifier line
    **{f'count-{c}': dict(data=line(9, [b'a', b'1']), count=c) for c in (0, 1, 2, 3, -2)},
    'count-0-no-comma': dict(data=line(4, [b'a']), count=0),
}
for _n, _kinds in PARAMS.items():
    _full = [text(k, i + 1) for i, k in enumerate(_kinds)]
    SETS[f't{_n}'] = dict(data=line(_n, _full))
    for _i in range(len(_full)):
        SETS[f't{_n}-no{_i + 1}'] = dict(data=line(_n, _full[:_i] + [b''] + _full[_i + 1:]))
        if _i:
            SETS[f't{_n}-only{_i}'] = dict(data=line(_n, _full[:_i]))
# a quoted string that is empty: the name readers only report text that is
# missing before the comma or the quote (the -no sets), so an empty name is
# taken as given and reaches the trigger
for _n, _kinds in PARAMS.items():
    for _i, _k in enumerate(_kinds):
        if _k == S:
            _parts = [text(k, j + 1) for j, k in enumerate(_kinds)]
            _parts[_i] = b'""'
            SETS[f't{_n}-empty{_i + 1}'] = dict(data=line(_n, _parts))
# text behind the closing bracket is not looked at: every arm drops the last
# character only
SETS['t4-trail'] = dict(data=b'T4([obj1]) junk')
SETS['t9-trail-space'] = dict(data=b'T9([obj1], int1 ) x')


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    # CAITrigger, exe offsets (src/CAITrigger.h)
    off = {'m_triggerID': (0, 2), 'm_specificID': (2, 4), 'm_flags': (0x42, 4),
           'm_specific2': (0x46, 4), 'm_specific3': (0x4A, 4)}
    cause, strings = 0x06, (0x4E, 0x52)
    if side == 'ours':
        import layout
        from pathlib import Path
        ours = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CAITrigger')
        off = {n: (ours[n][0], s) for n, (_o, s) in off.items()}
        cause, strings = ours['m_triggerCause'][0], (ours['m_string1'][0], ours['m_string2'][0])

    this, data = blk_alloc(CASE['this_size']), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sData', data, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    script = script_model.Script(lib, pe, addrs)
    m.uc.mem_write(data, struct.pack('<I', lib.new_chars(inp['data'])))

    def idline(_m, a):
        name = lib.get(a[3])
        lib.put(a[1], name + b'(p1:One*C1,p2:Two*C2,p3:Three*C3,p4:Four*C4,p5:Five*C5)'
                if name[:1] == b'T' else b'')
        return a[1], [name]

    def triggerid(_m, a):
        name = lib.chars(a[1])
        return (300 + int(name[1:]) if name[:1] == b'T' else -1) & 0xFFFF, [name]

    def triggertype(_m, a):
        head = lib.chars(a[1])
        m.uc.mem_write(a[2], struct.pack('<i', inp.get('count', -1)))
        return int(head[1:head.index(b'(')]), [head]

    def objecttype(_m, a):
        name = lib.get(a[2])
        script.put_object(a[1], name)
        return a[1], [name]

    def add(_m, a):
        return 0, ([f'{n}={bytes(m.uc.mem_read(a[1] + o, s))[::-1].hex()}' for n, (o, s) in off.items()]
                   + [lib.get(a[1] + s) for s in strings] + [script.object(a[1] + cause)])

    script.stub('GetIdLine', 'idline', 3, idline)
    script.stub('DecodeTriggerID', 'triggerid', 1, triggerid)
    script.stub('DecodeTriggerType', 'triggertype', 2, triggertype)
    script.stub('ParseObjectType', 'objecttype', 2, objecttype)
    script.stub('CAICondition::Add', 'add', 1, add)
    return m
