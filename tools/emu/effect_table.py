"""Common surroundings of the CGameEffect family: one table of the engine
functions the handlers call, one builder, one generator of input sets.

The cases built on it differ only in the class and the inputs:

    CASE = t.case(0x4A74B0, 'CGameEffectCON')
    build = t.builder(CASE)
    SETS = t.grid(flags=(0, 1, 2, 9), amounts=(5, -20, 300))

Every callee in CALLS is hooked on both sides whenever ours has it out of line,
and records its arguments by content (a resref as its text, an effect's stores
through the final state of the heap).  A call one side makes and the other does
not is a DIFF.  The function under test is never hooked, and code that is not
in the table (bitsets, the AdjustXXX members, constructors) really runs.

effect_fixture.py explains the two planted blocks, the effect and the sprite.
This module adds: working CStrings (lib_model), a game and a g_pBaldurChitin /
g_pChitin with the fields the handlers read, and vtables for the effect, the
sprite and its animation.  An input set may hold

    eff, spr, fill   as in effect_fixture.py
    raw     {offset: (size, value)} in the effect
    sraw    {offset: (size, value)} in the sprite
    res     8 bytes of m_res
    game    {name: value}: fields in GAME / CHITIN
    ret     {callee name: value, or list of values used in turn}
"""
import itertools
import struct

import effect_fixture as fx
import lib_model

T, C = 'thiscall', 'cdecl'
SPRITE_SIZE = 0x9D18

def without_pointers(block):
    """The sprite's bytes with the cells whose values differ by build zeroed."""
    block = bytearray(block)
    for off in (0, fx.SPRITE_ANIM, 0x12, *TYPES):
        block[off:off + 4] = b'\0' * 4
    return bytes(block)


# --- argument decoders -----------------------------------------------------


def _b(m, a):
    return a & 0xFF


def _w(m, a):
    return a & 0xFFFF


def _i(m, a):
    return m._norm(a)


def _x(m, a):
    return None                          # `this` of an engine singleton


def _ref(m, a):
    return bytes(m.uc.mem_read(a, 8)).split(b'\0')[0].decode('latin-1')


def _pt(m, a):
    return list(struct.unpack('<ii', m.uc.mem_read(a, 8)))


def _str(m, a):
    return m.lib.get(a)


def _strv(m, a):
    """A CString passed by value: the argument is the object."""
    return m.lib.get_ptr(a)


def _item(m, a):
    """ITEM_EFFECT without the resref, which several handlers leave unset."""
    d = bytes(m.uc.mem_read(a, 0x30))
    return (d[:0x14] + b'\0' * 8 + d[0x1C:]).hex()


def _int(m, a):
    return struct.unpack('<i', m.uc.mem_read(a, 4))[0]


def _addr(m, a):
    return hex(a - m.pobj) if m.pobj <= a < m.pobj + SPRITE_SIZE else m._norm(a)


