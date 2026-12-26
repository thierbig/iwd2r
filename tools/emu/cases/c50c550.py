"""CMessageSpriteUpdate::MarshalMessage (exe 0x50C550) - void thiscall(BYTE**
data, DWORD* size), ret 8: the difference between a creature and what was last
sent about it (CGameSpriteLastUpdate, CGameSprite+0x7432), as a packet.

  0x50C5B1  the target is shared; SHARED (4) and DENIED (5) try again, anything
            else but 0 gives size 0
  0x50C5FB  the area name comes from the live creature ("NO_AREA" without one),
            and so do the portrait icons, into a new array (0x50C64B)
  0x50C6CD  a full update sends every group; it leaves field_85 alone
  0x50C6ED  otherwise each group is compared.  A changed path, destination or
            move scale brings sequence, position and facing along, and so does a
            change to sequence 10, the walk, which is also why position and
            facing alone never count while walking
  0x50C977  the area name travels with any other group, or alone if it changed
  0x50CA70  field_85 is the creature's field_294 as 0 or 1; no group, size 0
  0x50CAAE  the size, asserted to be at most 0x4000 (0x50CC10, unsigned)
  0x50CC2B  the packet; every group sent is stored in the shadow, whose two
            arrays are freed and allocated again

GetShare and ReleaseShare are stubbed and compared.  The CString calls and
operator new/delete run on lib_model, everything else for real, the area's
CResRef included.  Compared by content: the packet (and the bytes after it), the
size, the whole shadow with its two arrays, and the message's own members.
"""
import struct
from pathlib import Path

import lib_model

# name: (message offset, shadow offset from the creature, format, plain value)
FIELDS = {
    'm_nPath': (0x10, 0x7436, '<h', 3), 'm_currPath': (0x12, 0x7438, '<h', 1),
    'm_ptDest': (0x14, 0x743A, '<ii', (700, 800)), 'm_nMoveScale': (0x7E, 0x7442, '<B', 9),
    'm_nSequence': (0x20, 0x7444, '<h', 6), 'm_ptPosition': (0x22, 0x7446, '<ii', (300, 400)),
    'm_nFacing': (0x2A, 0x744E, '<h', 5), 'm_dwState': (0x2C, 0x7450, '<I', 0x80000004),
    'm_nHitPoints': (0x5C, 0x7454, '<h', 44), 'm_nMaxHitPoints': (0x5E, 0x7456, '<h', 55),
    'field_60': (0x60, 0x7458, '<i', 0x1200), 'field_64': (0x64, 0x745C, '<h', 11),
    'field_66': (0x66, 0x745E, '<h', 12), 'field_68': (0x68, 0x7460, '<h', 13),
    'field_6A': (0x6A, 0x7462, '<h', 14), 'm_nACCrushingMod': (0x6C, 0x7464, '<h', -1),
    'm_nACMissileMod': (0x6E, 0x7466, '<h', -2), 'm_nACPiercingMod': (0x70, 0x7468, '<h', -3),
    'm_nACSlashingMod': (0x72, 0x746A, '<h', -4), 'm_nEnemyAlly': (0x7A, 0x7472, '<B', 2),
    'm_nEnemyAllyLive': (0x7B, 0x7473, '<B', 3), 'm_nEnemyAllyStart': (0x7C, 0x7474, '<B', 4),
    'm_bMoralFailure': (0x7D, 0x7475, '<B', 0), 'm_bLevelUp': (0x84, 0x747A, '<B', 0),
    'm_nHPCONBonusTotalOld': (0x80, 0x747C, '<i', 21), 'm_spellStates': (0x30, 0x7480, '<32s', bytes(range(32))),
    'm_nFadeSpeed': (0x54, 0x74A0, '<B', 1), 'm_visualEffects': (0x50, 0x74A2, '<I', 0x000300F0),
    'm_nTranslucent': (0x5A, 0x74A6, '<B', 7), 'm_baseSkills': (0x86, 0x74A8, '<64s', bytes(range(64))),
    'm_skills': (0xC6, 0x74E8, '<64s', bytes(range(64, 128))), 'field_106': (0x106, 0x7528, '<B', 0x66),
}
OTHER = {'msg.m_pPath': 0xC, 'msg.m_sAreaString': 0x1C, 'msg.field_74': 0x74, 'msg.field_76': 0x76,
         'msg.field_85': 0x85, 'msg.field_108': 0x108, 'msg.m_targetId': 4,
         'last.m_pPath': 0x7432, 'last.field_74': 0x746C, 'last.field_76': 0x746E,
         'last.m_sAreaString': 0x7476, 'last.m_bFullUpdateRequired': 0x752A,
         'obj.m_pArea': 0x12, 'obj.m_remotePlayerID': 0x62, 'obj.m_remoteObjectID': 0x66,
         'icons': 0x7134, 'field_294': 0x838, 'area.m_resRef': 0x1F0,
         'chitin.game': 0x1C54, 'game.objects': 0x372C}

