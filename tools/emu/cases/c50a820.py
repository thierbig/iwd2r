"""CMessageSetVariable::Run (exe 0x50A820) - void thiscall(), a virtual: sets or
raises a variable for everybody.

  0x50A87B, 0x50A88A  the target is asked for until it is neither shared nor
            denied
  0x50A89D  flag 2 or 4 with a target: the named creature is taken out of the
            area's list, the game's, or both, and nothing else happens
  0x50A97E  GLOBAL: the game's list, also without a target.  The function then
            goes on: no target -> out (0x50AA77), otherwise "GLOBAL" is looked
            up as an area name
  0x50AA91  LOCALS: the target's own list, sprites only
  0x50ABBE  MYAREA: the target's area, whose name replaces the scope in the
            message itself; anything else is an area name
  each      an unknown variable is added through a temporary; a known one is
            set, or raised when the increment byte is exactly 1
  0x50ACF5  the target is released

The variable lists are modelled (tools/emu/vars_model.py) and compared by
content, as is the message after the run.
"""
import struct

import lib_model
import vars_model

CASE = {
    'name': 'CMessageSetVariable::Run',
    'short': 'CMessageSetVariable::Run',
    'exe': 0x50A820,
    'ours': ('map', '?Run@CMessageSetVariable@@UAEXXZ'),
    'convention': 'thiscall', 'this_class': 'CMessageSetVariable', 'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        **vars_model.EXTRA,
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        **lib_model.extra('cstring', 'crt_str', 'mem', 'mem_ours'),
        'm_new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}

SUCCESS, SHARED, DENIED, BAD = 0, 4, 5, 3    # CGameObjectArray results
KNOWN = {('game', 'DOOR'): 5, ('locals', 'DOOR'): 6, ('area:AR1000', 'DOOR'): 7}
SETS = {
    'global-known': dict(scope=b'GLOBAL'),
    'global-new': dict(scope=b'GLOBAL', name=b'WINDOW'),
    'global-raise': dict(scope=b'GLOBAL', inc=1),
    'global-raise-new': dict(scope=b'GLOBAL', inc=1, name=b'WINDOW'),
    'global-raise-2': dict(scope=b'GLOBAL', inc=2),
    'global-lower': dict(scope=b'global'),
    'global-no-target': dict(scope=b'GLOBAL', rcs=[BAD]),
    'global-area-too': dict(scope=b'GLOBAL', areas=('GLOBAL', 'AR1000')),
    'locals-known': dict(scope=b'LOCALS'),
    'locals-new': dict(scope=b'LOCALS', name=b'WINDOW'),
    'locals-raise': dict(scope=b'LOCALS', inc=1),
    'locals-raise-2': dict(scope=b'LOCALS', inc=0xFF),
    'locals-not-sprite': dict(scope=b'LOCALS', sprite=False),
    'locals-no-target': dict(scope=b'LOCALS', rcs=[BAD]),
    'myarea-known': dict(scope=b'MYAREA'),
    'myarea-new': dict(scope=b'MYAREA', name=b'WINDOW'),
    'myarea-raise': dict(scope=b'MYAREA', inc=1),
    'area-known': dict(scope=b'AR1000'),
    'area-new': dict(scope=b'AR2000'),
    'area-raise': dict(scope=b'AR1000', inc=1),
    'area-raise-2': dict(scope=b'AR1000', inc=2),
    'area-not-loaded': dict(scope=b'AR9999'),
    'area-no-target': dict(scope=b'AR1000', rcs=[BAD]),
    'value-wraps': dict(scope=b'GLOBAL', inc=1, value=0x7FFFFFFF),
    'name-long': dict(scope=b'GLOBAL', name=b'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'),
    'wait': dict(scope=b'AR1000', rcs=[SHARED, DENIED, SHARED, SUCCESS]),
    'wait-then-gone': dict(scope=b'GLOBAL', rcs=[DENIED, BAD]),
    # named creatures
    'named-area': dict(scope=b'AR1000', flags=2),
    'named-area-not-loaded': dict(scope=b'AR9999', flags=2),
    'named-game': dict(scope=b'AR1000', flags=4),
    'named-both': dict(scope=b'AR1000', flags=6),
    'named-other-bits': dict(scope=b'GLOBAL', flags=0xFFFFFFF9),
    'named-no-target': dict(scope=b'GLOBAL', flags=6, rcs=[BAD]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    msg = {'m_targetId': 4, 'm_sourceId': 8, 'm_sScope': 0xC, 'm_sName': 0x10, 'm_nValue': 0x14,
           'm_bIncrement': 0x18, 'm_dwFlags': 0x1A}
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = {n: layout.our_offsets(pdb, 'CMessageSetVariable')[n][0] for n in msg}

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    lib = lib_model.Lib(m, side, addrs)
    game = vars_model.Vars(lib, pe, addrs, KNOWN, inp.get('areas', ('AR1000', 'AR2000')))
    obj = lib.big_block(0x7300)
    game.plant_object(obj, inp.get('sprite', True), 0x4321, 'AR1000')
    m.set_this(msg['m_targetId'], pack('<I', 0x1234))
    m.set_this(msg['m_sScope'], pack('<I', lib.new_chars(inp['scope'])))
    m.set_this(msg['m_sName'], pack('<I', lib.new_chars(inp.get('name', b'DOOR'))))
    m.set_this(msg['m_nValue'], pack('<I', inp.get('value', 42)))
    m.set_this(msg['m_bIncrement'], bytes([inp.get('inc', 0)]))
    m.set_this(msg['m_dwFlags'], pack('<I', inp.get('flags', 0)))

    rcs = list(inp.get('rcs', [SUCCESS]))
    array = game.game + game.off['game.objects']

    def getdeny(_m, a):
        rc = rcs.pop(0)
        m.uc.mem_write(a[3], pack('<I', obj if rc == SUCCESS else 0))
        return rc, [a[0] == array, hex(a[1]), a[2] & 0xFF, hex(a[4]), rc]

    m.add_stub({'name': 'GetDeny', 'kind': 'code', 'addr': addrs['getdeny_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16, 'action': getdeny})
    m.add_stub({'name': 'ReleaseDeny', 'kind': 'code', 'addr': addrs['releasedeny_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'action': lambda _m, a: (0, [a[0] == array, hex(a[1]), a[2] & 0xFF, hex(a[3])])})
    m.at_end.append(lambda: ['message', [lib.get(this + msg['m_sScope']), lib.get(this + msg['m_sName']),
                                         hex(lib.u32(this + msg['m_nValue']))]])
    return m
