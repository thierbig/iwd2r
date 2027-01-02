#define NOMINMAX
#include "platform/affinity.h"
#include "platform/present_backend.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace platform::present {

namespace {

    // An overlay the output's size, kept while its version stays.
    struct Sheet {
        SDL_Texture* texture = nullptr;
        int width = 0;
        int height = 0;
        uint64_t version = 0;
    };

    // The SDL_Renderer path the presenter always had: one streaming
    // texture, nearest-neighbour when scaled, the whole frame through the
    // renderer's logical presentation (stretched windowed, letterboxed
    // fullscreen).
    class ClassicBackend : public Backend {
    public:
        bool Init(SDL_Window* window) override
        {
            if (!window) {
                error = "the classic presenter needs a window";
                return false;
            }
            window_ = window;
            return true;
        }

        void Shutdown() override
        {
            for (Sheet* const s : { &ui_, &text_, &overlay_ }) {
                if (s->texture)
                    SDL_DestroyTexture(s->texture);
                *s = {};
            }
            if (worldTexture_) {
                SDL_DestroyTexture(worldTexture_);
                worldTexture_ = nullptr;
            }
            worldTextureWidth_ = 0;
            worldTextureHeight_ = 0;
            if (texture_) {
                SDL_DestroyTexture(texture_);
                texture_ = nullptr;
            }
            if (renderer_) {
                SDL_DestroyRenderer(renderer_);
                renderer_ = nullptr;
            }
            textureWidth_ = 0;
            textureHeight_ = 0;
            window_ = nullptr;
            shown_ = {};
        }

        bool BeginFrame() override
        {
            frameReady_ = false;
            worldWidth_ = 0;
            worldHeight_ = 0;
            return window_ != nullptr;
        }

        void Upload(const uint32_t* xrgb, int w, int h, int pitch) override
        {
            if (!EnsureTexture(w, h))
                return;
            SDL_UpdateTexture(texture_, nullptr, xrgb, pitch);
            frameReady_ = true;
            cleared_ = false;
        }

