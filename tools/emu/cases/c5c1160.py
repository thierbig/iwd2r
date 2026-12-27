"""0x5C1160 CInfGame::RestParty, in a made-up world (tools/emu/world.py).

9 sets: six from the search in that module plus three hand-steered ones
(the bRenting message loop, the client-ask chain and a connection byte
outside {FALSE, TRUE}, which the original rejects at 0x5c1245 and ours
did not - fix 635525c14).  Together they reach 33 of the 36 basic blocks
of the original.  The three missed: 5c119b is the rotated-loop head
guard's dead arm (the loop-end test at 5c120b already excludes it),
5c11ad runs every time but is entered by fall-through from 5c11a6 so the
block hook never fires, 5c11e2 is the operator-new-returns-NULL arm
(world.NEVER_NULL).  The client ask 0x436290 (a message to other
players) is muted.
"""
import world

CASE = world.case(0x5C1160, 494, 'CInfGame', 'CInfGame::RestParty', self='chitin.m_pObjectGame', clean=True,
                  mute=(0x436290,))

SETS = {
    'draw-0': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    'draw-3': {'seed': 987, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 5,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-4': {'seed': 15, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    'draw-5': {'seed': 34, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    # bRenting (arg1; thiscall args are arg0=nHP, arg1=bRenting) drives
    # the CMessage101 loop 5c1187-5c120d: test dl,dl at 5c1187, one
    # message per character (GetCharacterId inlined at 5c11a3 reads
    # [ebx+n*4+0x382e]) added via the message handler at chitin+0x4980.
    'renting-loop': {'seed': 0, 'set': {
        'arg1': 1,
        'chitin.m_pObjectGame.m_nCharacters': 3,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
    }},
    # The client-ask chain 5c1256-5c1292: m_bConnectionEstablished==1
    # (5c123f je 5c1224 not taken), m_bIsHost==0 (5c1247 jne 5c1338 not
    # taken), m_bInOnRestAnnounce==0 (5c1263 je 5c1295 not taken) ->
    # 0x436290 on m_cBaldurMessage (the unported client ask; stubbed)
    # and return TRUE at 5c127f.
    'client-ask': {'seed': 0, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_cBaldurMessage.m_bInOnRestAnnounce': 0,
    }},
    # m_bConnectionEstablished outside {0,1}: 5c123f `cmp al,1` fails
    # both ways -> return-FALSE tail 5c1338 (`xor al,al`).
    'conn-2': {'seed': 0, 'set': {
        'arg1': 0,
        'chitin.cNetwork.m_bConnectionEstablished': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
