#define NOMINMAX
#include "render/hd_map.h"

#include <algorithm>
#include <array>
#include <cctype>
#include <cstring>
#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

#include "CChitin.h"
#include "CInfinity.h"
#include "CVidInf.h"
#include "CVidMode.h"
#include "CVidPalette.h"
#include "platform/area_pack.h"
#include "platform/ddraw_shim.h"
#include "platform/map_layer.h"
#include "platform/sprite_layer.h"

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
    };

    struct Noted {
        int x = 0;
        int y = 0;
        RECT clip {};
        std::shared_ptr<const platform::area_pack::Tile> tile;
        std::shared_ptr<const Original> original;
    };

    std::vector<Noted> g_noted;
    bool g_skip = false;
    bool g_skipNext = false;
    COLORREF g_tint = 0;
    COLORREF g_add = 0;
    std::map<std::pair<std::string, int>, std::shared_ptr<const Original>> g_originals;

    std::shared_ptr<const Original> OriginalOf(const std::string& name, INT nTile, CResTile* pRes)
    {
        const std::pair<std::string, int> key(name, nTile);
        const auto known = g_originals.find(key);
        if (known != g_originals.end()) {
            return known->second;
        }
        if (g_originals.size() > 4096) {
            g_originals.clear();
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

void BeginFrame()
{
    g_skip = g_skipNext;
    g_skipNext = false;
    if (platform::map_layer::Drawing()) {
        g_noted.clear();
        platform::map_layer::World().Clear();
        platform::area_pack::BeginFrame();
    }
}

void Note(CInfTileSet& tiles, INT nSurface, INT nTile, INT x, INT y, const RECT& rDest)
{
    if (g_skip || !platform::map_layer::Drawing() || nSurface != CVIDINF_SURFACE_BACK || g_pChitin->cVideo.m_nBpp != 32) {
        return;
    }
    CResInfTile* const pRes = tiles.m_pResTiles[nTile];
    std::string name(reinterpret_cast<const char*>(pRes->field_58.GetResRef()), RESREF_SIZE);
    name.resize(std::min(name.find('\0'), name.size()));
    std::transform(name.begin(), name.end(), name.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
    std::shared_ptr<const platform::area_pack::Tile> tile = platform::area_pack::Find(name, nTile, platform::map_layer::World().Factor());
    if (tile == nullptr) {
        return;
    }
    std::shared_ptr<const Original> original = OriginalOf(name, nTile, pRes);
    if (!original->good) {
        return;
    }
    g_tint = tiles.m_rgbTintColor;
    g_add = tiles.m_rgbAddColor;
    g_noted.push_back({ x, y, rDest, std::move(tile), std::move(original) });
}

void EndTiles(CVidMode* pVidMode)
{
    if (g_skip || !platform::map_layer::Drawing()) {
        return;
    }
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
            layer.Lay(n.x, n.y, clip, known ? nullptr : drawn.data(), n.tile, frame, pitch);
        } else {
            layer.Add(n.x, n.y, n.clip, known ? nullptr : drawn.data(), n.tile, frame, pitch);
        }
    }
    pBack->Unlock(ddsd.lpSurface);
    g_noted.clear();
}

}
