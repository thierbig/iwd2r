"""CGameAIBase::ApplyTriggers (exe 0x45D6A0) - void thiscall(), a virtual:
what a creature remembers of the triggers it was sent this turn.

  0x45D6D9  every 900th script turn (game time / 4, unsigned) the reaction
            goes back to 11, as a message
  0x45D746  each pending trigger once: bit 2 of its flags marks it done
  0x45D784  who did it is kept per kind, when it is somebody new, and sent as a
            CMessageSetLastObject: 2 attacked by, 3 help, 6 received order,
            7 said, 0x20 hit by, 0x2F heard
  0x45D79A  attacked by: auto-pause reason 2; also skipped when attacker and
            attacked are both in the party (0x45D809, 0x45D828)
  0x45DA67  hit by: auto-pause reason 4
  0x45DD35  any trigger in the save list also becomes the last trigger, type 0

Compared: the two auto-pause reasons, the portrait lookups, every message by
content, the object fields of the creature and the trigger flags.  CAIObjectType
bodies, the list walk and the message constructors run for real; strings run on
tools/emu/lib_model.py.  'eq-*' alters one field of a remembered object, which
walks the comparison the exe has inlined in each arm; 'eq-*-F+N' alters byte N
of a dword field (0x45D7C8 / 0x45D7E8 compare m_nClassMask and m_nInstance as
whole dwords).  'new-null' makes the n-th operator new answer NULL: the member
is kept and AddMessage(NULL, FALSE) is posted (0x45D714, 0x45DCFF, 0x45DB3C,
0x45DE0D).  Not compared: caller and target of the reaction message, which the
exe writes as the same m_id twice (0x45D6FD / 0x45D6FE), so no set can tell
them apart.
"""
import struct

import lib_model
import script_model

