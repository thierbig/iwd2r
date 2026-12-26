"""Shared fixture of the CGameEffect handler cases: `BOOL ApplyEffect(this,
CGameSprite*)`, __thiscall ret 4.

CGameEffect (0x190 bytes) and CGameSprite have the same layout in the exe and
in ours, so both blocks are planted at the exe's offsets and compared byte for
byte after the run.  `check()` proves the sprite part of that claim against the
build PDB before anything runs.

A case names what the handler reaches beyond the two blocks through STUBS
groups; everything else (bitset helpers, the AdjustXXX members) really runs on
both sides.  An input set holds:

    eff     {effect field name: value}        fields in EFF
    spr     {(block, stat offset, size): value}, block in BLOCK
    fill    a byte pattern for the four stat blocks (default a ramp that gives
            every field its own value, so a store to a neighbour shows)
"""
import struct

THIS_SIZE = 0x190
SPRITE_SIZE = 0x7200

EFF = {'m_effectID': 0x0C, 'm_spellLevel': 0x14, 'm_effectAmount': 0x18,
       'm_dwFlags': 0x1C, 'm_durationType': 0x20, 'm_duration': 0x24,
       'm_res0': 0x2C, 'm_res1': 0x30, 'm_special': 0x44, 'm_flags': 0x58,
       'm_target_x': 0x84, 'm_target_y': 0x88, 'm_casterLevel': 0xC4,
       'm_secondaryType': 0xCC, 'm_sourceID': 0x10C, 'm_done': 0x110,
       'm_forceRepass': 0x114}

# CGameSprite: the creature header and the three CDerivedStats blocks.
BLOCK = {'sprite': 0, 'base': 0x5A4, 'derived': 0x920, 'temp': 0x1778, 'bonus': 0x25D0}
MEMBER = {'base': 'm_baseStats', 'derived': 'm_derivedStats',
          'temp': 'm_tempStats', 'bonus': 'm_bonusStats'}
SPRITE_ID, SPRITE_ANIM, SPRITE_ICONS = 0x5C, 0x50F0, 0x7130

