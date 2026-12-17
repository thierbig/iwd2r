"""CGameChunk::CanSaveGame (0x70F740) vs ours'.

One-line virtual (src/CGameChunk.cpp:52): `strError = 16502; return TRUE;`
("You cannot save at this time."). The exe body ignores `this` entirely:
mov eax,[esp+4]; mov [eax],0x4076; mov al,1; ret 4. strError is a STRREF& —
a reference to a 4-byte block the callee writes through, so the arg is a
'ref' block and the store lands in final_state. Return is BOOLEAN (BYTE in
AL, upper EAX holds the arg pointer) compared with returns='u8'.
"""
CASE = {
    'name': 'CGameChunk::CanSaveGame',
    'short': 'one-line virtual: *strError = 16502; return TRUE',
    'exe': 0x70F740,
    'ours': ('map', '?CanSaveGame@CGameChunk@@UAEEAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameChunk',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x120)
    err = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120, [
        ('strError', err, 4, 'ref')])
    return m


SETS = {'default': {}}
