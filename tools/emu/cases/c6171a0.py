"""0x6171A0 CScreenCreateChar::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

19 sets: the 12 search-found draw sets plus 7 hand sets (deny-retry,
deny-exit, empty-stack, sounds-free, sounds-null, aiobj-copy, dismiss-6).
Together they reach 66 of the 70 basic blocks of the original.  The handler
polls GetDeny until it answers 4, 5 or 0; the tail popup's m_nID minus 7
selects a switch arm that frees one CStringList member, copies the global
CAIObjectType, or pops the popup.

The 4 blocks no set reaches are the `add esp,0x10` fall-throughs right after
the assert calls: 0x617291 (panel assert 0x61727C), 0x6172CF (portraits
assert 0x6172CA), 0x617326 (characters assert 0x617321), 0x6173C6 (sounds
assert 0x6173C1).  The assert helper 0x780C00 stops the machine, so those
blocks never run in-emulator.
"""
import world

CASE = world.case(0x6171A0, 921, 'CScreenCreateChar', 'CScreenCreateChar::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 15,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-1': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 18,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 18,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-3': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-4': {'seed': 12, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 16,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n2.data.m_nID': 57,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-5': {'seed': 19, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 57,
        'this.m_lPopupStack.n2.data.m_nID': 26,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-6': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 4,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-7': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
        'this.m_pCharacters': 0,
    }},
    'draw-8': {'seed': 526, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'this.m_lPopupStack.n0.data.m_nID': 21,
        'this.m_lPopupStack.n1.data.m_nID': 27,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
        'this.m_pCharacters': 0,
    }},
    'draw-9': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 18,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
        'this.m_pPortraits': 0,
    }},
    'draw-10': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 17,
        'this.m_lPopupStack.n2.data.m_nID': 29,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-11': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 18,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
        'DismissPopup#0.ret': 3,
    }},

    # deny-retry / deny-exit: the handler polls
    # CGameObjectArray::GetDeny (0x599C70) until it answers one of the
    # bytes at 0x851870 (=4), 0x851871 (=5) or 0x85186c (=0).  A 4 or a 5
    # jumps back to the call block at 0x6171F1, so that jump target is the
    # only way the block leader there ever fires; the stub must then give a
    # different answer on the second call or the poll never ends (call
    # #1 is a distinct stub tag).  Any other non-zero answer (1 here) falls
    # out of the poll to the early-exit chain at 0x617231..0x617258, which
    # destroys the two locals and returns without touching the popup stack.
    'deny-retry': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'deny-exit': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'GetDeny#0.ret': 1,
        'this.m_bPickingDomainSpells': 0,
    }},

    # empty-stack: with no popup the tail pointer [this+0x53E] is NULL and
    # the handler walks nothing: it jumps to 0x6172EB, which NULLs the panel
    # and lands on the assert at 0x61727C (line 0x2598) that the panel must
    # exist -- both sides stop there on the same assert.
    'empty-stack': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 0,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},

    # sounds-free / sounds-null: popup id 19 (switch index 12) frees
    # m_pSounds.  With the default-planted (non-NULL) list the release goes
    # through the object's vtable slot 4 (0x6173C9, 0x6173D3, 0x6173DA) and
    # joins the common tail; with NULL the assert at 0x6173B1 (line 0x25B8)
    # stops both sides first.
    'sounds-free': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 19,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'sounds-null': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 19,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
        'this.m_pSounds': 0,
    }},

    # aiobj-copy: popup id 54 (switch index 47) copies the global
    # CAIObjectType at 0x8C1758 into the panel's object at +0x3E36 through a
    # local: two CAIObjectType::Set calls (0x40B6E0) bracket the work, then
    # 0x617B70 releases the panel and the local's ~CString (0x7FCC1A) runs
    # before the join at 0x61734C.
    'aiobj-copy': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 54,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},

    # dismiss-6: popup id 55 (switch index 48) releases the panel through
    # 0x617B70 and pops it with DismissPopup(6) (0x6179D0).
    'dismiss-6': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