# name: (exe address, our symbol, convention, decoders (this first), default return)
CALLS = {
    'UtilAssert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', C, (_x,) * 4, 0),
    'IconFind': (0x7FB41A, None, T, (_addr, _i, _i), 0),
    # one CPtrList::AddTail in the exe, two names in ours
    'AddTail': (0x7FBE4E, '?AddTail@CPortraitIconList@@QAEPAU__POSITION@@PAH@Z', T, (_addr, _i), 0),
    'AddTail#2': (None, '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z', T, (_addr, _i), 0),
    'GetCharacterPortraitNum': (0x5AF4E0, '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z', T, (_i, _i), 3),
    'UpdatePortrait': (0x5AF360, '?UpdatePortrait@CInfGame@@QAEXFI@Z', T, (_i, _w, _i), 0),
    'AddColorEffect': (0x4A4EF0, '?AddColorEffect@CGameEffect@@QAEXPAVCGameSprite@@EEEE@Z', T,
                       (_i, _i, _b, _b, _b, _b), 0),
    'HasFeat': (0x763150, '?sub_763150@CGameSprite@@QAEHI@Z', T, (_i, _i), 1),
    'FeatRank': (0x726270, '?sub_726270@CGameSprite@@QAEHI@Z', T, (_i, _i), 1),
    'FeedBack': (0x7349A0, '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z', T, (_i, _w) + (_i,) * 6, 0),
    'GetNameRef': (0x71F820, '?GetNameRef@CGameSprite@@QAEIXZ', T, (_i,), 0x1234),
    'DisplayTextRef': (0x43E0E0, '?DisplayTextRef@CBaldurMessage@@QAEHIIIIHHH@Z', T, (_x,) + (_i,) * 7, 0),
    'ListRemoveAllOfType': (0x4C08E0, '?RemoveAllOfType@CGameEffectList@@QAEXPAVCGameSprite@@GPAU__POSITION@@H@Z',
                            T, (_addr, _i, _w, _i, _i), 0),
    'RemoveAllEffects': (0x4C0990, '?RemoveAllEffectsIgnoreMoreThenPermanent@CGameEffectList@@QAEXPAU__POSITION@@HHEE@Z',
                         T, (_addr, _i, _i, _i, _b, _b), 0),
    'RemoveSpecialAbility': (0x71BC60, '?RemoveSpecialAbility@CGameSprite@@QAEXABVCResRef@@@Z', T, (_i, _ref), 0),
    'AddSpecialAbility': (0x71B9C0, '?AddSpecialAbility@CGameSprite@@QAEXABVCResRef@@H@Z', T, (_i, _ref, _i), 0),
    'UnequipAll': (0x71B460, '?UnequipAll@CGameSprite@@QAEXH@Z', T, (_i, _i), 0),
    'EquipAll': (0x71B5E0, '?EquipAll@CGameSprite@@QAEXH@Z', T, (_i, _i), 0),
    'Unequip': (0x71B7A0, '?Unequip@CGameSprite@@QAEXF@Z', T, (_i, _w), 0),
    'Equip': (0x71B770, '?Equip@CGameSprite@@QAEXF@Z', T, (_i, _w), 0),
    'ItemUnequip': (0x4E8DF0, '?Unequip@CItem@@QAEXPAVCGameSprite@@HHH@Z', T, (_i,) * 5, 0),
    'AddDisposableItem': (0x5BF4B0, '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z', T, (_i, _i), 0),
    'EquipMostDamagingMelee': (0x75DFD0, '?EquipMostDamagingMelee@CGameSprite@@QAEFXZ', T, (_i,), 0),
    'StartSpriteEffect': (0x708280, '?StartSpriteEffect@CGameSprite@@QAEXEEEE@Z', T, (_i, _b, _b, _b, _b), 0),
    'DropPath': (0x6FF2F0, '?DropPath@CGameSprite@@QAEXXZ', T, (_i,), 0),
    'sub_761650': (0x761650, '?sub_761650@CGameSprite@@QAEXXZ', T, (_i,), 0),
    'SetColorRange': (0x765BD0, '?SetColorRange@CGameSprite@@QAEXE@Z', T, (_i, _b), 0),
    'Roll': (0x5845D0, '?Roll@IcewindMisc@@SAHHH@Z', C, (_i, _i), (5, 6, 7)),
    'UtilRandInt': (0x780C80, '?UtilRandInt@CUtil@@SAHHH@Z', C, (_i, _i), (2, 0, 3, 1)),
    'rand': (0x7E8160, '?iwd2r_rand@@YAHXZ', C, (), (0x4D3B, 0x29, 0x7FFF)),
    'PlaySound': (0x4A2E40, '?PlaySoundA@CGameEffect@@QAEXABVCResRef@@PAVCGameSprite@@@Z', T, (_i, _ref, _i), 0),
    'ReadyMovie': (0x68E6E0, '?ReadyMovie@CScreenWorld@@QAEEABVCResRef@@E@Z', T, (_x, _ref, _b), 0),
    'ResolveMovieFileName': (0x43F060, '?ResolveMovieFileName@CBaldurProjector@@QAEHABVCResRef@@AAVCString@@@Z',
                             T, (_i, _ref, _str), 1),
    'SetSequence': (0x707230, '?SetSequence@CGameSprite@@QAEXF@Z', T, (_i, _w), 0),
    'Animate': (0x728560, '?Animate@CGameSprite@@QAEHXZ', T, (_i,), 1),
    'SetAreaExplored': (0x553740, '?SetAreaExplored@CVisibilityMap@@QAEXXZ', T, (_i,), 0),
    'Icewind586B70': (0x586BD0, '?Instance@Icewind586B70@@SAPAV1@XZ', C, (), 0x55),
    'sub_586DC0': (0x586DC0, '?sub_586DC0@Icewind586B70@@QAEXPAVCGameSprite@@@Z', T, (_i, _i), 0),
    'sub_75F3D0': (0x75F3D0, '?sub_75F3D0@CGameSprite@@QAEFH@Z', T, (_i, _i), 0),
    'UpdateState': (0x589100, '?UpdateState@CInfButtonArray@@QAEXXZ', T, (_i,), 0),
    'JumpToArea': (0x766140, '?JumpToArea@CGameSprite@@QAEFVCString@@ABVCPoint@@FF@Z', T,
                   (_i, _strv, _pt, _w, _w), 0),
    'JumpToPoint': (0x745950, '?JumpToPoint@CGameSprite@@QAEFVCPoint@@H@Z', T, (_i,) * 4, 0),
    'SetIdleSequence': (0x707170, '?SetIdleSequence@CGameSprite@@QAEXXZ', T, (_i,), 0),
    'sub_7204C0': (0x7204C0, '?sub_7204C0@CGameSprite@@QAEXXZ', T, (_i,), 0),
    'RemoveObject': (0x548020, '?RemoveObject@CSearchBitmap@@QAEXABVCPoint@@EEHAAE@Z', T,
                     (_i, _pt, _b, _b, _i, _addr), 0),
    'AddObject': (0x547E60, '?AddObject@CSearchBitmap@@QAEXABVCPoint@@EEHAAE@Z', T,
                  (_i, _pt, _b, _b, _i, _addr), 0),
    'SetAnimationType': (0x6A1800, '?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z', C, (_w, _addr, _w), 0),
    'CreateEffectStun': (0x585B80, '?CreateEffectStun@IcewindMisc@@SAPAVCGameEffect@@PAVCGameObject@@IEI@Z', C,
                         (_i, _i, _b, _i), 'effect'),
    'FeedBackImmune': (0x4C4330, '?FeedBackImmuneToResource@CGameEffect@@SAXPAVCGameSprite@@ABVCResRef@@@Z', C,
                       (_i, _ref), 0),
    'GetShare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T,
                 (_i, _i, _b, _x, _i), 'share'),
    'ReleaseShare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z', T, (_i, _i, _b, _i), 0),
    'GetDeny': (0x599C70, '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T,
                (_i, _i, _b, _x, _i), 'share'),
    'ReleaseDeny': (0x59A010, '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z', T, (_i, _i, _b, _i), 0),
    'IsEnemyNearby': (0x584EF0, '?IsEnemyNearby@IcewindMisc@@SAEPAVCGameSprite@@@Z', C, (_i,), (0, 1)),
    'SetDirection': (0x706C80, '?SetDirection@CGameSprite@@QAEXF@Z', T, (_i, _w), 0),
    'MessageEquipment': (0x50B510, '??0CMessageSpriteEquipment@@QAE@PAVCGameSprite@@HH@Z', T, (_i,) * 4, 'this'),
    'DecodeEffect': (0x48C800, '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z', C,
                     (_item, _pt, _i, _pt), 'effect'),
    'AddMessage': (0x4F7500, fx.ADD_MESSAGE, T, (_x, _i, _i), 0),
    'CItem': (0x4E7E90, '??0CItem@@QAE@VCResRef@@GGGHI@Z', T, (_i,) * 8, 'this'),
    'CSound': (0x7A8BB0, '??0CSound@@QAE@XZ', T, (_i,), 'this'),
    'AIScriptRead': (0x40F160, '?Read@CAIScript@@QAEXVCResRef@@H@Z', T, (_i,) * 4, 0),
    'EffectTextGetAt': (0x403340, '?GetAt@C2DArray@@QBEABVCString@@ABV2@0@Z', T, (_i, _str, _str), 'cell'),
    # std::set<int>::insert, one per element type in ours
    'SetInsert': (0x448DD0, '??$insert@$0A@$0A@@?$_Tree@V?$_Tset_traits@HU?$less@H@std@@V?$allocator@H@2@$0A@@std@@@std@@'
                            'QAE?AU?$pair@V?$_Tree_const_iterator@V?$_Tree_val@U?$_Tree_simple_types@H@std@@@std@@@std@@'
                            '_N@1@$$QAH@Z', T, (_addr, _x, _int), 0),
    'FindKey': (0x78B410, '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z', T,
                (_i, _ref, _i, _i), 1),
}

