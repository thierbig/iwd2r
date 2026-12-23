"""CAIScriptFile::ParseAction (exe 0x415080) - CAIAction thiscall(CString
sData), hidden result pointer first, ret 8: one action of a script from its
text, "Name(parameters)".

The function is one switch (0x41582C) over the parameter lists 1 to 44 (26, 31 and 32 are unknown).  Every arm is
driven with all its parameters present and distinct, and again with each
parameter empty in turn, which walks every "too few parameters" exit.  The
result is compared by content: the scalars, both strings and all three objects.

Real on both sides: ReadToChar, ReadAfterChar, GetParameter, GetConstFile,
ParsePoint, SetString1/2, and the CAIAction and CAIObjectType bodies.  Stubbed,
with answers computed from the text they are given (tools/emu/script_model.py):
ParseInt, ParseObjectType, GetIdLine, DecodeActionID, and ParseError, whose
message is compared.  DecodeActionType (a row of its own, 0x41E200) is scripted.

An action here is spelled T<type>(...); the type is what the scripted decode
answers.  An action named X has no identifier.
"""
import struct

import lib_model
import script_model

CASE = {
    'name': 'CAIScriptFile::ParseAction',
    'short': 'CAIScriptFile::ParseAction',
    'exe': 0x415080,
    'ours': ('map', '?ParseAction@CAIScriptFile@@QAE?AVCAIAction@@VCString@@@Z'),
    'convention': 'thiscall', 'this_class': 'CAIScriptFile', 'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'idline_orig': 0x414F40,
        'idline_ours': ('map', '?GetIdLine@CAIScriptFile@@QAE?AVCString@@AAVCAIIdList@@AAV2@@Z'),
        'actionid_orig': 0x41CEB0,
        'actionid_ours': ('map', '?DecodeActionID@CAIScriptFile@@QAEFVCString@@@Z'),
        'actiontype_orig': 0x41E200,
        'actiontype_ours': ('map', '?DecodeActionType@CAIScriptFile@@QAEFVCString@@AAH@Z'),
        'objecttype_orig': 0x41D3C0,
        'objecttype_ours': ('map', '?ParseObjectType@CAIScriptFile@@QAE?AVCAIObjectType@@AAVCString@@@Z'),
        **script_model.EXTRA,
        **lib_model.extra('cstring', 'mem_ours', 'crt_num'),
    },
    'returns': 'void',                       # EAX is the hidden result pointer
}

O, P, I, S, A = 'object', 'point', 'int', 'string', 'action'
# The parameters each type reads, in order.
PARAMS = {
    1: (P,), 2: (P, I), 3: (O, I, O), 4: (O,), 5: (), 6: (I,), 7: (O, P), 8: (O, O), 9: (O, I),
    10: (O, A), 11: (S,), 12: (S, I), 13: (S, S, I), 14: (I, I), 15: (S, O), 16: (S, P),
    17: (S, P, I), 18: (S, S), 19: (O, I, I), 20: (S, I, I), 21: (S, I, I, I), 22: (S, O, I),
    23: (S, O, I, I), 24: (S, O, I, I, I), 25: (S, S, P, I), 27: (S, O, P),
    28: (I, I, I), 29: (O, I, I, I), 30: (S, S, S, S, I),
    33: (S, S, I, I), 34: (S, S, S, S, I, I), 35: (O, O, I), 36: (O, O, I, I), 37: (O, S),
    38: (O, S, S), 39: (O, S, S, S), 40: (O, S, S, S, I), 41: (O, S, S, S, I, I),
    42: (O, S, S, S, I, I, I), 43: (O, P, I), 44: (O, P, I, I),
}


def text(kind, i):
    return {O: b'[obj%d]' % i, P: b'[%d.%d]' % (100 + i, 200 + i), I: b'int%d' % i,
            S: b'"str%d"' % i, A: b'T4(inner)'}[kind]


def line(number, params):
    return b'T%d(' % number + b','.join(params) + b')'


SETS = {
    # the exits before the switch
    'no-bracket': dict(data=b'T1'),
    'empty': dict(data=b''),
    'no-name': dict(data=b'(1)'),
    'unknown-name': dict(data=b'X(1)'),
    'nothing-inside': dict(data=b'T5()'),
    'nothing-after': dict(data=b'T5('),
    # the comma count is only a warning
    'count-ok': dict(data=line(8, [b'a', b'b']), count=2),
    'count-many': dict(data=line(8, [b'a', b'b', b'c']), count=2),
    'count-few': dict(data=line(28, [b'1', b'2']), count=3),
    'count-no-comma': dict(data=line(4, [b'a']), count=1),
    'count-zero': dict(data=line(4, [b'a', b'b']), count=0),
    'count-zero-no-comma': dict(data=line(4, [b'a']), count=0),
    'count-negative': dict(data=line(4, [b'a']), count=-2),
    # types outside the switch
    'type-0': dict(data=b'T0(a)'),
    'type-26': dict(data=b'T26(a)'),
    'type-31': dict(data=b'T31(a)'),
    'type-32': dict(data=b'T32(a)'),
    'type-45': dict(data=b'T45(a)'),
    'type-negative': dict(data=b'T65535(a)'),
    # nested action text for type 10
    't10-inner-bad': dict(data=b'T10([o],X(1))'),
    't10-inner-commas': dict(data=b'T10([o],T8(a,b))'),
}
for _n, _kinds in PARAMS.items():
    _full = [text(k, i + 1) for i, k in enumerate(_kinds)]
    SETS[f't{_n}'] = dict(data=line(_n, _full))
    for _i in range(len(_full)):
        SETS[f't{_n}-no{_i + 1}'] = dict(data=line(_n, _full[:_i] + [b''] + _full[_i + 1:]))
        if _i:
            SETS[f't{_n}-only{_i}'] = dict(data=line(_n, _full[:_i]))


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this, sret, data = blk_alloc(CASE['this_size']), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 4, 'val'), ('sData', data, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    script = script_model.Script(lib, pe, addrs)
    result = lib.frame_block(script_model.ACTION_SIZE)
    m.uc.mem_write(sret, struct.pack('<I', result))
    m.uc.mem_write(data, struct.pack('<I', lib.new_chars(inp['data'])))

    def idline(_m, a):
        name = lib.get(a[3])
        found = name[:1] == b'T'
        lib.put(a[1], name + b'(p1:One*C1,p2:Two*C2,p3:Three*C3,p4:Four*C4,'
                b'p5:Five*C5,p6:Six*C6,p7:Seven*C7)' if found else b'')
        return a[1], [name]

    def actionid(_m, a):
        name = lib.chars(a[1])
        return (300 + int(name[1:]) if name[:1] == b'T' else -1) & 0xFFFF, [name]

    def actiontype(_m, a):
        head = lib.chars(a[1])
        m.uc.mem_write(a[2], struct.pack('<i', inp.get('count', -1)))
        return int(head[1:head.index(b'(')]), [head]

    def objecttype(_m, a):
        name = lib.get(a[2])
        script.put_object(a[1], name)
        return a[1], [name]

    script.stub('GetIdLine', 'idline', 3, idline)
    script.stub('DecodeActionID', 'actionid', 1, actionid)
    script.stub('DecodeActionType', 'actiontype', 2, actiontype)
    script.stub('ParseObjectType', 'objecttype', 2, objecttype)
    m.at_end.append(lambda: ['result', script.action(result)])
    return m