T, C = 'thiscall', 'cdecl'
ADD_MESSAGE = '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'
# name: (exe address, our symbol, convention, stack args, spec)
STUBS = {
    'assert': {
        'UtilAssert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', C, 4,
                       {'arg_masks': [0, 0, 0, 0]}),
    },
    'icon': {
        'Find': (0x7FB41A, None, T, 2, {'inline_ok': True}),
        'AddTail': (0x7FBE4E, '?AddTail@CPortraitIconList@@QAEPAU__POSITION@@PAH@Z', T, 1, {}),
        # exe 0x5AF4E0 reads one stack arg and is `ret 4`; the second push the
        # caller does (the `push 1` at 0x4B5852) belongs to the following
        # UpdatePortrait call - VC6 pre-pushes an argument across the call.
        'GetCharacterPortraitNum': (0x5AF4E0, '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z',
                                    T, 1, {'ret': 3}),
        # void CInfGame::UpdatePortrait(SHORT nPortrait, DWORD dwPanelId), ret 8
        'UpdatePortrait': (0x5AF360, '?UpdatePortrait@CInfGame@@QAEXFI@Z',
                           T, 2, {'arg_masks': [None, 0xFFFF, None]}),
    },
    # a plain CPtrList::AddTail in ours; the exe's is stubbed by 'icon'
    'projectiles': {
        'AddTailRaw': (None, '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z', T, 1,
                       {'name': 'AddTail'}),
    },
    'color': {
        'AddColorEffect': (0x4A4EF0, '?AddColorEffect@CGameEffect@@QAEXPAVCGameSprite@@EEEE@Z',
                           T, 5, {'arg_masks': [None, None, 0xFF, 0xFF, 0xFF, 0xFF]}),
    },
    'display': {
        'DisplayStringRef': (0x4A4D10, '?DisplayStringRef@CGameEffect@@QAEXPAVCGameSprite@@I@Z',
                             T, 2, {}),
    },
    'feat': {
        'sub_763150': (0x763150, '?sub_763150@CGameSprite@@QAEHI@Z', T, 1, {}),
        'sub_726270': (0x726270, '?sub_726270@CGameSprite@@QAEHI@Z', T, 1, {}),
        'FeedBack': (0x7349A0, '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z', T, 7,
                     {'arg_masks': [None, 0xFFFF] + [None] * 6}),
    },
    'special': {
        'RemoveSpecialAbility': (0x71BC60, '?RemoveSpecialAbility@CGameSprite@@QAEXABVCResRef@@@Z',
                                 T, 1, {}),
    },
    'isdead': {
        'IsDead': (0x5851D0, '?IsDead@IcewindMisc@@SAEPAVCGameSprite@@@Z', C, 1, {}),
    },
    'share': {
        'GetShare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z',
                     T, 4, {'arg_masks': [0, None, 0xFF, None, None]}),
        'ReleaseShare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z',
                         T, 3, {'arg_masks': [0, None, 0xFF, None]}),
    },
    'message': {
        'new': (0x7FC95B, '??2@YAPAXI@Z', C, 1, {'action': 'bump_new'}),
        'AddMessage': (0x4F7500, ADD_MESSAGE, T, 2, {'arg_masks': [0, None, None]}),
    },
    'damage': {
        'sub_585380': (0x585380, '?sub_585380@IcewindMisc@@SAPAVCGameEffect@@PAVCGameObject@@IIHEI@Z',
                       C, 6, {'action': lambda mc, raw: (mc._bump(THIS_SIZE), None),
                              'arg_masks': [None] * 4 + [0xFF, None]}),
    },
    'decode': {
        'delete': (0x7FC984, '??3@YAXPAXI@Z', C, 1, {}),
        # static cdecl, 4 params (Item_effect_st*, const CPoint&, int,
        # const CPoint&): the exe call sites (0x4ba7d7/0x4ba886/0x4bb079 in
        # CGameEffectHitPointsOnDeath) push exactly four; nargs=5 read a dead
        # stack dword into the call record and diverged from ours.
        'DecodeEffect': (0x48C800, '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z',
                         C, 4, {'action': lambda mc, raw: (
                             0x5000 + mc.uc.mem_read(raw[0], 1)[0],
                             [bytes(mc.uc.mem_read(raw[0], 0x30)).hex()]
                             + [mc._norm(v) for v in raw[1:]])}),
    },
    'text': {
        'GetProtagonist': (0x5BFC40, '?GetProtagonist@CInfGame@@QAEHXZ', T, 0,
                           {'ret': 0x55, 'arg_masks': [0]}),
        'GetNameRef': (0x71F820, '?GetNameRef@CGameSprite@@QAEIXZ', T, 0, {'ret': 0x1234}),
        'DisplayTextRef': (0x43E0E0, '?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z', T, 7,
                           {'arg_masks': [0] + [None] * 7}),
    },
    'removeall': {
        'RemoveAllOfType': (0x4C4260, '?RemoveAllOfType@CGameEffect@@QAEXPAVCGameSprite@@GH@Z',
                            T, 3, {'arg_masks': [None, None, 0xFFFF, None]}),
    },
}


def case(exe, cls, groups=(), name='ApplyEffect', sig='UAEHPAVCGameSprite@@@Z',
         returns='u32', extra=None, vptr_norm=False,
         this_size=THIS_SIZE):
    ex = {}
    for g in groups:
        for n, (orig, ours, _c, _n, _s) in STUBS.get(g, {}).items():
            if orig:
                ex[n + '_orig'] = orig
            if ours:
                ex[n + '_ours'] = ('map', ours)
    if 'icon' in groups or 'chitin' in groups or 'chitin_orig' in (extra or {}):
        ex['chitin_orig'] = 0x8CF6DC
        ex['chitin_ours'] = ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')
    ex.update(extra or {})
    out = {
        'name': f'{cls}::{name}', 'short': f'{cls}::{name}', 'exe': exe,
        'ours': ('map', f'?{name}@{cls}@@{sig}'), 'convention': 'thiscall',
        'this_class': None, 'this_size': this_size, 'members': (),
        'field_mapped': False, 'returns': returns, 'extra': ex,
        'groups': tuple(g for g in groups if g in STUBS),
    }
    if vptr_norm:
        out['vptr_norm'] = True
    return out


_checked = set()


def check(ctx_pdb):
    """The sprite offsets above are ours too, or the case says so."""
    if ctx_pdb in _checked:
        return
    import layout
    spr = layout.our_offsets(ctx_pdb, 'CGameSprite')
    want = {MEMBER[b]: BLOCK[b] for b in MEMBER}
    want.update({'m_animation': SPRITE_ANIM - 4, 'm_portraitIcons': SPRITE_ICONS})
    for member, off in want.items():
        assert spr[member][0] == off, (member, hex(spr[member][0]), hex(off))
    _checked.add(ctx_pdb)


