"""0x5C0EA0 CInfGame::ApplyVolumeSliders(this, BOOLEAN ambients), __thiscall
ret 4.

Every mixer channel gets one of the volume options.  Channel 6 follows the
voice slider (0x5C0F69 mov ecx,[ecx+18h]).  The exe calls SetVolume on the
channel object from the mixer's pointer array (+0x420 of the chitin), ours
calls SetChannelVolumeFast(channel, volume); both are recorded as the pair.
"""
import struct

import effect_fixture as fx

CASE = fx.case(0x5C0EA0, 'CInfGame', name='ApplyVolumeSliders', sig='QAEXE@Z',
               returns='void', this_size=0x4C00, extra={
                   'chitin_orig': 0x8CF6DC,
                   'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
                   'music_orig': 0x7AC480,
                   'music_ours': ('map', '?SetMusicVolume@CSoundMixer@@QAEXH@Z'),
                   'channel_orig': 0x7AAD30,
                   'channel_ours': ('map', '?SetChannelVolumeFast@CSoundMixer@@QAEXHH@Z'),
                   'update_orig': 0x7ABBA0,
                   'update_ours': ('map', '?UpdateSoundList@CSoundMixer@@QAEXXZ'),
               })
CHANNELS = 0x100


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, a = blk_alloc(0x4C00), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C00, [('ambients', a, 4, 'val')])
    m.set_arg('ambients', 0, struct.pack('<I', inp['ambients']))
    for k, (off, name) in enumerate(((0x4402, 'm_nVolumeMusic'), (0x4406, 'm_nVolumeSFX'),
                                     (0x440A, 'm_nVolumeVoices'), (0x440E, 'm_nVolumeAmbients'))):
        m.set_this(fx.game_offset(pe, side, off, 'm_cOptions', name), struct.pack('<I', 10 + k))
    chitin = m._bump(0x5000)
    table = m._bump(4 * 32)
    objs = m._bump(CHANNELS * 32)
    for k in range(32):
        m.uc.mem_write(table + 4 * k, struct.pack('<I', objs + CHANNELS * k))
    m.uc.mem_write(chitin + 0x420, struct.pack('<I', table))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    def channel(mc, raw):
        if side == 'orig':
            return 0, [(raw[0] - objs) // CHANNELS, raw[1]]
        return 0, [raw[1], raw[2]]
    m.add_stub(dict(name='music', kind='code', addr=addrs['music_' + side], conv='thiscall',
                    nargs=1, pop=4, arg_masks=[0, None], default={'ret': 0}))
    n = 1 if side == 'orig' else 2
    m.add_stub(dict(name='channel', kind='code', addr=addrs['channel_' + side], conv='thiscall',
                    nargs=n, pop=4 * n, action=channel))
    m.add_stub(dict(name='update', kind='code', addr=addrs['update_' + side], conv='thiscall',
                    nargs=0, pop=0, arg_masks=[0], default={'ret': 0}))
    return m


SETS = {'set1-no-ambients': dict(ambients=0), 'set2-ambients': dict(ambients=1),
        'set3-other': dict(ambients=2)}
