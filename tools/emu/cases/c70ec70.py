"""0x70EC70 CGameSprite::LoadAreaInformation.

What an area file says about one of its creatures: how often it was spoken to,
the dialogue and the seven script overrides, and the script name.  An override
that is not blank becomes a script, its name goes into the base stats and the
virtual SetScript (slot 0x94) gets it, in the order override, special 3,
special 2, combat, movement, team, special 1.  The team script's name also
goes to the creature's own copy (0x70F127-0x70F143).
"""
import struct

import sprite_model

NAMES = {'override name': (0x810, 'm_scriptOverRide'), 'special3 name': (0x828, 'm_scriptSpecial3'),
         'special2 name': (0x818, 'm_scriptSpecial2'), 'combat name': (0x820, 'm_scriptCombat'),
         'movement name': (0x830, 'm_scriptMovement'), 'team name': (0x748, 'm_scriptTeam'),
         'special1 name': (0x750, 'm_scriptSpecial1')}
# offsets in the area file's creature record, by the loads at 0x70ED01..0x70F172
RECORD = {'dialog': 0x48, 'override name': 0x50, 'special3 name': 0x58, 'special2 name': 0x60,
          'combat name': 0x68, 'movement name': 0x70, 'team name': 0x78, 'special1 name': 0x90}

CASE, make = sprite_model.case(
    0x70EC70, 'CGameSprite::LoadAreaInformation',
    '?LoadAreaInformation@CGameSprite@@QAEXPAVCAreaFileCreature@@@Z',
    fresh=True, objects={'record': None}, size={'record': 0x110},
    fields={
        'talked': (0x4FF4, 'm_nNumberOfTimesTalkedTo', 4),
        'dialog': (0x56DC, 'm_dialog', 8),
        'own team name': (0x4FFC, 'field_4FFC', 8),
        'script name': (0x554, 'm_scriptName', 32),
        **{n: (off, 'm_baseStats.' + m, 8) for n, (off, m) in NAMES.items()},
    },
    callees={
        'CAIScript': (0x45FE00, '??0CAIScript@@QAE@VCResRef@@@Z', 'thiscall', ['u32', 'u32']),
    },
    virtuals={('this', 0x94): ('SetScript', ['u16', 'addr'])},
    extra=sprite_model.STRING_N,
    args=[('pCreature', 'val')])


def build(side, inp, pe, addrs, ctx):
    m = make(side, inp, pe, addrs, ctx)
    m.add_stub({'name': 'CString', 'kind': 'code', 'addr': addrs['ctorlen' + ('_ours' if side == 'ours' else '')],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': sprite_model.string_n})
    return m


def _set(talked=0, **names):
    d = bytearray((7 * i + 3) & 0xFF for i in range(0x110))
    d[0:32] = b'EASTHAVEN_GUARD'.ljust(32, b'\0')
    struct.pack_into('<I', d, 0x44, talked)
    for k, off in RECORD.items():
        d[off:off + 8] = names.get(k.replace(' name', ''), b'').ljust(8, b'\0')
    return {'pCreature': '&record', 'record': bytes(d)}


ALL = {k.replace(' name', ''): (k.upper().replace(' ', '').encode() + b'Z' * 8)[:8] for k in RECORD}
SETS = {
    'nothing': _set(),
    'all': _set(talked=7, **ALL),
    'all-short': _set(talked=0xFFFF, **{k: v[:3] for k, v in ALL.items()}),
    'blank': _set(**{k: b'        ' for k in ALL if k != 'dialog'}),
    'leading-blanks': _set(**{k: b'  ' + v[:6] for k, v in ALL.items()}),
    'trailing-blanks': _set(**{k: v[:4] + b'    ' for k, v in ALL.items()}),
    **{'only-' + k: _set(**{k: v}) for k, v in ALL.items()},
}