# virtual calls: {slot: (name, decoders, default return)}
VT_EFFECT = {0x04: ('Copy', (_i,), 'effect'), 0x1C: ('UsesDice', (_i,), 0)}
VT_SPRITE = {0x04: ('GetObjectType', (_i,), 0x31),
             0x10: ('GetAIType', (_i,), 'aitype'), 0x1C: ('GetPos', (_i,), 'pos'),
             0x6C: ('ClearActions', (_i, _i), 0), 0x78: ('AddEffect', (_i, _i, _b, _i, _i), 0),
             0x94: ('SetScript', (_i, _w, _i), 0), 0xBC: ('SetAIType', (_i, 'aitype', _i, _i), 0),
             0xC0: ('ResetAITypeLive', (_i,), 0)}
VT_ANIM = {0x00: ('AnimDelete', (_i, _i), 0), 0x3C: ('GetListType', (_i,), 1),
           0x40: ('GetMoveScale', (_i,), 9), 0x44: ('SetMoveScale', (_i, _b), 0),
           0x48: ('ResetMoveScale', (_i,), 0), 0x4C: ('GetMoveScaleDefault', (_i,), 13),
           0x5C: ('GetPersonalSpace', (_i,), 3), 0x9C: ('SetColorEffect', (_i, _b, _b, _i, _b), 0),
           0xA0: ('SetColorEffectAll', (_i, _b, _i, _b), 0)}
