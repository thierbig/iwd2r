"""0x4C1C00 CPersistantEffect84C4B4::ApplyEffect.

The repeating area effect fires one projectile that leaves out the ids of its
set and carries a spell's effects: the first name's, as often as `index` says,
or from 100 on the second name's once.  The object is built by its own
constructor (persist_rows.py); the projectile's constructor is a stand-in that
makes its set empty, and the set is filled for real.
"""
import persist_rows as p
import sequence

EXTRA = sequence.functions(
    ApplyEffect=(0x4C1C00, '?ApplyEffect@CPersistantEffect84C4B4@@UAEXPAVCGameSprite@@H@Z'),
    GetShare=(0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    ReleaseShare=(0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
    Area=(0x56EDD0, '??0CProjectileArea@@QAE@G@Z'),
    AddEffect=(0x51EA90, '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
    GetEffects=(0x586220, '?GetSpellResrefEffects@IcewindMisc@@SA?AV?$list@PAVCGameEffect@@V?$allocator@PAVCGameEffect@@'
                          '@std@@@std@@PAVCGameObject@@PBEH@Z'),
)
CASE = dict(p.case(0x4C1980, 'CPersistantEffect84C4B4::ApplyEffect'), exe=0x4C1C00, ours=EXTRA['ApplyEffect_ours'],
            extra=dict(p.FN, **EXTRA))


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx, p.NILS, p.REFS)
    orig = side == 'orig'
    chitin, game, name = q.block(0x4000), q.block(0x8000), q.block(64)
    q.poke(addrs['chitin_' + side], chitin)
    q.poke(chitin + q.at(0x1C54, 'CBaldurChitin', 'm_pObjectGame'), game)
    objects = game + q.at(0x372C, 'CInfGame', 'm_cObjectArray')
    q.m.uc.mem_write(name, inp.get('first', '').encode() + b'\0')
    obj, own = q.block(q.size(0x80, 'CPersistantEffect84C4B4')), 'CPersistantEffect84C4B4'
    sprite, source, pos = q.block(0x100), q.block(0x100), q.block(16)
    q.poke(sprite + q.at(0x12, 'CGameObject', 'm_pArea'), 0xA4EA)
    q.poke(sprite + q.at(0x5C, 'CGameObject', 'm_id'), 0x51)
    q.poke(source + q.at(0x5C, 'CGameObject', 'm_id'), 0x52)
    q.poke(pos, 321, -5)
    q.vtable(sprite, {0x1C: ('GetPos', 'thiscall', 0, lambda a: (pos, None))})
    q.call('ctor4B4', obj, name, inp.get('type', 0), 7, 0, 0)

    def fill():
        q.m.uc.mem_write(obj + q.at(0x29, 'CPersistantEffect84C4A4', 'field_29'), b'SPWI999\0\0\0')
        q.poke(obj + q.at(0x10, 'CPersistantEffect', 'm_sourceID'), 0x77)
        q.plant_tree(obj + q.at(0x58, own, 'field_58'), inp.get('ids', ()))
        text = inp.get('second', '')
        if text:
            at = obj + q.at(0x44, own, 'field_44')
            chars = q.block(32)
            q.m.uc.mem_write(chars, text.encode())
            if orig:
                q.poke(at + 4, chars, len(text), 31)
            else:
                q.m.uc.mem_write(at, text.encode() + b'\0')
                q.poke(at + 0x10, len(text), 15)
    q.then(fill)

    def share(a):
        if inp.get('missing'):
            return 1, [a[0] == objects, a[1], a[2] & 0xFF, a[4]]
        q.poke(a[3], source)
        return 0, [a[0] == objects, a[1], a[2] & 0xFF, a[4]]
    q.stub('GetShare', 'thiscall', 4, share)
    q.stub('ReleaseShare', 'thiscall', 3, lambda a: (0, [a[0] == objects, a[1], a[2] & 0xFF, a[3]]))
    projectile = {}

    def area(a):
        at = projectile['at'] = a[0]
        head = q.block(0x14)
        tree = at + q.at(0x64E, 'CProjectileArea', 'm_excludedTargets')
        if orig:
            q.poke(head, head, min(q.nils), head, 0, 0)
            q.poke(tree, 0, head, 0, 0)
        else:
            q.poke(head, head, head, head, 0x101)
            q.poke(tree, head, 0)
        q.vtable(at, {0x6C: ('Fire', 'thiscall', 7, lambda b: (0, [
            b[0] == at, b[1], b[2], b[3], sequence_s32(b[4]), sequence_s32(b[5]), b[6], b[7] & 0xFFFF, q.tree(tree)]))})
        return at, [a[1] & 0xFFFF]
    q.stub('Area', 'thiscall', 1, area)
    effects = {}

    def get(a):                                # (result, source, name, level): a list returned by value
        out = a[0]
        made = [q.block(0x200) for _i in range(inp.get('effects', 2))]
        nodes = [q.block(12) for _i in made]
        head = q.block(12)
        ring = [head] + nodes + [head]
        for i, n in enumerate(ring[:-1]):
            q.poke(n, ring[i + 1], ring[i - 1] if i else ring[-2])
        for n, e in zip(nodes, made):
            q.poke(n + 8, e)
            effects[e] = len(effects)
        q.poke(out, *((0, head, len(made)) if orig else (head, len(made))))
        return out, [a[1] == source, q.lib.chars(a[2]).decode(), a[3] & 0xFF]
    q.stub('GetEffects', 'cdecl', 4, get)
    q.stub('AddEffect', 'thiscall', 1, lambda a: (0, [a[0] == projectile['at'], effects[a[1]]]))
    q.call('ApplyEffect', obj, sprite, inp.get('index', 0))
    q.see('effects', lambda: [bytes(q.m.uc.mem_read(e + 0x84, 0x14)).hex() for e in effects])
    return q.done()


def sequence_s32(v):
    return v - (1 << 32) if v >> 31 else v


SETS = {
    'no-source': {'missing': 1},
    'nothing': {'index': 0, 'first': 'SPWI211'},
    'one': {'index': 1, 'first': 'SPWI211', 'ids': (9, 4), 'type': 0x12345},
    'three': {'index': 3, 'first': 'SPWI211', 'ids': (-3, 4, 11)},
    'no-name': {'index': 1, 'first': ''},
    'no-effects': {'index': 2, 'first': 'A', 'effects': 0},
    'last-first': {'index': 99, 'first': 'A', 'effects': 1},
    'second': {'index': 100, 'first': 'A', 'second': 'SPWI305', 'ids': (1,)},
    'second-missing': {'index': 101, 'first': 'A'},
}
