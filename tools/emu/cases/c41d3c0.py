"""CAIScriptFile::ParseObjectType (exe 0x41D3C0) - CAIObjectType
thiscall(CString& sLine), hidden result pointer first, ret 8: an object of a
script from its text.

  0x41D544  empty text becomes "MYSELF", in the caller's string too
  0x41D563  "name": a creature by name.  A location behind the closing quote is
            looked for (0x41D969) but read from a string that is still empty
            (0x41D977), so it never counts
  0x41D56C  [ea.general.race...]: up to ten numbers, each looked up in its own
            identifier list; the tenth without an end reports an error
            (0x41D85A).  A location may follow behind a second bracket
  0x41D57A  function(...)
  0x41D5C1  anything else is an identifier, with an optional [location]; the
            caller's string is cut before it (0x41D613)
  0x41D9DE  a location of two numbers is a point, three a circle, four a
            rectangle, anything else none

The result is compared by content (tools/emu/script_model.py).  ReadToChar,
ReadAfterChar and the CAIObjectType bodies run for real; ParseInt,
ParseObjectFunction (0x41DBD0) and ParseObjectAtomic (0x41DE10) answer from the
text they are given.

Not driven: a bracket with nothing in it, where both read the byte before an
empty string (0x41D763).
"""
import struct

import lib_model
import script_model

CASE = {
    'name': 'CAIScriptFile::ParseObjectType',
    'short': 'CAIScriptFile::ParseObjectType',
    'exe': 0x41D3C0,
    'ours': ('map', '?ParseObjectType@CAIScriptFile@@QAE?AVCAIObjectType@@AAVCString@@@Z'),
    'convention': 'thiscall', 'this_class': 'CAIScriptFile', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'function_orig': 0x41DBD0,
        'function_ours': ('map', '?ParseObjectFunction@CAIScriptFile@@QAE?AVCAIObjectType@@VCString@@@Z'),
        'atomic_orig': 0x41DE10,
        'atomic_ours': ('map', '?ParseObjectAtomic@CAIScriptFile@@QAE?AVCAIObjectType@@VCString@@@Z'),
        **script_model.EXTRA,
        **lib_model.extra('cstring', 'crt_num', 'mem_ours'),
    },
    'returns': 'void',                       # EAX is the hidden result pointer
}

SETS = {name: dict(line=text) for name, text in {
    'empty': b'',
    'name': b'"Kelben"',
    'name-open': b'"Kelben',
    'name-location': b'"Kelben"[10.20]',
    'name-bracket-inside': b'"Kel[1.2]ben"',
    'name-empty': b'""',
    'quote-only': b'"',
    'list-1': b'[PC]',
    'list-3': b'[ENEMY.0.HUMAN]',
    'list-empty-fields': b'[ENEMY.x..ORC]'.replace(b'..', b'.0.'),
    'list-9': b'[a.b.c.d.e.f.g.h.i]',
    'list-10': b'[a.b.c.d.e.f.g.h.i.j]',
    'list-11': b'[a.b.c.d.e.f.g.h.i.j.k]',
    'list-class-1': b'[0.0.0.0.FIGHTER_MAGE]',
    'list-point': b'[PC][10.20]',
    'list-circle': b'[PC.HUMAN][10.20.30]',
    'list-rect': b'[PC][1.2.3.4]',
    'list-unclosed': b'[PC',
    'function': b'NearestEnemyOf(Myself)',
    'function-list': b'LastSeenBy([PC])',
    'atomic': b'Player1',
    'atomic-point': b'Player1[-10.20]',
    'atomic-circle': b'Player1[10.20.30]',
    'atomic-rect': b'Player1[1.2.3.4]',
    'atomic-rect-5': b'Player1[1.2.3.4.5]',
    'atomic-one-number': b'Player1[7]',
    'atomic-no-number': b'Player1[x]',
    'atomic-half': b'Player1[1.x]',
    'atomic-empty-location': b'Player1[]',
    'atomic-open': b'Player1[',
    'atomic-space': b' [PC]',
}.items()}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    this, sret, line = blk_alloc(CASE['this_size']), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 4, 'val'), ('sLine', line, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    script = script_model.Script(lib, pe, addrs)
    result = lib.frame_block(script_model.OBJECT_SIZE)
    m.uc.mem_write(sret, struct.pack('<I', result))
    m.uc.mem_write(line, struct.pack('<I', lib.new_chars(inp['line'])))

    def answer(_m, a):
        text = lib.chars(a[2])
        script.put_object(a[1], text)
        return a[1], [text]

    script.stub('ParseObjectFunction', 'function', 2, answer)
    script.stub('ParseObjectAtomic', 'atomic', 2, answer)
    m.at_end.append(lambda: ['result', script.object(result)])
    return m