VT_OTHER = {0x00: ('Delete', (_i, _i), 0), 0x04: ('Copy', (_i,), 'effect')}
VT_SOURCE = {**VT_OTHER, 0x1C: ('SourcePos', (_i,), 'pos2')}
VT_ENGINE = {0xD0: ('GetSelectedCharacter', (_i,), 3)}

# fields of the game and of the main object, the same offsets in both builds
GAME = {'text_level': (0x4442, 1, 8), 'in_load_game': (0x1B82, 1, 0), 'in_load_area': (0x1B83, 1, 0),
        'time': (0x1B78, 4, 5000), 'cutscene': (0x43E6, 4, 0)}
CHITIN = {'provider': (0x96E, 4, 0), 'local_player': (0x104C, 4, 0x31), 'session': (0x1032, 1, 0)}
MEMBERS = (('CGameSprite', 0x12, 'm_pArea'), ('CGameSprite', 0x20, 'm_typeAI'),
           ('CGameSprite', 0x3DFA, 'm_liveTypeAI'), ('CGameSprite', 0x3E36, 'm_startTypeAI'),
           ('CGameSprite', 0x4AD8, 'm_equipment'), ('CGameSprite', 0x54FA, 'm_equipedEffectList'),
           ('CGameSprite', 0x5526, 'm_timedEffectList'), ('CGameSprite', 0x5552, 'm_persistantEffects'),
           ('CGameSprite', 0x752E, 'm_bSendSpriteUpdate'), ('CGameSprite', 0x9D15, 'field_9D15'),
           ('CInfGame', 0x4442, 'm_cOptions', 'm_nEffectTextLevel'), ('CInfGame', 0x1B82, 'm_bInLoadGame'),
           ('CInfGame', 0x1B83, 'm_bInLoadArea'), ('CInfGame', 0x1B78, 'm_worldTime', 'm_gameTime'),
           ('CInfGame', 0x43E6, 'm_gameSave', 'm_cutScene'), ('CChitin', 0x96E, 'cNetwork', 'm_nServiceProvider'),
           ('CChitin', 0x104C, 'cNetwork', 'm_idLocalPlayer'),
           ('CChitin', 0x1032, 'cNetwork', 'm_bConnectionEstablished'),
           ('CBaldurChitin', 0x1C54, 'm_pObjectGame'), ('CBaldurChitin', 0x1C5C, 'm_pEngineProjector'),
           ('CBaldurChitin', 0x1C88, 'm_pEngineWorld'), ('CChitin', 0x3C4, 'pActiveEngine'))
# CAIObjectType members: no location, for the assignment skips an unused one
TYPES = {0x20: b'type', 0x3DFA: b'live', 0x3E36: b'start'}

_checked = set()


def _check(pdb):
    if pdb in _checked:
        return
    import layout
    for cls, off, *path in MEMBERS:
        ours = layout.nested_offset(pdb, cls, path)
        assert ours == off, (cls, path, hex(ours), hex(off))
    _checked.add(pdb)


