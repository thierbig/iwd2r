"""0x761470 CGameSprite::ForceHide(CGameSprite*) -> SHORT -- the forced Hide
(a script or a spell hides the creature without a roll).

Returns ACTION_DONE at once when the creature hides already or the game state
is not 0.  Otherwise: modal state 3, button 5, the cue sound and the feedback
line (not for a creature with field_294), and an invisibility effect, handed
to DecodeEffect, whose result goes into a CMessageAddEffect.

The point of the case is the ITEM_EFFECT: the DecodeEffect stub records its
first 0x12 bytes (id, target, level, amount, flags, durationType, duration)
and ClearItemEffect runs for real on both sides.  durationType is the word at
0x8491BC, 0x1000 (absolute end time), and the duration the game time + 300.

The game lies in the heap area so that the button array's store (exe
[game+35F6h]) is compared; ours' game pointer is shifted by the difference of
the two offsets, so both sides store at the same address.
"""

import struct
from pathlib import Path

GAME = 0x11080000
MSG = 0x1100F000
EFFECT = 0x11070000     # DecodeEffect's answer, never read
EXE = dict(game=0x1C54, state=0x1B96, time=0x1B78, button=0x35F6)

CASE = {
    'name': 'CGameSprite::ForceHide',
    'short': 'ForceHide',
    'exe': 0x761470,
    'ours': 'CGameSprite::ForceHide',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': ('m_id', 'm_pos', 'm_bHiding', 'm_modalCounter', 'm_baseStats'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'modal_orig': 0x71FC00,
        'modal_ours': ('map', '?SetModalState@CGameSprite@@QAEXEH@Z'),
        'resref_orig': 0x78A990,
        'resref_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'sound_orig': 0x728270,
        'sound_ours': ('map', '?PlaySoundA@CGameSprite@@QAEXABVCResRef@@@Z'),
        'feedback_orig': 0x7349A0,
        'feedback_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        'decode_orig': 0x48C800,
        'decode_ours': ('map', '?DecodeEffect@CGameEffect@@SAPAV1@PAUItem_effect_st@@ABVCPoint@@H1@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'add_orig': 0x4F7500,
        'add_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
    },
    'returns': 'u16',
}


def _off(v):
    return v[0] if isinstance(v, tuple) else v


def _resref(m, raw):
    this, text = raw
    name = m._cstr_at(text)
    m.uc.mem_write(this, name[5:].encode('latin-1').ljust(8, b'\0')[:8])
    return this, [name]


def _sound(m, raw):
    return 0, ['this', bytes(m.uc.mem_read(raw[1], 8)).hex()]


def _decode(m, raw):
    effect, source, sid, target = raw
    return EFFECT, ['effect:' + bytes(m.uc.mem_read(effect, 0x12)).hex(),
                    'source:' + bytes(m.uc.mem_read(source, 8)).hex(), hex(sid),
                    'target:' + bytes(m.uc.mem_read(target, 8)).hex()]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', blk_alloc(4), 4, 'val')])   # NULL, not read
    off = {k: _off(v) for k, v in ctx['off'][side].items()}
    if side == 'orig':
        o, hidden = EXE, 0x838
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o = dict(game=layout.nested_offset(pdb, 'CBaldurChitin', ('m_pObjectGame',)),
                 state=layout.nested_offset(pdb, 'CInfGame', ('m_nState',)),
                 time=layout.nested_offset(pdb, 'CInfGame', ('m_worldTime', 'm_gameTime')),
                 button=layout.nested_offset(pdb, 'CInfGame', ('m_cButtonArray', 'm_nSelectedButton')))
        hidden = layout.nested_offset(
            pdb, 'CGameSprite', ('m_baseStats', 'field_294'))
    game = GAME + EXE['button'] - o['button']
    chitin = 0x11060000
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + o['game'], struct.pack('<I', game))
    m.uc.mem_write(game + o['state'], struct.pack('<H', inp['state']))
    m.uc.mem_write(game + o['time'], struct.pack('<I', inp['time']))

    m.set_this(off['m_id'], struct.pack('<I', 0x1234))
    m.set_this(off['m_pos'], struct.pack('<ii', 1000, 900))
    m.set_this(off['m_bHiding'], struct.pack('<I', inp['hiding']))
    m.set_this(off['m_modalCounter'], struct.pack('<I', 0x77))
    m.set_this(hidden, bytes([inp['hidden']]))

    def stub(name, key, nargs, conv='thiscall', **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                    'conv': conv, 'nargs': nargs,
                    'pop': 4 * nargs if conv == 'thiscall' else 0, **kw})

    stub('CGameSprite::SetModalState', 'modal', 2, arg_masks=[None, 0xFF, None])
    stub('CResRef::CResRef', 'resref', 1, action=_resref)
    stub('CGameSprite::PlaySound', 'sound', 1, action=_sound)
    stub('CGameSprite::FeedBack', 'feedback', 7, arg_masks=[None, 0xFFFF])
    stub('CGameEffect::DecodeEffect', 'decode', 4, conv='cdecl', action=_decode)
    stub('operator new', 'new', 1, conv='cdecl', rets=[MSG])
    # the handler lies inside the chitin object, whose layout differs
    stub('CMessageHandler::AddMessage', 'add', 2, arg_masks=[0, None, None])
    return m


W = dict(hiding=0, state=0, hidden=0, time=100000)

SETS = {
    'hides': dict(W),
    'time-zero': dict(W, time=0),
    'time-wraps': dict(W, time=0xFFFFFFF0),
    # field_294 set: no sound and no line, but hidden all the same
    'deactivated': dict(W, hidden=1),
    'already-hiding': dict(W, hiding=1),
    'game-state': dict(W, state=2),
}