def build(case_, side, inp, pe, addrs, vt_this=None, vt_sprite=None, anim=None,
          sprite_size=SPRITE_SIZE, more=None):
    """vt_*: {slot: stub spec} for virtual calls on the effect, the sprite and
    the sprite's animation object.  more: [(name, value)] stack arguments after
    the sprite."""
    from machine import BLK_LO, BLK_PTR, HEAP_LO, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if side == 'ours':
        from pathlib import Path
        check(Path(pe.path).with_suffix('.pdb'))
    this = blk_alloc(THIS_SIZE)
    sprite = blk_alloc(sprite_size)
    extra = [(n, blk_alloc(4), 4, 'val') for n, _v in more or ()]
    m = Machine(side, pe, addrs[side], case_['convention'], this, THIS_SIZE,
                [('pSprite', sprite, sprite_size, 'ref')] + extra)
    for n, v in more or ():
        m.set_arg(n, 0, struct.pack('<I', v & 0xFFFFFFFF))

    fill = inp.get('fill')
    for b, size in (('base', 0x37C), ('derived', 0x188), ('temp', 0x188), ('bonus', 0x188)):
        if fill is None:
            # one small value per WORD, different in every block
            seed = BLOCK[b] >> 4
            data = b''.join(struct.pack('<H', (seed + 3 * i) % 89 + 1) for i in range(size // 2))
        else:
            data = bytes([fill]) * size
        if b != 'base' and inp.get('clear_bits', True):
            data = data[:0xEC] + b'\0' * 0x24 + data[0x110:]     # spell states, visual effects
        m.set_arg('pSprite', BLOCK[b], data)
    m.set_arg('pSprite', SPRITE_ID, struct.pack('<I', 0x77))
    for (b, off, size), v in inp.get('spr', {}).items():
        m.set_arg('pSprite', BLOCK[b] + off,
                  (v & ((1 << (8 * size)) - 1)).to_bytes(size, 'little'))
    for name, v in inp.get('eff', {}).items():
        m.set_this(EFF[name], struct.pack('<I', v & 0xFFFFFFFF))

    slot = [0]

    def vtable(owner, table):
        vt = m._bump(0x200)
        for off, spec in table.items():
            magic = STUB_PAGE + 0x800 + 0x10 * slot[0]
            slot[0] += 1
            m.uc.mem_write(vt + off, struct.pack('<I', magic))
            m.add_stub(dict({'kind': 'code', 'addr': magic, 'conv': 'thiscall'}, **spec))
        m.uc.mem_write(owner, struct.pack('<I', vt))
    # both sides bump the same blocks in the same order: equal addresses
    if vt_this:
        vtable(this, vt_this)
    if vt_sprite:
        vtable(sprite, vt_sprite)
    if anim:
        obj = m._bump(0x20)
        vtable(obj, anim)
        m.set_arg('pSprite', SPRITE_ANIM, struct.pack('<I', obj))

    m.game = None
    if 'chitin_' + side in addrs:
        game = m._bump(0x4C00)
        if side == 'orig':
            gap = 0x1C54
        else:
            import layout
            from pathlib import Path
            gap = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(game + 0x10, struct.pack('<I', game))
        m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', game + 0x10 - gap))
        m.game = game

    for g in case_['groups']:
        for n, (_o, _u, conv, nargs, spec) in STUBS[g].items():
            if n + '_' + side not in addrs:
                continue
            m.add_stub(dict({'name': n, 'kind': 'code', 'addr': addrs[n + '_' + side],
                             'conv': conv, 'nargs': nargs,
                             'pop': 0 if conv == 'cdecl' else 4 * nargs,
                             'default': {'ret': spec.get('ret', 0)}},
                            **{k: v for k, v in spec.items() if k != 'ret'}))
            if 'action' in spec:
                m.stubs[addrs[n + '_' + side]].pop('default')
    return m


def plant_list(m, block, off, nodes):
    """A CPtrList of [(node address, value)] in the argument block: m_pNodeHead,
    m_pNodeTail, m_nCount at +4, nodes {next, prev, data}."""
    if not nodes:
        return
    for k, (node, value) in enumerate(nodes):
        nxt = nodes[k + 1][0] if k + 1 < len(nodes) else 0
        prv = nodes[k - 1][0] if k else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, value))
    m.set_arg(block, off + 4, struct.pack('<III', nodes[0][0], nodes[-1][0], len(nodes)))