def case(exe, cls, name='ApplyEffect', sig='UAEHPAVCGameSprite@@@Z', returns='u32', real=(), args=None,
         ours=None, sprite=True, **kw):
    """real: names in CALLS this case lets run.  args: the stack arguments
    after the sprite, or None for the sprite alone.  sprite=False: a function
    without the sprite argument; sprite='other': its argument is no sprite."""
    ex = {**lib_model.extra('cstring', 'mem', 'mem_ours', 'crt_str', 'crt_num'), 'm_new_ours': ('map', '??2@YAPAXI@Z'),
          'mallociat_ours': ('import', 'malloc'),
          'bchitin_orig': 0x8CF6DC, 'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
          'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')}
    for n, (orig, sym, *_rest) in CALLS.items():
        if n in real or orig == exe:
            continue
        if orig:
            ex['t_' + n + '_orig'] = orig
        if sym:
            ex['t_' + n + '_ours'] = ('map?', sym)
    ex.update(kw.pop('extra', {}))
    out = fx.case(exe, cls, ('assert',), name=name, sig=sig, returns=returns, vptr_norm=True, extra=ex)
    if ours:
        out['ours'] = ours
    out['groups'] = ()
    out['args'], out['sprite'] = args, sprite
    out.update(kw)
    return out


def _callee(m, name, decoders, default, rets):
    """The action of one stub: scripted return value, recorded arguments."""
    state = {'n': 0}
    script = rets.get(name, default)

    def action(mc, raw):
        rec = [d(mc, a) if callable(d) else mc.types[d](a) for d, a in zip(decoders, raw)]
        r = script
        if isinstance(r, (tuple, list)):
            r = r[state['n'] % len(r)]
            state['n'] += 1
        if r == 'this':
            r = raw[0]
        elif r == 'effect':
            r = mc._bump(fx.THIS_SIZE)
            mc.uc.mem_write(r, struct.pack('<I', mc.vt_other))
        elif r == 'pos':
            r = mc.pos
        elif r == 'pos2':
            r = mc.pos2
        elif r == 'aitype':
            r = mc.pobj + 0x20
        elif r == 'cell':
            r = mc.cell
        elif name in ('GetShare', 'GetDeny'):
            if r == 'share':
                r = 0
            if not r:
                mc.uc.mem_write(raw[3], struct.pack('<I', mc.source))
        return r, rec
    return action


def by_content(m, name, size, decode):
    """An object the two builds lay out differently: compare what `decode`
    reads from it when it is handed to the callee `name`, not its bytes."""
    for spec in m.stubs.values():
        if spec['name'] == 'm_new':
            new = spec['action']
            spec['action'] = lambda mc, raw, new=new: (new(mc, raw)[0], None)
        if spec['name'] == name:
            def action(mc, raw):
                at = mc._norm(raw[1])
                if isinstance(at, str) and at.startswith('heap+'):
                    lo = int(at[5:], 16)
                    mc.writes[:] = [w for w in mc.writes if w[0] != 'heap' or not lo <= w[1] < lo + size]
                return 0, [mc._norm(raw[0]), decode(mc, raw[1])]
            spec['action'] = action


def uncompared(m, *names):
    """Callees without an effect of their own (getters, a copy that is planted
    as the original): not compared by number and place."""
    def drop():
        m.calls[:] = [c for c in m.calls if c[0] not in names]
        return ['not compared', sorted(names)]
    m.at_end.append(drop)


