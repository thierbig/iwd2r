#define NOMINMAX
#include "render/hd_map.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <cstring>
#include <memory>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "CChitin.h"
#include "CInfinity.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidPalette.h"
#include "CVisibility.h"
#include "platform/area_pack.h"
#include "platform/ddraw_shim.h"
#include "platform/frame_times.h"
#include "platform/map_layer.h"
#include "platform/sprite_layer.h"
#ifdef IWD2R_IWD2EE
#include "Iwd2eeUi.h"
#endif

namespace render::hd_map {

namespace {

    constexpr size_t kPixels = static_cast<size_t>(platform::area_pack::kTile) * platform::area_pack::kTile;
    // The flags CInfTileSet::RenderToPrimary and CVidTile::Render give an
    // area's tile: the tint and the add colour.
    constexpr DWORD kRealize = 0x20000 | 0x400000;

    // The game's own tile, copied once.
    struct Original {
        std::array<BYTE, kPixels> indices {};
        std::array<RGBQUAD, 256> palette {};
        bool good = false;
        // Its own pixels as a tile of the layer's, once they are asked for.
        mutable std::shared_ptr<const platform::area_pack::Tile> plain;
    };

    struct Noted {
        int x = 0;
        int y = 0;
        RECT clip {};
        std::shared_ptr<const platform::area_pack::Tile> tile;
        std::shared_ptr<const Original> original;
        bool foggy = false;
        platform::map_layer::Fog fog;
    };

    std::vector<Noted> g_noted;
    bool g_skip = false;
    bool g_skipNext = false;
    COLORREF g_tint = 0;
    COLORREF g_add = 0;
    size_t g_plain = 0; // tiles made by PlainOf that are kept
    using Name = std::pair<std::string, int>; // tile set, index
    struct NameHash {
        size_t operator()(const Name& name) const { return std::hash<std::string>()(name.first) ^ static_cast<size_t>(name.second) * 0x9E3779B1u; }
    };
    std::unordered_map<Name, std::shared_ptr<const Original>, NameHash> g_originals;

    std::shared_ptr<const Original> OriginalOf(const std::string& name, INT nTile, CResTile* pRes)
    {
        const Name key(name, nTile);
        const auto known = g_originals.find(key);
        if (known != g_originals.end()) {
            return known->second;
        }
        if (g_originals.size() > 4096) {
            g_originals.clear();
            g_plain = 0;
        }
        auto original = std::make_shared<Original>();
        if (pRes->Demand() != NULL) {
            const BYTE* const pData = pRes->GetTileData();
            if (pData != NULL && pRes->m_pPalette != NULL && pRes->GetTileSize() == platform::area_pack::kTile) {
                std::copy_n(pData, kPixels, original->indices.begin());
                std::copy_n(pRes->m_pPalette, original->palette.size(), original->palette.begin());
                original->good = true;
            }
            pRes->Release();
        }
        if (original->good) {
            g_originals.emplace(key, original);
        }
        return original;
    }

    // The game's tile in place of the pack's: each pixel factor times as wide.
    std::shared_ptr<const platform::area_pack::Tile> PlainOf(const Original& original, int factor)
    {
        if (original.plain != nullptr && original.plain->factor == factor) {
            return original.plain;
        }
        // Some 64 MB of them at 2x.
        if (++g_plain > static_cast<size_t>(4096 / (factor * factor))) {
            for (const auto& [key, known] : g_originals) {
                known->plain = nullptr;
            }
            g_plain = 1;
        }
        auto tile = std::make_shared<platform::area_pack::Tile>();
        tile->factor = factor;
        const size_t f = static_cast<size_t>(factor);
        const size_t side = static_cast<size_t>(platform::area_pack::kTile) * f;
        tile->pixels.resize(side * side);
        for (size_t i = 0; i < tile->pixels.size(); i++) {
            const RGBQUAD& c = original.palette[original.indices[i / side / f * static_cast<size_t>(platform::area_pack::kTile) + i % side / f]];
            tile->pixels[i] = static_cast<uint32_t>(c.rgbRed) << 16 | static_cast<uint32_t>(c.rgbGreen) << 8 | c.rgbBlue;
        }
        original.plain = tile;
        return tile;
    }