        void DrawRegion(const compose::Region& region, Filter) override
        {
            if (!frameReady_)
                return;
            if (region.scale <= 0) {
                // Windowed, the client area is the virtual screen and the
                // frame fills it (stretch only matters on high-DPI displays
                // or a mismatched window); fullscreen, the mode is
                // letterboxed onto the desktop. WindowToFrame maps the mouse
                // through the same presentation.
                SDL_SetRenderLogicalPresentation(renderer_, textureWidth_, textureHeight_,
                    letterbox ? SDL_LOGICAL_PRESENTATION_LETTERBOX : SDL_LOGICAL_PRESENTATION_STRETCH);
                // A composition region leaves the texture nearest (below);
                // the whole frame is drawn with the mode it was made with.
                SDL_SetTextureScaleMode(texture_, Doubled() ? SDL_SCALEMODE_NEAREST : textureScaleMode_);
                Clear();
                SDL_RenderTexture(renderer_, texture_, nullptr, nullptr);
                int ow = 0;
                int oh = 0;
                if (SDL_GetRenderOutputSize(renderer_, &ow, &oh)) {
                    const SDL_FRect d = WholeFrameRect(textureWidth_, textureHeight_, ow, oh, letterbox);
                    Place(region.frame, d, region.ui);
                }
                return;
            }
            // A composition region: its frame rect at its scale from its
            // window rect's top-left, in output pixels.
            SDL_SetRenderLogicalPresentation(renderer_, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
            const bool whole = std::fabs(region.scale - std::round(region.scale)) < 1e-3f;
            SDL_SetTextureScaleMode(texture_, whole ? SDL_SCALEMODE_NEAREST : SharpMode());
            Clear();
            const RECT& f = region.frame;
            const SDL_FRect src = { static_cast<float>(f.left), static_cast<float>(f.top),
                static_cast<float>(f.right - f.left), static_cast<float>(f.bottom - f.top) };
            // Regions count in WindowUnit, the renderer's output in pixels.
            const FramePlacement now = Now();
            const float px = now.pixelsX / WindowUnit();
            const float py = now.pixelsY / WindowUnit();
            const float s = region.scale;
            const SDL_FRect dst = { static_cast<float>(region.window.left) * px, static_cast<float>(region.window.top) * py,
                src.w * s * px, src.h * s * py };
            SDL_RenderTexture(renderer_, texture_, &src, &dst);
            Place(region.frame, dst, region.ui);
        }

        bool Filters() const override { return false; }

        uint32_t* OpenWorld(int w, int h, int* pitch) override
        {
            worldWidth_ = 0;
            worldHeight_ = 0;
            if (!frameReady_)
                return nullptr;
            if (worldTexture_ && (worldTextureWidth_ < w || worldTextureHeight_ < h)) {
                SDL_DestroyTexture(worldTexture_);
                worldTexture_ = nullptr;
            }
            if (!worldTexture_) {
                worldTextureWidth_ = std::max(w, worldTextureWidth_);
                worldTextureHeight_ = std::max(h, worldTextureHeight_);
                worldTexture_ = SDL_CreateTexture(renderer_, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING, worldTextureWidth_, worldTextureHeight_);
                if (!worldTexture_)
                    return nullptr;
            }
            const SDL_Rect r = { 0, 0, w, h };
            void* pixels = nullptr;
            int bytes = 0;
            if (!SDL_LockTexture(worldTexture_, &r, &pixels, &bytes))
                return nullptr;
            worldWidth_ = w;
            worldHeight_ = h;
            *pitch = bytes / 4;
            return static_cast<uint32_t*>(pixels);
        }

        void CloseWorld() override { SDL_UnlockTexture(worldTexture_); }

        void DrawWorld(const SDL_FRect& dest, const RECT& clip, Filter filter) override
        {
            if (!frameReady_ || !worldTexture_ || worldWidth_ <= 0)
                return;
            int lw = 0;
            int lh = 0;
            SDL_RendererLogicalPresentation mode = SDL_LOGICAL_PRESENTATION_DISABLED;
            SDL_GetRenderLogicalPresentation(renderer_, &lw, &lh, &mode);
            SDL_SetRenderLogicalPresentation(renderer_, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
            SDL_SetTextureScaleMode(worldTexture_, filter == Filter::Smooth ? SDL_SCALEMODE_LINEAR : filter == Filter::Sharp ? SharpMode()
                                                                                                                             : SDL_SCALEMODE_NEAREST);
            const SDL_Rect r = { static_cast<int>(clip.left), static_cast<int>(clip.top), static_cast<int>(clip.right - clip.left), static_cast<int>(clip.bottom - clip.top) };
            const SDL_FRect src = { 0.0f, 0.0f, static_cast<float>(worldWidth_), static_cast<float>(worldHeight_) };
            SDL_SetRenderClipRect(renderer_, &r);
            SDL_RenderTexture(renderer_, worldTexture_, &src, &dest);
            SDL_SetRenderClipRect(renderer_, nullptr);
            SDL_SetRenderLogicalPresentation(renderer_, lw, lh, mode);
        }

        // SDL's own sharp filter; the drivers without it would take the
        // nearest pixel.
        SDL_ScaleMode SharpMode() const
        {
            const char* const name = SDL_GetRendererName(renderer_);
            const std::string driver = name != nullptr ? name : "";
            return driver == "direct3d" || driver == "software" ? SDL_SCALEMODE_LINEAR : SDL_SCALEMODE_PIXELART;
        }

        std::string DeviceName() const override
        {
            const char* const name = renderer_ ? SDL_GetRendererName(renderer_) : nullptr;
            std::string text = name ? name : "no renderer";
            // OpenGL names the card behind it.
            using GetString = const unsigned char* (*)(unsigned);
            const GetString get = text.compare(0, 6, "opengl") == 0 && SDL_GL_GetCurrentContext() ? reinterpret_cast<GetString>(SDL_GL_GetProcAddress("glGetString")) : nullptr;
            const unsigned char* const card = get ? get(0x1F01) : nullptr; // GL_RENDERER
            if (card)
                text += std::string(" ") + reinterpret_cast<const char*>(card);
            return text;
        }

        bool OutputSize(int* w, int* h) override
        {
            return frameReady_ && renderer_ && SDL_GetRenderOutputSize(renderer_, w, h) && *w > 0 && *h > 0;
        }

        // The overlay as one texture the output's size, premultiplied,
        // drawn 1:1 over the whole output with the logical presentation
        // off (and put back after: the mouse maps through it).
        void DrawText(const text::Overlay& overlay) override { Blend(text_, overlay); }
        void DrawUi(const text::Overlay& overlay) override { Blend(ui_, overlay); }
        void DrawOverlay(const text::Overlay& overlay) override { Blend(overlay_, overlay); }

        void Blend(Sheet& s, const text::Overlay& overlay)
        {
            if (!frameReady_ || overlay.width <= 0 || overlay.height <= 0)
                return;
            if (!s.texture || s.width != overlay.width || s.height != overlay.height) {
                if (s.texture)
                    SDL_DestroyTexture(s.texture);
                s.texture = SDL_CreateTexture(renderer_, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, overlay.width, overlay.height);
                if (!s.texture)
                    return;
                SDL_SetTextureBlendMode(s.texture, SDL_BLENDMODE_BLEND_PREMULTIPLIED);
                SDL_SetTextureScaleMode(s.texture, SDL_SCALEMODE_NEAREST);
                s.width = overlay.width;
                s.height = overlay.height;
                s.version = 0;
            }
            if (s.version != overlay.version) {
                SDL_Rect r = { 0, 0, overlay.width, overlay.height };
                if (s.version + 1 == overlay.version) {
                    r = { static_cast<int>(overlay.dirty.left), static_cast<int>(overlay.dirty.top),
                        static_cast<int>(overlay.dirty.right - overlay.dirty.left), static_cast<int>(overlay.dirty.bottom - overlay.dirty.top) };
                }
                if (r.w > 0 && r.h > 0) {
                    const uint32_t* first = overlay.pixels.data() + static_cast<size_t>(r.y) * static_cast<size_t>(overlay.width) + static_cast<size_t>(r.x);
                    SDL_UpdateTexture(s.texture, &r, first, overlay.width * 4);
                }
                s.version = overlay.version;
            }
            if (overlay.empty)
                return;
            int lw = 0;
            int lh = 0;
            SDL_RendererLogicalPresentation mode = SDL_LOGICAL_PRESENTATION_DISABLED;
            SDL_GetRenderLogicalPresentation(renderer_, &lw, &lh, &mode);
            SDL_SetRenderLogicalPresentation(renderer_, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
            SDL_RenderTexture(renderer_, s.texture, nullptr, nullptr);
            SDL_SetRenderLogicalPresentation(renderer_, lw, lh, mode);
        }

        void EndFrame() override
        {
            if (frameReady_)
                shown_ = Now();
            if (frameReady_ && !offscreen)
                SDL_RenderPresent(renderer_);
        }

        // The output as drawn by the last frame; only meaningful after an
        // offscreen frame (a presented back buffer is undefined).
        bool Readback(std::vector<uint32_t>* xrgb, int* w, int* h) override
        {
            if (!renderer_)
                return false;
            // The whole output, not the logical presentation's viewport.
            SDL_SetRenderLogicalPresentation(renderer_, 0, 0, SDL_LOGICAL_PRESENTATION_DISABLED);
            SDL_Surface* shot = SDL_RenderReadPixels(renderer_, nullptr);
            if (!shot)
                return false;
            SDL_Surface* converted = SDL_ConvertSurface(shot, SDL_PIXELFORMAT_XRGB8888);
            SDL_DestroySurface(shot);
            if (!converted)
                return false;
            *w = converted->w;
            *h = converted->h;
            xrgb->assign(static_cast<size_t>(converted->w) * static_cast<size_t>(converted->h), 0u);
            for (int y = 0; y < converted->h; y++) {
                const uint32_t* row = reinterpret_cast<const uint32_t*>(
                    static_cast<const uint8_t*>(converted->pixels) + static_cast<size_t>(y) * static_cast<size_t>(converted->pitch));
                for (int x = 0; x < converted->w; x++)
                    (*xrgb)[static_cast<size_t>(y) * static_cast<size_t>(converted->w) + static_cast<size_t>(x)] = row[x] & 0xFFFFFFu;
            }
            SDL_DestroySurface(converted);
            return true;
        }

        bool WindowToFrame(float x, float y, float* fx, float* fy) override
        {
            if (Dense())
                return shown_.ToFrame(x, y, fx, fy);
            return renderer_ && texture_ && SDL_RenderCoordinatesFromWindow(renderer_, x, y, fx, fy);
        }

        bool FrameToWindow(float fx, float fy, float* x, float* y) override
        {
            if (Dense())
                return shown_.ToWindow(fx, fy, x, y);
            return renderer_ && texture_ && SDL_RenderCoordinatesToWindow(renderer_, fx, fy, x, y);
        }

        bool FrameSize(int* w, int* h) override
        {
            if (!renderer_ || !texture_)
                return false;
            *w = textureWidth_;
            *h = textureHeight_;
            return true;
        }

    private:
        // The whole frame in the output as both are now.
        FramePlacement Now() const
        {
            FramePlacement p;
            p.frameW = textureWidth_;
            p.frameH = textureHeight_;
            p.letterbox = letterbox;
            int ww = 0;
            int wh = 0;
            if (SDL_GetRenderOutputSize(renderer_, &p.outW, &p.outH) && SDL_GetWindowSize(window_, &ww, &wh) && ww > 0 && wh > 0) {
                p.pixelsX = static_cast<float>(p.outW) / static_cast<float>(ww);
                p.pixelsY = static_cast<float>(p.outH) / static_cast<float>(wh);
            }
            return p;
        }

        // The last frame went to a window with more pixels than points
        // (Retina). SDL maps the mouse through the logical presentation, which
        // is off while an overlay is drawn and after a Readback; one point is
        // one frame pixel then only where points are pixels.
        bool Dense() const { return shown_.pixelsX > 1.0f || shown_.pixelsY > 1.0f; }

        // Whether such a window shows the frame at a whole scale, where its
        // pixels can stay hard at Scale 1 too.
        bool Doubled() const
        {
            const FramePlacement p = Now();
            if (p.pixelsX <= 1.0f || p.frameW <= 0 || p.frameH <= 0)
                return false;
            const SDL_FRect d = WholeFrameRect(p.frameW, p.frameH, p.outW, p.outH, p.letterbox);
            const float s = d.w / static_cast<float>(p.frameW);
            return s == std::floor(s) && d.h == s * static_cast<float>(p.frameH);
        }

        bool EnsureTexture(int width, int height)
        {
            if (!renderer_) {
                const LooseThreads loose; // the driver's
                renderer_ = SDL_CreateRenderer(window_, nullptr);
                if (!renderer_)
                    renderer_ = SDL_CreateRenderer(window_, "software");
                if (!renderer_)
                    return false;
            }
            if (texture_ && (textureWidth_ != width || textureHeight_ != height)) {
                SDL_DestroyTexture(texture_);
                texture_ = nullptr;
            }
            if (!texture_) {
                texture_ = SDL_CreateTexture(renderer_, SDL_PIXELFORMAT_XRGB8888, SDL_TEXTUREACCESS_STREAMING, width, height);
                if (!texture_)
                    return false;
                // Scaled frames keep their pixels square and sharp; at
                // Scale 1 the texture keeps SDL's default.
                if (windowScale > 1)
                    SDL_SetTextureScaleMode(texture_, SDL_SCALEMODE_NEAREST);
                if (!SDL_GetTextureScaleMode(texture_, &textureScaleMode_))
                    textureScaleMode_ = windowScale > 1 ? SDL_SCALEMODE_NEAREST : SDL_SCALEMODE_LINEAR;
                textureWidth_ = width;
                textureHeight_ = height;
            }
            return true;
        }

        // A region's placement in output pixels, for the text overlay.
        void Place(const RECT& frame, const SDL_FRect& d, bool ui)
        {
            const float fw = static_cast<float>(frame.right - frame.left);
            const float fh = static_cast<float>(frame.bottom - frame.top);
            if (fw <= 0.0f || fh <= 0.0f)
                return;
            text::Placement p;
            p.frame = frame;
            p.x = d.x;
            p.y = d.y;
            p.sx = d.w / fw;
            p.sy = d.h / fh;
            p.clip = { static_cast<LONG>(SDL_floorf(d.x)), static_cast<LONG>(SDL_floorf(d.y)),
                static_cast<LONG>(SDL_ceilf(d.x + d.w)), static_cast<LONG>(SDL_ceilf(d.y + d.h)) };
            p.ui = ui;
            placed.push_back(p);
        }

        // Black under the first region of a frame; later regions add to it.
        void Clear()
        {
            if (cleared_)
                return;
            SDL_SetRenderDrawColor(renderer_, 0, 0, 0, 255);
            SDL_RenderClear(renderer_);
            cleared_ = true;
        }

        SDL_Window* window_ = nullptr;
        SDL_Renderer* renderer_ = nullptr;
        SDL_Texture* texture_ = nullptr;
        int textureWidth_ = 0;
        int textureHeight_ = 0;
        // The scale mode texture_ was made with (EnsureTexture).
        SDL_ScaleMode textureScaleMode_ = SDL_SCALEMODE_LINEAR;
        bool frameReady_ = false;
        FramePlacement shown_; // the last frame's, for the mouse (Dense)
        bool cleared_ = false;
        // The world under the camera zoom: the texture only grows, the picture
        // is its top left part.
        SDL_Texture* worldTexture_ = nullptr;
        int worldTextureWidth_ = 0;
        int worldTextureHeight_ = 0;
        int worldWidth_ = 0; // this frame's picture, 0 for none
        int worldHeight_ = 0;
        Sheet ui_; // DrawUi
        Sheet text_; // DrawText
        Sheet overlay_; // DrawOverlay
    };

}

std::unique_ptr<Backend> MakeClassicBackend() { return std::make_unique<ClassicBackend>(); }

}