def builder(case_, tune=None):
    """tune(m, inp, addrs): a case's own last touches."""
    def build(side, inp, pe, addrs, ctx):
        m = fx.build(case_, side, inp, pe, addrs, sprite_size=SPRITE_SIZE, more=case_['args'] and inp['args'])
        if side == 'ours':
            from pathlib import Path
            _check(Path(pe.path).with_suffix('.pdb'))
        lib = m.lib = lib_model.Lib(m, side, addrs)
        lib.get_ptr = lambda p: bytes(m.uc.mem_read(p, lib.u32(p - 8)))
        if side == 'ours':
            m.add_stub({'name': 'malloc', 'kind': 'iat', 'addr': addrs['mallociat_ours'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': 'bump_new'})
        pack, mem = struct.pack, m.uc.mem_write
        m.pobj = next(a for n, a, _s, _m in m.arg_blocks if n == 'pSprite')
        rets = inp.get('ret', {})
        if not case_['sprite']:
            m.arg_blocks, m.block_init = [b for b in m.arg_blocks if b[0] != 'pSprite'], {}

        magic = [0x60000100]                  # beside machine.RET_MAGIC, never executed

        def vtable(table):
            vt = lib.big_block(0x200)
            for slot, (name, dec, default) in table.items():
                mem(vt + slot, pack('<I', magic[0]))
                n = len(dec) - 1
                m.add_stub({'name': name, 'kind': 'code', 'addr': magic[0], 'conv': 'thiscall', 'nargs': n,
                            'pop': 4 * n, 'action': _callee(m, name, dec, default, rets)})
                magic[0] += 0x10
            return vt

        m.vt_other = vtable(VT_OTHER)
        own = vtable({**VT_EFFECT, **case_.get('vt_effect', {})})
        mem(m.this_addr, pack('<I', own))
        mem(m.pobj, pack('<I', vtable(VT_SPRITE)))
        anim, atype = lib.big_block(0x20), lib.big_block(0x20)
        mem(anim, pack('<I', vtable(VT_ANIM)) + pack('<H', 0xE410))
        mem(atype, pack('<I', vtable(VT_ANIM)) + pack('<H', 0xE420))
        mem(m.pobj + fx.SPRITE_ANIM, pack('<I', anim))
        m.new_anim = atype
        m.pos = lib.big_block(8)
        mem(m.pos, pack('<ii', 111, -222))
        m.pos2 = lib.big_block(8)
        mem(m.pos2, pack('<ii', 1600, 900))
        m.source = lib.big_block(0x9E00)
        mem(m.source, pack('<I', vtable(VT_SOURCE)))
        mem(m.source + 0x5C, pack('<I', 0x99))
        m.cell = lib.big_block(8)
        mem(m.cell, pack('<I', lib.new_chars(inp.get('cell', b'321'))))
        m.area = lib.big_block(0x1000)
        mem(m.pobj + 0x12, pack('<I', m.area if inp.get('area', True) else 0))
        for off, name in TYPES.items():
            mem(m.pobj + off, pack('<I', lib.new_chars(name)) + bytes(range(1 + off % 7, 0x19 + off % 7)) + b'\0' * 0x20)

        def aitype(a):
            return [lib.get(a), bytes(m.uc.mem_read(a + 4, 0x38)).hex()]
        m.types = {'aitype': aitype}

        def types_at_end():
            return ['object types', [aitype(m.pobj + off) for off in TYPES]]
        if case_['sprite'] is True:
            m.at_end.append(types_at_end)

        game, chitin, engine = lib.big_block(0x5100), lib.big_block(0x5000), lib.big_block(0x100)
        m.game, m.chitin = game, chitin
        given = inp.get('game', {})
        for base, table in ((game, GAME), (chitin, CHITIN)):
            for name, (off, size, default) in table.items():
                mem(base + off, given.get(name, default).to_bytes(size, 'little'))
        mem(chitin + 0x1C54, pack('<I', game))
        mem(chitin + 0x3C4, pack('<I', engine))
        mem(chitin + 0x1C5C, pack('<I', engine))
        mem(chitin + 0x1C88, pack('<I', engine))
        mem(engine, pack('<I', vtable(VT_ENGINE)))
        for g in ('bchitin_', 'gchitin_'):
            mem(addrs[g + side], pack('<I', chitin))

        taken = {}
        for n, (_orig, _sym, conv, dec, default) in CALLS.items():
            addr = addrs.get(f't_{n}_{side}')
            if addr is None or addr in taken or addr == addrs[side]:
                continue
            taken[addr] = n
            nargs = len(dec) - (conv == T)
            m.add_stub({'name': n.split('#')[0], 'kind': 'code', 'addr': addr, 'conv': conv, 'nargs': nargs,
                        'pop': 0 if conv == C else 4 * nargs,
                        'action': _callee(m, n.split('#')[0], dec, default, rets)})
            if n == 'SetInsert':             # returns the caller's pair
                act = m.stubs[addr]['action']
                m.stubs[addr]['action'] = lambda mc, raw, act=act: (raw[1], act(mc, raw)[1])
            if n == 'UtilAssert':            # ends the program in both builds
                m.stubs[addr].update(noreturn=True, arg_masks=[0] * 4)
            if n == 'IconFind':              # ours looks the list up inline
                m.stubs[addr]['inline_ok'] = True
                find = m.stubs[addr]['action']
                m.stubs[addr]['action'] = lambda mc, raw, find=find: (find(mc, raw)[0], None)

        if 'res' in inp:
            m.set_this(fx.EFF['m_res0'], inp['res'].ljust(8, b'\0'))
        for off, (size, v) in inp.get('raw', {}).items():
            m.set_this(off, (v & ((1 << 8 * size) - 1)).to_bytes(size, 'little'))
        for off, (size, v) in inp.get('sraw', {}).items():
            mem(m.pobj + off, (v & ((1 << 8 * size) - 1)).to_bytes(size, 'little'))
        if tune:
            tune(m, inp, addrs)
        # the final state is the write log replayed on the planted bytes
        m.this_init = bytes(m.uc.mem_read(m.this_addr, fx.THIS_SIZE))
        if case_['sprite']:
            m.block_init['pSprite'] = without_pointers(m.uc.mem_read(m.pobj, SPRITE_SIZE))
        return m
    return build


# general state in the creature header and in the derived stats; the spell
# states and the visual effects follow each other in the derived stats
def states(value, spell=None, vis=None):
    spr = {('base', 0x18, 4): value, ('derived', 0, 4): value}
    for i in range(8):
        spr[('derived', 0xEC + 4 * i, 4)] = value if spell is None else spell
    spr[('derived', 0x10C, 4)] = value if vis is None else vis
    return spr


CLEAR, FULL = states(0), states(0xFFFFFFFF)


def grid(flags=(0, 1), amounts=(5, -20), durations=(1, 0x1000), secondary=(0, 1), state=('clear', 'full'),
         **more):
    """The product of the usual inputs, each with m_done = 7 so that a store
    of either value shows."""
    sets = {}
    for f, a, d, s, st in itertools.product(flags, amounts, durations, secondary, state):
        sets[f'f{f:x}-a{a}-d{d:x}-s{s}-{st}'] = {
            **more, 'eff': {**dict(m_dwFlags=f, m_effectAmount=a, m_durationType=d, m_secondaryType=s,
                                  m_done=7, m_forceRepass=9, m_casterLevel=11, m_duration=9000,
                                  m_sourceID=0x21, m_special=0x51, m_spellLevel=4), **more.get('eff', {})},
            'spr': {**(CLEAR if st == 'clear' else FULL), **more.get('spr', {})}}
    return sets


def scores(base, best, flags=(0, 1, 2, 9), **more):
    """An ability score: the header byte at `base`, the best bonus so far (a
    dword in the derived stats) at `best`."""
    sets = {}
    for score, bonus in ((18, 0), (3, 4), (39, -4)):
        for n, s in grid(flags=flags, amounts=(2, 4, -20, -4, 60, 250, 0), secondary=(1,), state=('clear',),
                         **more).items():
            s['spr'] = {**s['spr'], ('base', base, 1): score, ('derived', best, 4): bonus}
            sets[f'{n}-{score}-{bonus}'] = s
    return sets


def control(sets):
    """The same sets for a creature in control (no network game, or the local
    player's) and for another player's."""
    return {f'{n}-prov{p}-player{q:x}': {**s, 'game': {**s.get('game', {}), 'provider': p},
                                         'sraw': {**s.get('sraw', {}), 0x62: (4, q)}}
            for p, q in ((0, 0x31), (1, 0x31), (1, 0x32)) for n, s in sets.items()}


SKILLS_BASE, SKILLS_DERIVED = 0x210, 0x144      # one byte a skill


def skill(index, durations=(1, 0x1000)):
    """One creature skill, up to the 127 the original can hold: it reads the
    header byte as a signed one, and ours does so in some places only."""
    sets = {}
    for value in (0, 7, 30, 72):
        for n, s in grid(flags=(0, 1, 2, 9), amounts=(5, -20, 55, 150), durations=durations,
                         secondary=(1,), state=('clear',)).items():
            s['spr'] = {**s['spr'], ('base', SKILLS_BASE + index, 1): value,
                        ('bonus', SKILLS_DERIVED + index, 1): 3}
            sets[f'{n}-skill{value}'] = s
    return sets