    // What the engine did to a tile of that code (CVisibilityMap::BltFogOWar):
    // the corners never seen in the low half of each square's, those out of
    // sight in the high one. False for a tile without fog.
    bool Dots(const TILE_CODE& tileCode, platform::map_layer::Fog* fog)
    {
#ifdef IWD2R_IWD2EE
        if (iwd2ee::SoftFog()) {
            return false; // it draws its own (ieex/ui_fog.cpp)
        }
#endif
        const std::array<BYTE, 4> codes = { tileCode.tileNW, tileCode.tileNE, tileCode.tileSW, tileCode.tileSE };
        bool any = false;
        for (size_t i = 0; i < codes.size(); i++) {
            fog->black[i] = (codes[i] & 15) == 15;
            fog->dots[i] = codes[i] != 0 && !fog->black[i];
            any = any || codes[i] != 0;
        }
        return any;
    }

    // The dark corners in and around each square of the tile whose first corner
    // is (left, top) of the map, held at its edges.
    void Corners(CVisibilityMap& map, int left, int top, platform::map_layer::Fog* fog)
    {
        for (size_t q = 0; q < fog->dots.size(); q++) {
            for (int i = 0; fog->dots[q] && i < 16; i++) {
                const LONG x = std::clamp<LONG>(left + static_cast<int>(q % 2) + i % 4 - 1, 0, map.m_nWidth - 1);
                const LONG y = std::clamp<LONG>(top + static_cast<int>(q / 2) + i / 4 - 1, 0, map.m_nHeight - 1);
                const LONG corner = y * map.m_nWidth + x;
                fog->unexplored[q] |= static_cast<uint16_t>((map.IsTileExplored(corner) ? 0 : 1) << i);
                fog->unseen[q] |= static_cast<uint16_t>((map.IsTileVisible(corner) ? 0 : 1) << i);
            }
        }
    }

    // The colours the engine gives a palette under the frame's light.
    std::array<DWORD, 256> Lit(std::array<RGBQUAD, 256> palette)
    {
        CVIDIMG_PALETTEAFFECT affects;
        std::memset(&affects, 0, sizeof(affects));
        affects.rgbTintColor = g_tint;
        affects.rgbAddColor = g_add;
        CVidPalette cPalette(CVidPalette::TYPE_RESOURCE);
        cPalette.SetPalette(palette.data(), 256, CVidPalette::TYPE_RESOURCE);
        std::array<DWORD, 256> lit {};
        cPalette.Realize(lit.data(), 32, kRealize, &affects, 255);
        return lit;
    }

