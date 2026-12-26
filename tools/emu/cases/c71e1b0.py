"""0x71E1B0 CGameSprite::PlayDialogSound.

A dialogue greets with the selection sound of the creature that is spoken to.
In a session that is a CMessagePlaySound for the creature's id (caller: this);
without one the exe loads ecx from the argument (0x71E1C4) before
PlaySound(9, 1, 1, 0): the creature itself makes the sound.
"""
import sprite_model
from sprite_model import message

CASE, build = sprite_model.case(
    0x71E1B0, 'CGameSprite::PlayDialogSound', '?PlayDialogSound@CGameSprite@@QAEXPAV1@@Z',
    world=True,
    objects={'npc': 'CGameSprite'},
    size={'npc': 0x7600},
    fields={
        'id': (0x5C, 'm_id', 4),
        'npc.id': ('npc', 0x5C, 'm_id', 4),
        'session': ('chitin', 0x1032, 'cNetwork.m_bConnectionEstablished', 1),
    },
    callees={
        'PlaySound': (0x7011E0, '?PlaySoundA@CGameSprite@@QAEXEHHH@Z', 'thiscall',
                      ['u8', 'u32', 'u32', 'u32']),
        'AddMessage': (0x4F7500, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z', 'thiscall',
                       [message, 'u32']),
    },
    messages=['CMessagePlaySound'],
    args=[('pNPC', 'val')])

SETS = sprite_model.with_game({
    'alone': {'session': 0, 'id': 0x111, 'npc.id': 0x222, 'pNPC': '&npc'},
    'alone-itself': {'session': 0, 'id': 0x111, 'npc.id': 0x222, 'pNPC': '&this'},
    'session': {'session': 1, 'id': 0x111, 'npc.id': 0x222, 'pNPC': '&npc'},
    'session-itself': {'session': 1, 'id': 0x111, 'npc.id': 0x222, 'pNPC': '&this'},
})
