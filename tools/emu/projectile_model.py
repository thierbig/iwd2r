"""Working models of the engine calls a projectile's tick or launch makes, for
the cases of the projectile classes' own overrides (c5737f0, c5776e0, ...).

Every stub is a callable on both sides and records its call by CONTENT: the
object ids, the points read through their pointers, the ids in a list handed
over, whether an argument is the projectile's own member.  Offsets of ours come
from the build's own debug data; offsets of the exe are the literals in ORIG.

    CASE['extra'] = projectile_model.extra('GetShare', 'ReleaseShare', ...)
    k = projectile_model.Kit(CASE, side, pe, addrs, ctx, args)
    k.stubs('GetShare', ...)            # calls to fixed addresses
    k.vcall(0x74, 'RemoveSelf')         # calls through the projectile's vtable
"""
import struct
from pathlib import Path

T, S, C = 'thiscall', 'stdcall', 'cdecl'

# name: (exe address, our symbol, convention, stack args)
FUNCS = {
    'GetShare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T, 4),
    'ReleaseShare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z', T, 3),
    'GetDeny': (0x599C70, '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T, 4),
    'ReleaseDeny': (0x59A010, '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z', T, 3),
    'Add': (0x59A0F0, '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z', T, 3),
    'AddMessage': (0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z', T, 2),
    'AddToArea': (0x4C7BE0, '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z', T, 4),
    'GetAllInRange': (0x46CD20, '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@ABVCPoint@@ABVCAIObjectType'
                      '@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HH@Z', T, 8),
    'GetAllInRangeBack': (0x46D590, '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@@ABVCAIObjectType@@FPBE'
                          'AAV?$CTypedPtrList@VCPtrList@@PAH@@HHH@Z', T, 8),
    # ours' build renames this member: mmsystem.h's "#define PlaySound
    # PlaySoundA" macro expands the plain-C++ name, so the map symbol is
    # PlaySoundA (src/CProjectile.cpp:3194 pairs the body with exe 0x52A4E0).
    'PlaySound': (0x52A4E0, '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z', T, 4),
    'SetCoordinates': (0x7AA5E0, '?SetCoordinates@CSound@@QAEXHHH@Z', T, 3),
    'SequenceSet': (0x7AE290, '?SequenceSet@CVidCell@@QAEHF@Z', T, 1),
    'Sparkle': (0x51AE40, '??0CGameObject84D624@@QAE@GGG@Z', T, 3),
    'ScreenShake': (0x5705D0, 'SendScreenShakeMessage', S, 1),
    'AreaFire': (0x56F820, '?Fire@CProjectileArea@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z', T, 7),
    'SingleFire': (0x5791D0, '?Fire@CProjectileSingleTarget@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z', T, 7),
    'SingleAIUpdate': (0x578AB0, '?AIUpdate@CProjectileSingleTarget@@UAEXXZ', T, 0),
    'MapService': (None, '?Service@IcewindCProjectileTargetMap@@UAEXXZ', T, 0),
    'SetCorners': (0x55B010, '?SetCorners@IcewindCProjectileWallTargetMap@@QAEXABVCPoint@@0@Z', T, 2),
    'BaseDeliver': (0x52A1A0, '?DeliverEffects@CProjectile@@UAEXXZ', T, 0),
    'BaseOnArrival': (0x529FB0, '?OnArrival@CProjectile@@UAEXXZ', T, 0),
    'ProjectileOnList': (0x4E7120, '?OnList@CImmunitiesProjectile@@QAEHI@Z', T, 1),
    'DamageEffect': (0x585380, '?sub_585380@IcewindMisc@@SAPAVCGameEffect@@PAVCGameObject@@IIHEI@Z', C, 6),
    'AddEffect2': (0x51EAB0, '?AddEffect2@CProjectile@@QAEXPAVCGameEffect@@@Z', T, 1),
    'IsFriend': (0x585230, None, C, 2),
    'IsEnemy': (0x5852A0, '?sub_5852A0@IcewindMisc@@SAEPAVCGameSprite@@0@Z', C, 2),
    'SpellHit': (0x560310, '?DecodeSpellHitProjectile@CProjectile@@SAPAV1@IPAVCGameSprite@@E@Z', C, 3),
    # ours mangles the int params H where the exe spells long J (same 7-arg
    # thiscall ABI); the exe spelling ??0...GJABVCPoint@@JJJE@Z is NOT in our
    # map (CMessage.obj: ??0CMessageFireProjectile@@QAE@GHABVCPoint@@HHHE@Z)
    'FireMessage': (0x500470, '??0CMessageFireProjectile@@QAE@GHABVCPoint@@HHHE@Z', T, 7),
    'GetSourcePosition': (0x52A640, '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z', C, 3),
    'GameDelete': (0x59A530, None, T, 4),
    'BaseDtor': (0x7A8E20, None, T, 0),
    # allocation and MFC's pointer list: helpers with no effect of their own
    'new': (0x7FC95B, '??2@YAPAXI@Z', C, 1),
    'delete': (0x7FC984, '??3@YAXPAXI@Z', C, 1),
    'ListCtor': (0x7FB239, None, T, 1),
    'ListDtor': (0x7FB298, None, T, 0),
    'ListRemoveAll': (0x7FB278, None, T, 0),
    # ours keeps AddTail a real call too: CTypedPtrList::AddTail forwards
    # to the out-of-line CPtrList::AddTail(void*) shim (compat/mfc_list.h:314),
    # so stubbing the shim gives both sides the same no-write list action.
    # Ctor/Dtor/RemoveAll stay ours-inlined from compat/mfc_list.h (no
    # ours symbol to stub; their stack writes drop and header zeros agree).
    'ListAddTail': (0x7FBE4E, '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z', T, 1),
}

GLOBALS = {
    'baldur': (0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
}

SUCCESS, SHARED, DENIED, BAD = 0, 1, 2, 3
SPRITE, STATIC, AREA_AI = 0x31, 0x30, 0x10
GAME_OFF, HANDLER_OFF = 0x1C54, 0x4980
FAKE_VT = 0x700
THIS_SIZE = 0x800


def extra(*names):
    out = {}
    for name in names + ('new', 'delete', 'ListCtor', 'ListDtor', 'ListRemoveAll', 'ListAddTail'):
        orig, ours, _conv, _n = FUNCS[name]
        if orig is not None:
            out[name + '_orig'] = orig
        if ours is not None:
            out[name + '_ours'] = ('map', ours) if ours.startswith('?') else ours
    for name, (orig, ours) in GLOBALS.items():
        out[name + '_orig'] = orig
        out[name + '_ours'] = ('map', ours)
    return out


def _s32(v):
    return struct.unpack('<i', struct.pack('<I', v & 0xFFFFFFFF))[0]


def _s16(v):
    return struct.unpack('<h', struct.pack('<H', v & 0xFFFF))[0]


class Kit:
    """One side's machine with a projectile, the game, an area and objects."""

    def __init__(self, case, side, pe, addrs, ctx, args=(), conv=T):
        import machine
        from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
        self.alloc, self.page, self.side, self.addrs = blk_alloc, STUB_PAGE + 0x800, side, addrs
        BLK_PTR[0] = BLK_LO
        self.this = blk_alloc(THIS_SIZE)
        assert (ctx.get('our_end') or 0) <= FAKE_VT
        blocks = []
        for name, value in args:
            b = blk_alloc(4)
            blocks.append((name, b, 4, 'val'))
        self.m = m = Machine(side, pe, addrs[side], conv, self.this, THIS_SIZE, blocks)
        for (name, value), (_n, b, _s, _v) in zip(args, blocks):
            m.uc.mem_write(b, struct.pack('<I', value & 0xFFFFFFFF))
        self.off = ctx['off'][side]
        if side == 'ours':
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            self.offs = lambda cls: {k: v[0] for k, v in layout.our_offsets(pdb, cls).items()}
        chitin, game = blk_alloc(0x4A00), blk_alloc(0x4B50)
        self.game, self.chitin = game, chitin
        self.objects, self.rcs = {}, {}
        self.vslots = 0
        m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', chitin))
        self.w32(chitin + self.at('CBaldurChitin', 'm_pObjectGame', GAME_OFF), game)
        m.set_this(0, struct.pack('<I', self.this + FAKE_VT))
        for name in ('new', 'delete', 'ListCtor', 'ListDtor', 'ListRemoveAll', 'ListAddTail'):
            if FUNCS[name][0 if side == 'orig' else 1]:
                self.stubs(name)

    # -- memory --------------------------------------------------------------
    def at(self, cls, member, orig):
        return orig if self.side == 'orig' else self.offs(cls)[member]

    def w32(self, addr, *values):
        self.m.uc.mem_write(addr, b''.join(struct.pack('<I', v & 0xFFFFFFFF) for v in values))

    def r32(self, addr):
        return struct.unpack('<I', self.m.uc.mem_read(addr, 4))[0]

    def point(self, addr):
        return struct.unpack('<ii', self.m.uc.mem_read(addr, 8))

    def set(self, member, fmt, *values):
        self.m.set_this(self.off[member], struct.pack('<' + fmt, *values))

    def is_member(self, addr, member):
        return addr == self.this + self.off[member]

    def time_stop(self, count, caster):
        ts = self.at('CInfGame', 'm_nTimeStop', 0x4B40)
        self.w32(self.game + ts, count)
        self.w32(self.game + self.at('CInfGame', 'm_nTimeStopCaster', 0x4B44), caster)

    def vtable(self, slots):
        """A vtable of recorded slots: {offset: (name, args, action or None)}."""
        vt = self.alloc(0xA0)
        for slot, (name, nargs, action) in slots.items():
            self.w32(vt + slot, self._slot(name, nargs, action))
        return vt

    def _slot(self, name, nargs, action):
        addr = self.page + 0x10 * self.vslots
        self.vslots += 1
        self.m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': T,
                         'nargs': nargs, 'pop': 4 * nargs,
                         'action': action or (lambda m, a: (0, [_s32(v) for v in a[1:]]))})
        return addr

    def target_list(self, ids):
        """GetTargets' std::list<LONG> result; ApplyToTargets reads it back."""
        nodes = [self.alloc(12) for _ in range(len(ids) + 1)]
        for i, (node, v) in enumerate(zip(nodes, [0] + list(ids))):
            self.w32(node, nodes[(i + 1) % len(nodes)], nodes[i - 1], v)
        pad = [0] if self.side == 'orig' else []

        def get(m, a):
            self.w32(a[1], *pad, nodes[0], len(ids))
            return a[1], []

        def apply(m, a):
            head = self.r32(a[1] + 4 * len(pad))
            node, out = self.r32(head), []
            while node != head:
                out.append(self.r32(node + 8))
                node = self.r32(node)
            return 0, [out]

        self.vcall(0x90, 'GetTargets', 1, get)
        self.vcall(0x94, 'ApplyToTargets', 1, apply)

    def vcall(self, slot, name, nargs=0, action=None):
        """The projectile's own virtual `slot`."""
        self.w32(self.this + FAKE_VT + slot, self._slot(name, nargs, action))

    def object(self, nid, kind=SPRITE, pos=(0, 0), area=None, size=0x80, posz=0):
        """A game object the array can hand out under the id `nid`."""
        obj, pt = self.alloc(size), self.alloc(8)
        self.w32(pt, *pos)
        self.w32(obj, self.vtable({4: ('GetObjectType', 0, lambda m, a: (kind, None)),
                                   0x1C: ('GetPos', 0, lambda m, a: (pt, None))}))
        self.w32(obj + self.at('CGameObject', 'm_pArea', 0x12), area or 0)
        self.w32(obj + self.at('CGameObject', 'm_posZ', 0xE), posz)
        self.objects[nid] = obj
        return obj

    def ptr_list(self, ids):
        """Nodes of a CPtrList holding `ids`: (head, tail, count)."""
        nodes = [self.alloc(12) for _ in ids]
        for i, (node, v) in enumerate(zip(nodes, ids)):
            self.w32(node, nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, v)
        return (nodes[0], nodes[-1], len(nodes)) if nodes else (0, 0, 0)

    def walk(self, lst):
        node, out = self.r32(lst + 4), []
        while node:
            out.append(self.r32(node + 8))
            node = self.r32(node)
        return out

    def append(self, lst, ids):
        """Appends `ids` to a live CPtrList (the callee's work)."""
        for v in ids:
            node, tail = self.alloc(12), self.r32(lst + 8)
            self.w32(node, 0, tail, v)
            self.w32(tail if tail else lst + 4, node)
            self.w32(lst + 8, node, self.r32(lst + 0xC) + 1)

    # -- calls to fixed addresses --------------------------------------------
    def stubs(self, *names, **actions):
        for name in names:
            orig, ours, conv, nargs = FUNCS[name]
            if self.side == 'ours' and name == 'ScreenShake':
                conv = C
            addr = self.addrs.get(f'{name}_{self.side}')
            if addr is None:
                continue
            self.m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
                             'nargs': nargs, 'pop': 0 if conv == C else 4 * nargs,
                             'action': actions.get(name) or getattr(self, '_' + name)})

    def _get(self, a, out=2):
        nid = _s32(a[1])
        rcs = self.rcs.get(nid)
        rc = rcs.pop(0) if rcs else (SUCCESS if nid in self.objects else BAD)
        if rc == SUCCESS:
            self.w32(a[3], self.objects[nid])
        return rc, [nid]

    def _GetShare(self, m, a):
        return self._get(a)

    def _GetDeny(self, m, a):
        return self._get(a)

    def _ReleaseShare(self, m, a):
        return 0, [_s32(a[1])]

    _ReleaseDeny = _ReleaseShare

    def _release_once(self, m, a):
        """For a body whose original releases a share it no longer has."""
        self.released = getattr(self, 'released', []) + [a[1]]
        return 0, [_s32(a[1])] if len(self.released) == 1 else None

    def _message(self, ptr):
        """A CMessageScreenShake (the one message built in these bodies)."""
        caller, target, w, y = struct.unpack('<iiIi', self.m.uc.mem_read(ptr + 4, 16))
        return [caller, target, w & 0xFFFF, w >> 16 & 0xFF, w >> 24, y & 0xFF]

    def _AddMessage(self, m, a):
        return 0, [self._message(a[1]), a[2]]

    def _AddToArea(self, m, a):
        return 0, [a[1], self.point(a[2]), _s32(a[3]), a[4] & 0xFF]

    def _GetAllInRange(self, m, a):
        self.append(a[6], self.front)
        return 0, [a[1], self.is_member(a[2], 'm_pos') and self.point(a[2]),
                   self.is_member(a[3], 'm_targetType'), _s16(a[4]),
                   self.is_member(a[5], 'm_terrainTable'), a[7], a[8]]

    def _GetAllInRangeBack(self, m, a):
        self.append(a[5], self.back)
        return 0, [self.is_member(a[1], 'm_pos') and self.point(a[1]),
                   self.is_member(a[2], 'm_targetType'), _s16(a[3]),
                   self.is_member(a[4], 'm_terrainTable'), a[6], a[7], a[8]]

    def _PlaySound(self, m, a):
        name = struct.pack('<II', a[1], a[2]).split(b'\0')[0]
        return 0, [name.decode('latin-1'), a[3], a[4]]

    def _SetCoordinates(self, m, a):
        return 0, [self.is_member(a[0], 'm_sound')] + [_s32(v) for v in a[1:]]

    def _SequenceSet(self, m, a):
        return 1, [a[0], _s16(a[1])]

    def _Sparkle(self, m, a):
        if not hasattr(self, 'sparkle_vt'):
            self.sparkle_vt = self.vtable({8: ('SparkleAddToArea', 4, self._AddToArea)})
        self.w32(a[0], self.sparkle_vt)
        return a[0], [v & 0xFFFF for v in a[1:]]

    def _ScreenShake(self, m, a):
        return 0, [_s32(a[0])]

    def _fire(self, m, a):
        return 0, [a[1], _s32(a[2]), _s32(a[3]), (_s32(a[4]), _s32(a[5])), _s32(a[6]), _s16(a[7])]

    _AreaFire = _SingleFire = _fire

    def _plain(self, m, a):
        return 0, []

    _SingleAIUpdate = _MapService = _BaseDeliver = _BaseOnArrival = _plain

    def _SetCorners(self, m, a):
        return 0, [self.point(a[1]), self.point(a[2])]

    def _GetSourcePosition(self, m, a):
        self.w32(a[1], *self.source_pos)
        return 0, [_s32(a[0]), a[2] & 0xFF]

    def _helper(self, m, a):
        return 0, None

    _GameDelete = _BaseDtor = _helper

    def _new(self, m, a):
        p = m._bump(a[0])
        m.uc.mem_write(p, b'\0' * a[0])
        return p, None

    _delete = _helper

    def _ListCtor(self, m, a):
        self.w32(a[0] + 4, 0, 0, 0)
        return a[0], None

    _ListDtor = _helper

    def _ListRemoveAll(self, m, a):
        self.w32(a[0] + 4, 0, 0, 0)
        return 0, None

    def _ListAddTail(self, m, a):
        self.append(a[0], [a[1]])
        return 0, None