    // The same for every level of each channel. The palette's first entries
    // are reserved and not lit: they are taken from a ramp the other way up.
    platform::map_layer::Light LightNow()
    {
        std::array<RGBQUAD, 256> up {};
        std::array<RGBQUAD, 256> down {};
        for (size_t i = 0; i < up.size(); i++) {
            const BYTE v = static_cast<BYTE>(i);
            const BYTE w = static_cast<BYTE>(255 - i);
            up[i] = { v, v, v, 0 };
            down[i] = { w, w, w, 0 };
        }
        const std::array<DWORD, 256> a = Lit(up);
        const std::array<DWORD, 256> b = Lit(down);
        platform::map_layer::Light light;
        for (size_t i = 0; i < a.size(); i++) {
            const DWORD c = i < 128 ? b[255 - i] : a[i];
            light.r[i] = static_cast<uint8_t>(c >> 16);
            light.g[i] = static_cast<uint8_t>(c >> 8);
            light.b[i] = static_cast<uint8_t>(c);
        }
        return light;
    }

}

void SkipPass() { g_skipNext = true; }

bool Skipped() { return g_skip; }

void BeginFrame()
{
    g_skip = g_skipNext;
    g_skipNext = false;
    if (platform::map_layer::Drawing()) {
        g_noted.clear();
        platform::map_layer::World().Clear();
        // A pass that asks for no tile would call off those still being read.
        if (!g_skip) {
            platform::area_pack::BeginFrame();
        }
    }
}

void Note(CInfTileSet& tiles, INT nSurface, INT nTile, INT x, INT y, const RECT& rDest, const TILE_CODE& tileCode)
{
    if (g_skip || !platform::map_layer::Drawing() || nSurface != CVIDINF_SURFACE_BACK || g_pChitin->cVideo.m_nBpp != 32) {
        return;
    }
    CResInfTile* const pRes = tiles.m_pResTiles[nTile];
    std::string name(reinterpret_cast<const char*>(pRes->field_58.GetResRef()), RESREF_SIZE);
    name.resize(std::min(name.find('\0'), name.size()));
    std::transform(name.begin(), name.end(), name.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
    std::shared_ptr<const platform::area_pack::Tile> tile = platform::area_pack::Find(name, nTile, platform::map_layer::World().Factor());
    platform::map_layer::Fog fog;
    const bool foggy = Dots(tileCode, &fog);
    if (tile == nullptr && !foggy) {
        return;
    }
    std::shared_ptr<const Original> original = OriginalOf(name, nTile, pRes);
    if (!original->good) {
        return;
    }
    if (tile == nullptr) {
        tile = PlainOf(*original, platform::map_layer::World().Factor());
    }
    g_tint = tiles.m_rgbTintColor;
    g_add = tiles.m_rgbAddColor;
    g_noted.push_back({ x, y, rDest, std::move(tile), std::move(original), foggy, fog });
}

void EndTiles(CInfinity& view, CVidMode* pVidMode, CVisibilityMap& map)
{
    if (g_skip || !platform::map_layer::Drawing()) {
        return;
    }
    const platform::frame_times::Scope timed(platform::frame_times::Part::Map);
    platform::map_layer::Layer& layer = platform::map_layer::World();
    IDirectDrawSurface* const pBack = pVidMode->pSurfaces[CVIDINF_SURFACE_BACK];
    const bool direct = platform::sprites::Direct();
    DDSURFACEDESC ddsd = {};
    ddsd.dwSize = sizeof(ddsd);
    if (g_noted.empty() || pBack == NULL || pBack->Lock(NULL, &ddsd, direct ? DDLOCK_WAIT : DDLOCK_WAIT | DDLOCK_READONLY, NULL) != DD_OK) {
        return;
    }
    const int width = static_cast<int>(ddsd.dwWidth);
    const int height = static_cast<int>(ddsd.dwHeight);
    layer.BeginFrame(direct ? 0 : width, direct ? 0 : height, LightNow());
    std::array<uint32_t, kPixels> drawn {};
    CSingleLock lock(&map.m_critSect, FALSE);
    lock.Lock(INFINITE);
    for (Noted& n : g_noted) {
        if (n.foggy) {
            Corners(map, (n.x - view.rViewPort.left + view.nCurrentX) / platform::map_layer::kFogSquare, (n.y - view.rViewPort.top + view.nCurrentY) / platform::map_layer::kFogSquare, &n.fog);
        }
    }
    lock.Unlock();
    for (const Noted& n : g_noted) {
        const bool known = layer.Knows(*n.tile);
        if (!known) {
            const std::array<DWORD, 256> lit = Lit(n.original->palette);
            for (size_t i = 0; i < kPixels; i++) {
                drawn[i] = lit[n.original->indices[i]];
            }
        }
        uint32_t* const frame = static_cast<uint32_t*>(ddsd.lpSurface);
        const int pitch = static_cast<int>(ddsd.lPitch / 4);
        if (direct) {
            const RECT clip = { std::max<LONG>(n.clip.left, 0), std::max<LONG>(n.clip.top, 0), std::min<LONG>(n.clip.right, width), std::min<LONG>(n.clip.bottom, height) };
            layer.Lay(n.x, n.y, clip, known ? nullptr : drawn.data(), n.tile, frame, pitch, n.foggy ? &n.fog : nullptr);
        } else {
            layer.Add(n.x, n.y, n.clip, known ? nullptr : drawn.data(), n.tile, frame, pitch, n.foggy ? &n.fog : nullptr);
        }
    }
    pBack->Unlock(ddsd.lpSurface);
    g_noted.clear();
}

}