CASE = {
    'name': 'CMessageSpriteUpdate::MarshalMessage',
    'short': 'SpriteUpdate::Marshal',
    'exe': 0x50C550,
    'ours': ('map', '?MarshalMessage@CMessageSpriteUpdate@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteUpdate',
    'this_size': 0x140,
    'members': (),
    'field_mapped': True,
    'extra': {
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70, 'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'assert_orig': 0x780C00, 'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        **lib_model.extra('cstring', 'mem', 'mem_ours', without=('c_memset',)),
    },
    'returns': 'void',
}

PATH, ICONS = [0x11, 0x22, 0x33], [5, 6]


def offsets(pdb):
    """Ours, from the build."""
    import layout
    at = lambda cls: {n: o for n, (o, _s) in layout.our_offsets(pdb, cls).items()}
    msg, last, sprite, obj = (at(c) for c in ('CMessageSpriteUpdate', 'CGameSpriteLastUpdate',
                                              'CGameSprite', 'CGameObject'))
    shadow = sprite['m_cLastSpriteUpdate']
    fields = {n: (msg[n], shadow + last[n], f, v) for n, (_m, _s, f, v) in FIELDS.items()}
    other = {}
    for name in OTHER:
        cls, _dot, member = name.partition('.')
        if cls == 'msg':
            other[name] = {**at('CMessage'), **msg}[member]
        elif cls == 'last':
            other[name] = shadow + last[member]
        elif cls == 'obj':
            other[name] = obj[member]
    other['icons'] = sprite['m_portraitIcons'] + at('CPtrList')['m_pNodeHead']
    other['field_294'] = sprite['m_baseStats'] + at('CCreatureFileHeader')['field_294']
    other['area.m_resRef'] = at('CGameArea')['m_resRef']
    other['chitin.game'] = at('CBaldurChitin')['m_pObjectGame']
    other['game.objects'] = at('CInfGame')['m_cObjectArray']
    return fields, other


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    fields, off = FIELDS, OTHER
    if side == 'ours':
        fields, off = offsets(Path(pe.path).with_suffix('.pdb'))
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this, pdata, dwsize = blk_alloc(size), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pdata, 4, 'val' if inp.get('no_data') else 'ref'),
                 ('dwSize', dwsize, 4, 'val' if inp.get('no_size') else 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    lib.quiet.add(0)                                     # delete of NULL
    sprite, area = lib.big_block(0xA000), lib.big_block(0x400)
    chitin, game, wire = lib.big_block(0x2000), lib.big_block(0x4000), lib.big_block(0x8000)
    w32 = lambda a, v: m.uc.mem_write(a, pack('<I', v & 0xFFFFFFFF))

    def array(values, name):
        """An array the function may free; blocks are recorded by name."""
        ptr = m._bump(4 * len(values) or 4)
        m.uc.mem_write(ptr, pack(f'<{len(values)}I', *(v & 0xFFFFFFFF for v in values)))
        lib.blocks[ptr] = name
        return ptr

    # message and shadow agree on everything the set does not change
    msg, last = inp.get('msg', {}), inp.get('last', {})
    path, last_path = msg.get('path', PATH), last.get('path', msg.get('path', PATH))
    icons, last_icons = inp.get('icons', ICONS), last.get('icons', inp.get('icons', ICONS))
    for name, (at_msg, at_last, fmt, plain) in fields.items():
        now = msg.get(name, len(path) if name == 'm_nPath' else plain)
        old = last.get(name, len(last_path) if name == 'm_nPath' else plain)
        for base, at, v in ((this, at_msg, now), (sprite, at_last, old)):
            m.uc.mem_write(base + at, pack(fmt, *(v if isinstance(v, tuple) else (v,))))
    name = inp.get('area', b'AR1000')
    w32(this + off['msg.m_targetId'], 0x4321)
    w32(this + off['msg.m_pPath'], array(path, 'message path') if path else 0)
    w32(this + off['msg.m_sAreaString'], lib.empty)
    w32(this + off['msg.field_76'], array([1], 'icons of an earlier call'))
    m.uc.mem_write(this + off['msg.field_74'], pack('<h', 1))
    m.uc.mem_write(this + off['msg.field_85'], b'\x77')
    w32(this + off['msg.field_108'], 0xEEEEEEEE)
    m.this_init = bytes(m.uc.mem_read(this, size))

    w32(sprite + off['last.m_pPath'], array(last_path, 'shadow path') if last_path else 0)
    w32(sprite + off['last.field_76'], array(last_icons, 'shadow icons') if last_icons else 0)
    m.uc.mem_write(sprite + off['last.field_74'], pack('<h', len(last_icons)))
    w32(sprite + off['last.m_sAreaString'], lib.new_chars(last.get('area', name or b'NO_AREA')))
    w32(sprite + off['last.m_bFullUpdateRequired'], inp.get('full', 0))
    w32(sprite + off['obj.m_pArea'], area if name else 0)
    m.uc.mem_write(area + off['area.m_resRef'], (name or b'').ljust(8, b'\0'))
    w32(sprite + off['obj.m_remotePlayerID'], 0xA1A2A3A4)
    w32(sprite + off['obj.m_remoteObjectID'], 0xB1B2B3B4)
    m.uc.mem_write(sprite + off['field_294'], bytes([inp.get('hide', 0)]))
    nodes = [m._bump(12) for _ in icons]                 # next, previous, data
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, pack('<III', nodes[i + 1] if i + 1 < len(nodes) else 0,
                                  nodes[i - 1] if i else 0, icons[i] & 0xFFFFFFFF))
    w32(sprite + off['icons'], nodes[0] if nodes else 0)

    w32(addrs['gbaldur_' + side], chitin)
    w32(chitin + off['chitin.game'], game)
    m.uc.mem_write(wire, b'\xEE' * 0x4100)
    if not inp.get('no_data'):
        w32(pdata, wire)
    if not inp.get('no_size'):
        w32(dwsize, 0xDDDDDDDD)

    shares = list(inp.get('shares', [0]))

    def share(_m, a):
        code = shares.pop(0)
        w32(a[3], sprite if code == 0 else 0)
        return 0xAB00 | code, [a[0] == game + off['game.objects'], hex(a[1]), a[2] & 0xFF, hex(a[4])]

    def release(_m, a):
        return 0, [a[0] == game + off['game.objects'], hex(a[1]), a[2] & 0xFF, hex(a[3])]

    for title, key, nargs, action in (('GetShare', 'share', 4, share), ('ReleaseShare', 'release', 3, release)):
        m.add_stub({'name': title, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    def resref_text(mach, a):
        # CResRef::GetResRefStr: Format("%.*s", 8, name), where the exe has
        # CopyToString (0x78A9F0) terminate a copy
        assert lib.chars(a[1]) == b'%.*s'
        lib.put(a[0], lib._upto(a[3], a[2]))
        return 0, None

    if side == 'ours':
        m.add_stub({'name': 'Format', 'kind': 'code', 'addr': addrs['s_format_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'action': resref_text})
    else:
        # the exe reads the name through GetBuffer(length), which changes nothing
        m.add_stub({'name': 'GetBuffer', 'kind': 'code', 'addr': addrs['s_getbuffer_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'action': lambda _m, a: (lib.u32(a[0]), None)})
    # line, file and the spelling of the condition are the build's own
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True, 'arg_masks': [0, 0, 0, None]})

    def read(base, at, n):
        return bytes(m.uc.mem_read(base + at, n))

    def longs(ptr, n):
        return struct.unpack(f'<{n}I', m.uc.mem_read(ptr, 4 * n)) if ptr and n > 0 else ()

    def after():
        n = lib.u32(dwsize)
        shadow = [(f, read(sprite, at, struct.calcsize(fmt)).hex())
                  for f, (_m, at, fmt, _v) in fields.items()]
        npath = struct.unpack('<h', read(sprite, fields['m_nPath'][1], 2))[0]
        nicons = struct.unpack('<h', read(sprite, off['last.field_74'], 2))[0]
        return ['after', [n, read(wire, 0, min(n, 0x4000) + 0x10).hex(), shadow, nicons,
                          longs(lib.u32(sprite + off['last.m_pPath']), npath),
                          longs(lib.u32(sprite + off['last.field_76']), nicons),
                          lib.get(sprite + off['last.m_sAreaString']),
                          lib.u32(sprite + off['last.m_bFullUpdateRequired']),
                          lib.get(this + off['msg.m_sAreaString'])]]
    m.at_end.append(after)
    return m


CHANGED = {
    'm_currPath': 2, 'm_ptDest': (701, 800), 'm_nMoveScale': 10, 'm_nSequence': 7,
    'm_ptPosition': (300, 401), 'm_nFacing': 6, 'm_dwState': 4, 'm_nHitPoints': 43,
    'm_nMaxHitPoints': 56, 'field_60': -1, 'm_spellStates': bytes(range(31)) + b'\xFF',
    'm_nFadeSpeed': 0, 'm_visualEffects': 0x800300F0, 'm_nTranslucent': 0,
    'm_baseSkills': b'\x01' + bytes(range(1, 64)), 'm_skills': bytes(range(64, 127)) + b'\0',
    'field_106': 0x67, 'm_nHPCONBonusTotalOld': -21, 'm_bLevelUp': 1, 'm_nEnemyAlly': 200,
    'm_nEnemyAllyLive': 201, 'm_nEnemyAllyStart': 202, 'm_bMoralFailure': 1,
    'field_64': 0x7FFF, 'field_66': 0, 'field_68': -13, 'field_6A': 15, 'm_nACCrushingMod': 0,
    'm_nACMissileMod': 1, 'm_nACPiercingMod': 2, 'm_nACSlashingMod': 3,
}
WALK = {'m_nSequence': 10}
SETS = {
    'unchanged': dict(),
    'unchanged-hiding': dict(hide=1),
    # one member at a time
    **{f'only-{n}': dict(msg={n: v}) for n, v in CHANGED.items()},
    'only-dest-y': dict(msg={'m_ptDest': (700, 801)}),
    'only-position-x': dict(msg={'m_ptPosition': (-300, 400)}),
    'only-spell-state-0': dict(msg={'m_spellStates': b'\x01' + bytes(range(1, 32))}),
    'everything': dict(msg=dict(CHANGED), hide=0x80),
    # the target
    'retry': dict(shares=[4, 5, 4, 0], msg={'m_nHitPoints': 1}),
    'no-target': dict(shares=[2]), 'deleted-target': dict(shares=[4, 3]), 'bad-index': dict(shares=[1]),
    # the area
    'area-changed': dict(last=dict(area=b'AR2000')), 'area-first-time': dict(last=dict(area=b'')),
    'area-case': dict(last=dict(area=b'ar1000')),
    'no-area': dict(area=None), 'no-area-changed': dict(area=None, last=dict(area=b'AR1000')),
    'area-eight': dict(area=b'ABCDEFGH', last=dict(area=b'ABCDEFG')),
    'area-empty': dict(area=b'\0', last=dict(area=b'AR1000')),
    # the path
    'path-content': dict(last=dict(path=[0x11, 0x22, 0x34])),
    'path-shorter': dict(last=dict(path=PATH + [0x44])),
    'path-longer': dict(last=dict(path=PATH[:2])),
    'path-gone': dict(msg=dict(path=[]), last=dict(path=PATH)),
    'path-gone-before': dict(msg=dict(path=[]), last=dict(path=[])),
    'path-new': dict(last=dict(path=[])), 'path-hiding': dict(last=dict(path=[]), hide=1),
    # walking
    'walk-starts': dict(msg=WALK),
    'walk-starts-elsewhere': dict(msg=dict(WALK, m_ptPosition=(1, 2), m_nFacing=9)),
    'walk-ends': dict(last=WALK),
    'walk-on': dict(msg=dict(WALK, m_ptPosition=(1, 2), m_nFacing=9), last=WALK),
    'walk-on-new-path': dict(msg=dict(WALK, m_ptPosition=(1, 2), path=[9]), last=dict(WALK, path=PATH)),
    # the portrait icons
    'icons-content': dict(last=dict(icons=[5, 7])), 'icons-more': dict(icons=[5, 6, -1], last=dict(icons=[5, 6])),
    'icons-gone': dict(icons=[], last=dict(icons=[5])), 'icons-none': dict(icons=[], last=dict(icons=[])),
    'icons-new': dict(icons=[8], last=dict(icons=[])),
    # a full update
    'full': dict(full=1), 'full-hiding': dict(full=1, hide=1),
    'full-changed': dict(full=1, msg=dict(CHANGED), last=dict(area=b'', path=[], icons=[])),
    'full-empty': dict(full=1, msg=dict(path=[]), icons=[], area=None),
    # the size limit: 4 * n + name + 39 bytes
    'size-limit': dict(area=b'A', msg=dict(path=list(range(4086))), last=dict(path=[])),
    'size-over': dict(area=b'AB', msg=dict(path=list(range(4086))), last=dict(path=[])),
    # the assert at the top
    'no-data': dict(no_data=1), 'no-size': dict(no_size=1),
}