def source(m, addrs, side, rc):
    """GetShare hands out a planted object with id 0x99 (or fails with rc)."""
    obj = m._bump(0x100)
    m.uc.mem_write(obj + SPRITE_ID, struct.pack('<I', 0x99))
    m.stubs[addrs['GetShare_' + side]]['default'] = (
        {'ret': rc} if rc else {'ret': 0, 'writes': [(2, [obj])]})


def get_pos():
    def action(m, raw):
        p = m._bump(8)
        m.uc.mem_write(p, struct.pack('<ii', 111, 222))
        return p, ['GetPos']
    return dict(name='GetPos', nargs=0, pop=0, action=action)


def get_ai_type():
    """GetAIType: an object type whose bytes tell its fields apart."""
    def action(m, raw):
        return m.ai_type, None
    return dict(name='GetAIType', nargs=0, pop=0, action=action)


def cast_message(m, addrs, side, pe, res, actee=False):
    """CastSpell's surroundings: working CStrings, a live object type and an
    AddMessage that records the action it is given by content (with actee, also
    the bytes and the instance of the action's target)."""
    import lib_model
    lib = lib_model.Lib(m, side, addrs)
    m.set_this(EFF['m_res0'], res.ljust(8, b'\0'))
    if side == 'orig':
        act, aid, spec, s1, dest, tgt, src = 0xC, 0, 0xB6, 0xC2, 0xCA, 4, 8
        who, inst = 0x3E, 0xA
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        a = layout.our_offsets(pdb, 'CAIAction')
        msg = layout.our_offsets(pdb, 'CMessageInsertAction')
        act = msg['m_action'][0]
        aid, spec, s1, dest = (a[n][0] for n in ('m_actionID', 'm_specificID', 'm_string1', 'm_dest'))
        tgt, src = msg['m_targetId'][0], msg['m_sourceId'][0]
        who = a['m_acteeID'][0]
        inst = layout.our_offsets(pdb, 'CAIObjectType')['m_nInstance'][0]
    ot = m._bump(0x40)
    m.uc.mem_write(ot, struct.pack('<I', lib.empty) + bytes(range(1, 0x39)))
    m.ai_type = ot

    def add_message(mc, raw):
        p = raw[1]
        rd = lambda off, n: int.from_bytes(mc.uc.mem_read(p + off, n), 'little')
        return 0, [f'target={rd(tgt, 4):#x}', f'source={rd(src, 4):#x}',
                   f'action={rd(act + aid, 2)}', f'specific={rd(act + spec, 4)}',
                   f'dest={rd(act + dest, 4):#x},{rd(act + dest + 4, 4):#x}',
                   f'spell={lib.get(p + act + s1)!r}', raw[2]] + (
                       [f'actee={rd(act + who + 4, 4):#x}/{rd(act + who + inst, 4):#x}'] if actee else [])
    m.add_stub({'name': 'AddMessage', 'kind': 'code', 'addr': addrs['AddMessage_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': add_message})


def game_offset(pe, side, exe_off, *path):
    """A CInfGame field: the exe's offset, or ours through the build PDB."""
    if side == 'orig':
        return exe_off
    import layout
    from pathlib import Path
    return layout.nested_offset(Path(pe.path).with_suffix('.pdb'), 'CInfGame', path)


# ---------------------------------------------------------------- scalar sets

def scalar_sets(base=(), derived=(), temp=(), flags=(0, 1, 2)):
    """Every type of a 'change a number' effect, permanent and timed, with
    amounts that tell a byte from a signed word from a dword.  base / derived /
    temp: {offset: size} of the fields the handler reads, given values that
    make a percentage visible."""
    sets = {}
    amounts = {'5': 5, 'neg20': -20, '90': 90, '150': 150, '200': 200, '300': 300, 'neg1': -1}
    for f in flags:
        for dur, dn in ((1, 'perm'), (0x1000, 'timed')):
            for an, a in amounts.items():
                sets[f'set-f{f}-{dn}-{an}'] = dict(
                    eff=dict(m_effectAmount=a, m_dwFlags=f, m_durationType=dur, m_done=7),
                    spr={**{('base', o, s): 40 for o, s in dict(base).items()},
                         **{('derived', o, s): 30 for o, s in dict(derived).items()},
                         **{('temp', o, s): 60 for o, s in dict(temp).items()}})
    return sets
