"""0x4258D0 CBaldurChitin::OnMultiplayerSessionOpen(sJoined, sDropped, sLeft):
starts GameSpy for a TCP/IP host that asked for it, fetches the three chat
lines and clears every chat log.  (The exe also clears the multiplayer
screen's, 0x64D690; ours has no such screen, so it stays unset here.)"""
import gfx_model as gm
import lib_model

STUBS = {
    'Hosting': (None, '?GetSessionHosting@CNetwork@@QAEEXZ', 'thiscall', 0),
    'Type': (0x7A5520, '?GetServiceProviderType@CNetwork@@QAEEHAAH@Z', 'thiscall', 2),
    'Ini': (('iat', 0x847310), '?GetPrivateProfileIntA@@YAIPBD0H0@Z', ('stdcall', 'cdecl'), 4),
    'Spy': (0x4D2060, '?sub_4D2060@CGameSpy@@QAEEXZ', 'thiscall', 0),
    'Address': (0x7A73D0, '?sub_7A73D0@CNetwork@@QAEXAAVCString@@@Z', 'thiscall', 1),
    'Fetch': (0x7941D0, '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z', 'thiscall', 2),
    'ClearLog': (0x442CA0, '?ClearMessages@CChatBuffer@@QAEXXZ', 'thiscall', 0),
    'ClearWorld': (0x692690, '?ClearChatMessages@CScreenWorld@@QAEXXZ', 'thiscall', 0),
    'ClearMap': (0x6A01C0, '?ClearChatMessages@CScreenWorldMap@@QAEXXZ', 'thiscall', 0),
    'SoundCtor': (0x7A8BB0, '??0CSound@@QAE@XZ', 'thiscall', 0),
    'SoundDtor': (0x7A8E20, '??1CSound@@UAE@XZ', 'thiscall', 0),
    'IniName': (None, '?GetIniFileName@CBaldurChitin@@UAEPBDXZ', 'thiscall', 0),
}
CASE = gm.case(0x4258D0, '?OnMultiplayerSessionOpen@CBaldurChitin@@UAEXAAVCString@@00@Z',
               'CBaldurChitin::OnMultiplayerSessionOpen', 'void', STUBS,
               data={'gbal': (0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
                     'vt_ours': (None, '??_7CBaldurChitin@@6B@'),
                     'tcp': (0x85E64C, '?SERV_PROV_TCP_IP@CNetwork@@2HB')})
CASE['extra'].update(lib_model.extra('cstring'))
SETS = {f'host{h}-tcp{t}-spy{s}-roger{r}': dict(h=h, t=t, s=s, r=r, engines=3)
        for h in (0, 1) for t in (0, 1) for s in (0, 1) for r in (0, 1, 2)}
SETS['no-engines'] = dict(h=1, t=1, s=1, r=1, engines=0)
SETS['one-engine'] = dict(h=0, t=1, s=1, r=1, engines=1)
SETS['host2'] = dict(h=2, t=1, s=1, r=1, engines=3)


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)
    this = gm.CHITIN
    net = this + g.off('CChitin', 'cNetwork')
    name = g.blob(b'.\\icewind2.ini')
    worlds = {n: g.blob(b'') for n in ('m_pEngineWorld', 'm_pEngineWorldMap')}
    for i, (n, a) in enumerate(worlds.items()):
        g.poke(this + g.off('CBaldurChitin', n), 'I', a if inp['engines'] >> i & 1 else 0)
    g.poke(net + 0x1C, 'I', 2) if side == 'orig' else g.poke(net + g.off('CNetwork', 'm_nServiceProvider'), 'I', 2)
    if side == 'orig':
        g.poke(this + 0x1033, 'B', inp['h'])
    text = lambda p: lib.chars(p) if p else None

    def kind(this_, n, out):
        g.write(out, 'I', tcp if inp['t'] else tcp + 1)
        return 1, [this_ == net, n]

    def fetch(this_, i, res):
        lib.put(res, b'line %d' % i)
        return 1, [this_ == gm.CHITIN + g.off('CBaldurChitin', 'm_cTlkTable'), i]

    def ini(sec, key, default, path):
        s = text(sec)
        return inp['s'] if s == b'GameSpy' else inp['r'], [s, text(key), default, text(path)]
    g.on('Hosting', lambda t: (inp['h'], None))
    g.on('Type', kind)
    g.on('Ini', ini)
    g.on('Spy', lambda t: (1, [t == gm.CHITIN + g.off('CBaldurChitin', 'cGameSpy')]))
    g.on('Address', lambda t, s: (0, [t == net]))
    g.on('Fetch', fetch)
    g.on('ClearLog', lambda t: (0, ['log']))
    g.on('ClearWorld', lambda t: (0, [t == worlds['m_pEngineWorld']]))
    g.on('ClearMap', lambda t: (0, [t == worlds['m_pEngineWorldMap']]))
    for k in ('SoundCtor', 'SoundDtor'):
        g.on(k, lambda t: (t, None))
    g.on('IniName', lambda t: (name, None))
    outs = [g.string(b'old') for _ in range(3)]
    m = g.start(outs, this=this)
    lib = lib_model.Lib(m, side, addrs)
    g.write(g.a('gbal'), 'I', this)
    tcp = g.read(g.a('tcp'), 'I')[0]
    if side == 'orig':
        vt = g.blob(b'')
        g.write(vt + 0xA0, 'I', g._model('IniName', 'thiscall', 0, g.on_IniName, rec=False))
        g.write(this, 'I', vt)
    else:
        g.write(this, 'I', g.a('vt_ours'))
    m.at_end.append(lambda: ['lines', [lib.get(o) for o in outs]])
    return m
