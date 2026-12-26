"""0x4f5bc0 CMessagePlaySound::CMessagePlaySound(soundId, text, circle,
caller, target) -- ctor.

Evidence docs/evidence/4F5BC0.md: thiscall ret 0x14; pure field
placement -- vptr 0x84c348 (vptr_norm), base CMessage(caller, target)
at +4 (target) / +8 (caller), then m_showText +0xC = p2, m_showCircle
+0x10 = p3, m_soundId BYTE +0x14 = p1 (src/CMessage.h: CMessagePlaySound
size 0x18).  Ours is the identical base-ctor call plus the three member
stores.  First instance of the field-placement shape for this batch
(clones: c4f5d30, c4f5d70, c4f5d90, c4f5dc0, c4f5df0, c4f5f20,
c4f5f40, c4f5f80, c4f60b0, c4f5eb0, c4f5ee0).  Sub-dword params
(soundId BYTE) are seeded full-width identically on both sides so the
byte read compares equal.  Sets: plain, zero, extreme.
"""

CASE = {
    'name': 'CMessagePlaySound::CMessagePlaySound',
    'short': 'PlaySound ctor: vptr + base + text/circle/soundId fields',
    'exe': 0x4f5bc0,
    'ours': 'CMessagePlaySound::CMessagePlaySound',
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySound',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    args = []
    for nm in ('soundId', 'text', 'circle', 'caller', 'target'):
        b = blk_alloc(4)
        args.append((nm, b, 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    for nm, b, _, _ in args:
        m.uc.mem_write(b, struct.pack('<I', inp[nm] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-plain': dict(soundId=0x2A, text=1, circle=1,
                       caller=0x11223344, target=0x55667788),
    'set2-zero': dict(soundId=0, text=0, circle=0, caller=0, target=0),
    'set3-extreme': dict(soundId=0xFF, text=0x80000000, circle=0xFFFFFFFF,
                         caller=0xFFFFFFFF, target=0x80000000),
}
