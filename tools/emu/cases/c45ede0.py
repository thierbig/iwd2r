"""CGameAIBase::SetGlobal (exe 0x45EDE0) - SHORT thiscall(): the actions
SetGlobal and SetGlobalRandom.  The first six letters of the string are the
scope, the rest the name.

  0x45EE1D  the string is upper-cased first
  0x45EE64  action 306, SetGlobalRandom: the name starts one letter later
            (its two strings arrive joined by ':'), and the value is drawn
            between the two numbers, whichever is larger (0x45EEB3)
  0x45EEEB  GLOBAL: the game's list
  0x45EFCE  LOCALS: the creature's own list, sprites only (0x45EFE5)
  0x45F110  MYAREA: the area the object stands in, by the name at its start
            (0x45F11C); any other scope is an area name; an area that is not
            loaded is left alone (0x45F158)
  each      a known variable changes, an unknown one is added, and a
            CMessageSetVariable goes out

The variable lists are modelled (tools/emu/vars_model.py) and compared by
content, as is the message.  rand answers a fixed number.
"""
import struct

import lib_model
import vars_model

CASE = {
    'name': 'CGameAIBase::SetGlobal',
    'short': 'CGameAIBase::SetGlobal',
    'exe': 0x45EDE0,
    'ours': ('map', '?SetGlobal@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall', 'this_class': 'CGameSprite', 'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        **vars_model.EXTRA,
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'message_orig': 0x84882C,
        'message_ours': ('map', '??_7CMessageSetVariable@@6B@'),
        'addmessage_orig': 0x4F7500,
        'addmessage_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        **lib_model.extra('cstring', 'crt_str', 'mem', 'mem_ours'),
        'm_new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'u16',
}

KNOWN = {('game', 'DOOR'): 5, ('locals', 'DOOR'): 6, ('area:AR1000', 'DOOR'): 7}
SETS = {
    'global-known': dict(text=b'GLOBALDoor'),
    'global-new': dict(text=b'GLOBALWindow'),
    'global-lower': dict(text=b'globaldoor'),
    'global-no-name': dict(text=b'GLOBAL'),
    'global-long-name': dict(text=b'GLOBAL' + b'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'),
    'global-other-object': dict(text=b'GLOBALDoor', sprite=False),
    'locals-known': dict(text=b'LOCALSDoor'),
    'locals-new': dict(text=b'LOCALSWindow'),
    'locals-not-sprite': dict(text=b'LOCALSDoor', sprite=False),
    'myarea-known': dict(text=b'MYAREADoor'),
    'myarea-new': dict(text=b'MYAREAWindow'),
    'myarea-other-object': dict(text=b'MYAREADoor', sprite=False),
    'area-known': dict(text=b'AR1000Door'),
    'area-new': dict(text=b'AR2000Door'),
    'area-not-loaded': dict(text=b'AR9999Door'),
    'text-short': dict(text=b'AR1'),
    'text-empty': dict(text=b''),
    'value-negative': dict(text=b'GLOBALDoor', value=-1),
    # SetGlobalRandom
    'random': dict(text=b'GLOBAL:Door', act=306, value=3, value2=9),
    'random-new': dict(text=b'LOCALS:Window', act=306, value=3, value2=9),
    'random-reversed': dict(text=b'MYAREA:Door', act=306, value=9, value2=3),
    'random-equal': dict(text=b'GLOBAL:Door', act=306, value=9, value2=9),
    'random-negative': dict(text=b'GLOBAL:Door', act=306, value=-7, value2=-2),
    'random-zero-draw': dict(text=b'GLOBAL:Door', act=306, value=3, value2=9, rand=0),
    'random-top-draw': dict(text=b'GLOBAL:Door', act=306, value=3, value2=9, rand=0x7FFF),
    'random-short': dict(text=b'GLOBAL', act=306, value=3, value2=9),
    'random-other-action': dict(text=b'GLOBAL:Door', act=307, value=3, value2=9),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    act = {'m_curAction': 0x476, 'm_actionID': 0, 'm_specificID': 0xB6, 'm_specificID2': 0xBA,
           'm_string1': 0xC2}
    msg = {'m_targetId': 4, 'm_sourceId': 8, 'm_sScope': 0xC, 'm_sName': 0x10, 'm_nValue': 0x14,
           'm_bIncrement': 0x18, 'm_dwFlags': 0x1A}
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        act = {n: layout.our_offsets(pdb, 'CGameAIBase' if n == 'm_curAction' else 'CAIAction')[n][0]
               for n in act}
        msg = {n: layout.our_offsets(pdb, 'CMessageSetVariable')[n][0] for n in msg}
    cur = act.pop('m_curAction')

    # The object is larger than the block area, so it lives outside the compared
    # `this`; what the function changes in it is read back at the end.
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10, [])
    lib = lib_model.Lib(m, side, addrs)
    this = lib.big_block(0x7300)
    m.this_addr = this
    game = vars_model.Vars(lib, pe, addrs, KNOWN, ('AR1000', 'AR2000'))
    game.plant_object(this, inp.get('sprite', True), 0x1234, 'AR1000')
    m.uc.mem_write(this + cur + act['m_actionID'], pack('<H', inp.get('act', 30)))
    m.uc.mem_write(this + cur + act['m_specificID'], pack('<i', inp.get('value', 42)))
    m.uc.mem_write(this + cur + act['m_specificID2'], pack('<i', inp.get('value2', 0)))
    m.uc.mem_write(this + cur + act['m_string1'], pack('<I', lib.new_chars(inp['text'])))

    def addmessage(_m, a):
        u = lambda n: lib.u32(a[1] + msg[n])
        return 0, [a[0] == game.chitin + game.off['chitin.msgs'], a[2],
                   lib.u32(a[1]) == addrs['message_' + side],
                   lib.get(a[1] + msg['m_sScope']), lib.get(a[1] + msg['m_sName']),
                   lib_model._signed(u('m_nValue')), u('m_bIncrement') & 0xFF, u('m_dwFlags'),
                   u('m_targetId'), u('m_sourceId')]

    m.add_stub({'name': 'AddMessage', 'kind': 'code', 'addr': addrs['addmessage_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': addmessage})
    m.add_stub({'name': 'rand', 'kind': 'code', 'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'action': lambda _m, a: (inp.get('rand', 12345), [])})
    m.at_end.append(lambda: ['action value',
                             lib_model._signed(lib.u32(this + cur + act['m_specificID']))])
    return m
