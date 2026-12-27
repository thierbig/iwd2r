"""0x7543B0 CGameSprite::StartDialog, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 70 of the 75
basic blocks of the original.  The five missed (0x754524, 0x754576,
0x7545ca, 0x7546c8, 0x7547af) are the operator-new-returns-NULL arms
of the function's five news (world.NEVER_NULL); each stores a zeroed
register as the message pointer for the CBaldurMessage call that
follows.
"""
import world

CASE = world.case(0x7543B0, 1214, 'CGameSprite', 'CGameSprite::StartDialog', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CAITrigger::CAITrigger', 'CAITrigger::operator='), clean=True, plain=('new#3', 'new#4'))

SETS = {
    'draw-0': {'seed': 31},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 37},
    'draw-4': {'seed': 38},
    'draw-5': {'seed': 4},
    # With the session open and SendDialogRequestToServer answering
    # DIALOG_REQUESTPENDING (2), StartDialog returns ACTION_NORMAL
    # (0x7544c8 mov ax,ds:0x8485c8 after the 0x7544c0 cmp).
    'dlg-request-pending': {'seed': 31, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'SendDialogRequestToServer#0.ret': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
