"""0x560310 CProjectile::DecodeSpellHitProjectile(nType, pSprite, bPriest)

The factory of the spell hit animations: 112 types behind one jump table
(0x563854).  Every type runs three times: on a sprite as a priest spell, on a
sprite as a wizard spell, and with no sprite.

Replaced on both sides and recorded by content: the constructors (animation
name, the default visual effect, the shaft's and sunray's names, colour and
duration), the colour-glow effect and its four colour bytes, the sprite's
AddEffect (every vtable slot has its own name, so the slot +0x78 is part of
the comparison) and, for type 63, the message queued with the effect.  The new
object starts filled with 0xA5; at the end the members the factory may set are
compared by name.

operator new is a bump allocator; its size is not compared (ours has its own
object sizes).  The exe's NULL checks after it are not driven.
"""
import struct
from pathlib import Path

try:
    import lib_model
    STRINGS = lib_model.extra('cstring')
except ImportError:                      # the tables import without the emulator
    STRINGS = {}

CASE = {
    'name': 'CProjectile::DecodeSpellHitProjectile',
    'short': 'CProjectile::DecodeSpellHitProjectile',
    'exe': 0x560310,
    'ours': ('map', '?DecodeSpellHitProjectile@CProjectile@@SAPAV1@IPAVCGameSprite@@E@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        **STRINGS,
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'hit_orig': 0x57E490,
        'hit_ours': ('map', '??0CProjectileSpellHit@@QAE@VCString@@ABVIcewindCVisualEffect@@@Z'),
        'plain_orig': 0x530790,
        'plain_ours': ('map', '??0CProjectile84D8B8@@QAE@XZ'),
        'shaft_orig': 0x5348C0,
        'shaft_ours': ('map', '??0CProjectileShaft@@QAE@ABVCString@@0EHHG@Z'),
        'sunray_orig': 0x57E860,
        'sunray_ours': ('map', '??0CProjectileSunray@@QAE@ABVCString@@0EHHG@Z'),
        'glow_orig': 0x585CC0,
        'glow_ours': ('map', '?CreateEffectColorGlowDissipate@IcewindMisc@@SAPAVCGameEffect@@EEEE@Z'),
        'queue_orig': 0x4F7500,
        'queue_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', 'CUtil::UtilAssert'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'ptr',
}

# What CProjectileSpellHit's constructor leaves in the members compared below
# (0x57E490, src/CProjectileSpellHit.cpp).
DEFAULTS = {'m_bDrawBehind': b'\0', 'm_bLoopingSequence': b'\0',
            'm_nLoopingSequence': bytes(4), 'm_nLoopCount': bytes(4),
            'm_bPickRandomSequence': b'\1', 'm_bDestroyOnEndOfSequence': b'\1',
            'm_fireSoundRef': bytes(8), 'm_visualEffect': bytes(12)}


def _hit_offsets(side, ctx):
    import layout
    if side == 'orig':
        src = Path(layout.__file__).resolve().parents[2] / 'src'
        return layout.exe_offsets_dir('CProjectileSpellHit', str(src))
    return {n: o for n, (o, _s) in
            layout.our_offsets(ctx['pdb'], 'CProjectileSpellHit').items()}


def build(side, inp, pe, addrs, ctx):
    import layout
    import lib_model
    from machine import STUB_PAGE
    from member_case import decoded_stub, make, poke
    m, addr = make(CASE, side, pe, addrs, ctx,
                   args=[('nType', inp['type']), ('pSprite', 0),
                         ('bPriest', 0xCCCCCC00 | inp['priest'])],
                   blocks=[('objects', 0x1000), ('sprite', 0x100), ('vtable', 0x200),
                           ('glow', 0x10)])
    lib = lib_model.Lib(m, side, addrs)
    off = _hit_offsets(side, ctx)
    objects = addr['objects']
    m.uc.mem_write(objects, b'\xA5' * 0x1000)
    made = []

    def new(mm, raw):
        made.append(objects + 0x800 * len(made))
        return made[-1], ['object %d' % len(made)]
    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': addrs['new_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': new})

    def hit(mm, raw):
        name = lib.chars(raw[1])
        effect = bytes(mm.uc.mem_read(raw[2], 12))
        for member, value in {**DEFAULTS, 'm_visualEffect': effect}.items():
            mm.uc.mem_write(raw[0] + off[member], value)
        return raw[0], [mm._norm(raw[0]), name, effect.hex()]
    # exe: (const char*, effect&).  Ours takes the CString by value: its one
    # pointer, so the argument word is the character pointer there as well.
    m.add_stub({'name': 'CProjectileSpellHit', 'kind': 'code', 'addr': addrs['hit_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': hit})

    def plain(mm, raw):
        return raw[0], [mm._norm(raw[0])]
    m.add_stub({'name': 'CProjectile84D8B8', 'kind': 'code', 'addr': addrs['plain_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': plain})

    def beam(mm, raw):
        return raw[0], [mm._norm(raw[0]), lib.get(raw[1]), lib.get(raw[2]),
                        raw[3] & 0xFF, raw[4], raw[5], raw[6] & 0xFFFF]
    for key, name in (('shaft', 'CProjectileShaft'), ('sunray', 'CProjectileSunray')):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                    'conv': 'thiscall', 'nargs': 6, 'pop': 24, 'action': beam})
    decoded_stub(m, 'CreateEffectColorGlowDissipate', addrs['glow_' + side], 'cdecl',
                 'bbbb', addr['glow'])
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})

    chitin = lib.big_block(0x6000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        ident, message, handler = 0x5C, {'m_targetId': 4, 'm_sourceId': 8, 'm_effect': 0xC}, 0x4980
    else:
        ident = layout.our_offsets(ctx['pdb'], 'CGameObject')['m_id'][0]
        message = {n: o for n, (o, _s) in
                   layout.our_offsets(ctx['pdb'], 'CMessageAddEffect').items()}
        handler = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_cMessageHandler'][0]

    def queue(mm, raw):
        return 0, ['handler' if raw[0] == chitin + handler else hex(raw[0]), raw[2]] + [
            mm._norm(lib.u32(raw[1] + message[n])) for n in ('m_targetId', 'm_sourceId', 'm_effect')]
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['queue_' + side], 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': queue})

    if inp['sprite']:
        poke(m, addr['pSprite'], addr['sprite'])
        poke(m, addr['sprite'], addr['vtable'])
        poke(m, addr['sprite'] + ident, 0x4321)
        for slot in range(0x40):
            poke(m, addr['vtable'] + 4 * slot, STUB_PAGE + 0x800 + 0x10 * slot)
            decoded_stub(m, 'sprite slot %#x' % (4 * slot), STUB_PAGE + 0x800 + 0x10 * slot,
                         'thiscall', 'ppbii')

    def result():
        if inp['type'] == 0 or inp['type'] == 57:      # no member is set on these
            return ['object', None]
        if inp['type'] in (45, 52, 72):                # shafts: only the sound
            return ['object', bytes(m.uc.mem_read(m.ret + off['m_fireSoundRef'], 8)).hex()]
        return ['object', {n: bytes(m.uc.mem_read(m.ret + off[n], len(v))).hex()
                           for n, v in DEFAULTS.items()}]
    m.at_end.append(result)
    return m


SETS = {}
for _t in range(112):
    SETS['%03d-priest' % _t] = dict(type=_t, sprite=1, priest=1)
    SETS['%03d-wizard' % _t] = dict(type=_t, sprite=1, priest=0)
    SETS['%03d-nobody' % _t] = dict(type=_t, sprite=0, priest=2)
SETS['112-assert'] = dict(type=112, sprite=1, priest=1)
SETS['negative-assert'] = dict(type=0xFFFFFFFF, sprite=0, priest=0)