CASE = {
    'name': 'CGameAIBase::ApplyTriggers',
    'short': 'CGameAIBase::ApplyTriggers',
    'exe': 0x45D6A0,
    'ours': ('map', '?ApplyTriggers@CGameAIBase@@UAEXXZ'),
    'convention': 'thiscall', 'this_class': 'CGameAIBase', 'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vtbl_ours': ('map', '??_7CGameAIBase@@6B@'),
        'reaction_orig': 0x8489D0,
        'reaction_ours': ('map', '??_7CMessageUpdateReaction@@6B@'),
        'lastobject_orig': 0x848998,
        'lastobject_ours': ('map', '??_7CMessageSetLastObject@@6B@'),
        'autopause_ours': ('map', '?AutoPause@CGameAIBase@@UAEXI@Z'),
        'addmessage_orig': 0x4F7500,
        'addmessage_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'find_orig': 0x40AA00,
        'find_ours': ('map', '?Find@CAIIdList@@QBEPAVCAIId@@H@Z'),
        **lib_model.extra('cstring', 'mem', 'mem_ours'),
        'm_new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}

# member, exe offset
LAST = {2: ('m_lAttacker', 0x6E), 3: ('m_lHelp', 0x1DA), 6: ('m_lOrderedBy', 0xAE),
        7: ('m_lTalkedTo', 0x28E), 0x20: ('m_lHitter', 0x19E), 0x2F: ('m_lHeard', 0x2CA)}
LAST_TRIGGER = ('m_lTrigger', 0x216)
ID = 0x1234
QUIET = 4                                    # a game time with no reaction message


def trig(tid, cause=b'cause', flags=0, spec=0x333):
    return tid, cause, flags, spec


SETS = {
    'none': dict(trigs=[]),
    # the reaction message
    'time-0': dict(trigs=[], time=0),
    'time-3': dict(trigs=[], time=3),
    'time-3599': dict(trigs=[], time=3599),
    'time-3600': dict(trigs=[], time=3600),
    'time-high': dict(trigs=[], time=0xFFFFFFFC),
    'time-high-hit': dict(trigs=[], time=0x80000000 - 0x80000000 % 3600),
    # (time / 4) % 900 is unsigned (shr / div 0x45D6CD-0x45D6D9): this time
    # is 0 mod 900 unsigned and -424 signed (sar / idiv), so the reaction
    # message is posted (a signed ours would post nothing)
    'time-unsigned': dict(trigs=[], time=0x80000000 + 688 * 4),
    # operator new fails on the reaction message: AddMessage(NULL, FALSE)
    'new-null-reaction': dict(trigs=[], time=3600, new_null=(0,)),
    'new-null-attacked': dict(trigs=[trig(2, b'a')], new_null=(0,)),
    'new-null-hit': dict(trigs=[trig(0x20, b'a')], new_null=(0,)),
    # the first message is made, the second is not
    'new-null-second': dict(trigs=[trig(2, b'a'), trig(3, b'b')], new_null=(1,)),
    'new-null-trigger': dict(trigs=[trig(5)], save=(5,), new_null=(0,)),
    'new-null-all': dict(trigs=[trig(2, b'a'), trig(0x20, b'a'), trig(6, b'a'), trig(7, b'a'),
                                trig(0x2F, b'a'), trig(3, b'a')], save=(2,), time=3600,
                         new_null=tuple(range(8))),
    # flags
    'done': dict(trigs=[trig(2, flags=4), trig(3, flags=0xFFFFFFFF)], save=(2, 3)),
    'other-flags': dict(trigs=[trig(3, flags=0x7FFFFFFB)]),
    # kinds without an arm
    'kind-1': dict(trigs=[trig(1)]), 'kind-4': dict(trigs=[trig(4)]), 'kind-5': dict(trigs=[trig(5)]),
    'kind-0x21': dict(trigs=[trig(0x21)]), 'kind-0x30': dict(trigs=[trig(0x30)]),
    'kind-negative': dict(trigs=[trig(-2)], save=(-2,)),
    # the save list
    'saved': dict(trigs=[trig(5)], save=(5,)),
    'saved-same': dict(trigs=[trig(5)], save=(5,), last_trigger=b'cause'),
    'saved-other': dict(trigs=[trig(3)], save=(3,), last_trigger=b'before'),
    # attacked by, party members
    'attacked-party-attacker': dict(trigs=[trig(2)], portraits=[-1, 2]),
    'attacked-party-victim': dict(trigs=[trig(2)], portraits=[0, -1]),
    'attacked-party-both': dict(trigs=[trig(2)], portraits=[0, 2], save=(2,)),
    # several at once: the same one twice, then somebody new
    'several': dict(trigs=[trig(0x20, b'a'), trig(0x20, b'a'), trig(0x20, b'b'), trig(2, b'a'),
                           trig(6, b'c', flags=4), trig(6, b'd')], save=(2, 6), time=7200),
}
for _t in LAST:
    SETS[f'kind-{_t:#x}'] = dict(trigs=[trig(_t)])
    SETS[f'kind-{_t:#x}-other'] = dict(trigs=[trig(_t, spec=-1)], last=b'before')
    SETS[f'kind-{_t:#x}-same'] = dict(trigs=[trig(_t)], last=b'cause')
    for _f in ('m_nEnemyAlly', 'm_nGeneral', 'm_nRace', 'm_nSubRace', 'm_nClass', 'm_nInstance',
               'm_nSpecific', 'm_nGender', 'm_nAlignment', 'm_nClassMask', 'm_nAvClass',
               'm_SpecialCase', 'm_nLocationType', 'm_sName'):
        SETS[f'eq-{_t:#x}-{_f}'] = dict(trigs=[trig(_t)], last=b'cause', alter=_f)
# bytes 1..3 of the two dword fields: the low-byte sets cannot tell a byte
# compare from the dword compare the exe makes; the same for m_lTrigger
for _f in ('m_nInstance', 'm_nClassMask'):
    for _b in (1, 2, 3):
        for _t in LAST:
            SETS[f'eq-{_t:#x}-{_f}+{_b}'] = dict(trigs=[trig(_t)], last=b'cause', alter=f'{_f}+{_b}')
        SETS[f'saved-eq-{_f}+{_b}'] = dict(trigs=[trig(5)], save=(5,), last_trigger=b'cause',
                                           alter_trigger=f'{_f}+{_b}')


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    # exe offsets; ours from the build
    off = {'m_id': 0x5C, 'pending': 0x432, 'm_lAttackStyle': 0xAA, 'game': 0x1C54, 'msgs': 0x4980,
           'time': 0x1B78, 'save': 0x4A4A, 'tid': 0, 'spec': 2, 'cause': 6, 'flags': 0x42,
           'msg_target': 4, 'msg_source': 8, 'msg_reaction': 0xC, 'msg_object': 0xC,
           'msg_type': 0x48, LAST_TRIGGER[0]: LAST_TRIGGER[1], **dict(LAST.values())}
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai, chitin_o = layout.our_offsets(pdb, 'CGameAIBase'), layout.our_offsets(pdb, 'CBaldurChitin')
        game_o, trig_o = layout.our_offsets(pdb, 'CInfGame'), layout.our_offsets(pdb, 'CAITrigger')
        last_o = layout.our_offsets(pdb, 'CMessageSetLastObject')
        off.update({n: ai[n][0] for n in off if n in ai})
        off.update(
            m_id=layout.our_offsets(pdb, 'CGameObject')['m_id'][0],
            pending=ai['m_pendingTriggers'][0] + layout.our_offsets(pdb, 'CPtrList')['m_pNodeHead'][0],
            game=chitin_o['m_pObjectGame'][0], msgs=chitin_o['m_cMessageHandler'][0],
            save=game_o['m_saveObjectList'][0],
            time=game_o['m_worldTime'][0] + layout.our_offsets(pdb, 'CTimerWorld')['m_gameTime'][0],
            tid=trig_o['m_triggerID'][0], spec=trig_o['m_specificID'][0],
            cause=trig_o['m_triggerCause'][0], flags=trig_o['m_flags'][0],
            msg_target=last_o['m_targetId'][0], msg_source=last_o['m_sourceId'][0],
            msg_object=last_o['m_lAttacker'][0], msg_type=last_o['m_type'][0],
            msg_reaction=layout.our_offsets(pdb, 'CMessageUpdateReaction')['m_nReaction'][0])

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    lib = lib_model.Lib(m, side, addrs)
    objs = script_model.Objects(lib, pe)
    u32 = lib.u32

    chitin, game = lib.big_block(off['msgs'] + 4), lib.big_block(off['save'] + 4)
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['game'], pack('<I', game))
    m.uc.mem_write(game + off['time'], pack('<I', inp.get('time', QUIET)))

    # the creature
    m.set_this(off['m_id'], pack('<I', ID))
    for name in [n for n, _o in LAST.values()] + [LAST_TRIGGER[0]]:
        objs.put_object(this + off[name], b'nobody')
    if inp.get('last'):
        for name, _o in LAST.values():
            objs.put_object(this + off[name], inp['last'])
    if inp.get('last_trigger'):
        objs.put_object(this + off['m_lTrigger'], inp['last_trigger'])
    def alter(name, spec):
        """Xor 0x40 into one byte of field `spec` ('member' or 'member+N') of
        the remembered object at this+off[name]."""
        field, _plus, byte = spec.partition('+')
        if field == 'm_sName':
            lib.put(this + off[name] + objs.at('CAIObjectType', 'm_sName', 0), b'other')
            return
        exe_off = next(o for n, o, _s in script_model.OBJECT if n == field)
        at = this + off[name] + objs.at('CAIObjectType', field, exe_off) + int(byte or 0)
        m.uc.mem_write(at, bytes([m.uc.mem_read(at, 1)[0] ^ 0x40]))

    if inp.get('alter'):
        alter(LAST[inp['trigs'][0][0]][0], inp['alter'])
    if inp.get('alter_trigger'):
        alter('m_lTrigger', inp['alter_trigger'])

    # its pending triggers (CPtrList nodes: next, previous, data)
    trigs = [m._bump(0x60) for _ in inp['trigs']]
    nodes = [blk_alloc(12) for _ in trigs]
    for i, (tid, cause, flags, spec) in enumerate(inp['trigs']):
        m.uc.mem_write(trigs[i] + off['tid'], pack('<h', tid))
        m.uc.mem_write(trigs[i] + off['spec'], pack('<i', spec))
        m.uc.mem_write(trigs[i] + off['flags'], pack('<I', flags))
        objs.put_object(trigs[i] + off['cause'], cause)
        m.uc.mem_write(nodes[i], pack('<III', nodes[i + 1] if i + 1 < len(nodes) else 0,
                                      nodes[i - 1] if i else 0, trigs[i]))
    m.set_this(off['pending'], pack('<I', nodes[0] if nodes else 0))

    def addmessage(_m, a):
        if a[1] == 0:
            return 0, [a[0] == chitin + off['msgs'], a[2], 'NULL']
        kind = {addrs['reaction_' + side]: 'reaction', addrs['lastobject_' + side]: 'last object'}[u32(a[1])]
        rec = [a[0] == chitin + off['msgs'], a[2], kind, u32(a[1] + off['msg_target']),
               u32(a[1] + off['msg_source'])]
        if kind == 'reaction':
            rec.append(u32(a[1] + off['msg_reaction']))
        else:
            rec += [objs.object(a[1] + off['msg_object']), u32(a[1] + off['msg_type']) & 0xFFFF]
        return 0, rec

    portraits = list(inp.get('portraits', [-1, -1]))

    def portrait(_m, a):
        return portraits.pop(0) if portraits else -1, [a[0] == game, hex(a[1])]

    def find(_m, a):
        return int(lib_model._signed(a[1]) in inp.get('save', ())), \
            [a[0] == game + off['save'], lib_model._signed(a[1])]

    def autopause(_m, a):
        return 0, [a[0] == this, a[1]]

    if side == 'orig':
        vtbl = blk_alloc(0xB4)
        m.set_this(0, pack('<I', vtbl))
        where = {'kind': 'iat', 'addr': vtbl + 0xB0}
    else:
        m.set_this(0, pack('<I', addrs['vtbl_ours']))
        where = {'kind': 'code', 'addr': addrs['autopause_ours']}
    m.add_stub({'name': 'AutoPause', **where, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': autopause})
    for name, key, nargs, action in (('AddMessage', 'addmessage', 2, addmessage),
                                     ('GetCharacterPortraitNum', 'portrait', 1, portrait),
                                     ('CAIIdList::Find', 'find', 1, find)):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    # operator new: the calls listed in 'new_null' (0-based) answer NULL
    nulls = set(inp.get('new_null', ()))
    news = []

    def m_new(_m, a):
        k = len(news)
        news.append(k)
        if k in nulls:
            return 0, [a[0], 'NULL']
        ptr, rec = lib.m_new(_m, a)
        return ptr, rec + ['ok']
    if nulls:
        m.add_stub({'name': 'm_new', 'kind': 'code', 'addr': addrs[f'm_new_{side}'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': m_new})

    def after():
        return ['after', [[n, objs.object(this + off[n])]
                          for n in [k for k, _o in LAST.values()] + ['m_lTrigger']]
                + [hex(u32(this + off['m_lAttackStyle']))]
                + [hex(u32(t + off['flags'])) for t in trigs]]
    m.at_end.append(after)
    return m
