#define NOMINMAX
#include "platform/affinity.h"
#include "platform/present_backend.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace platform::present {

namespace testing {

    namespace {
        GpuFault& Fault()
        {
            static GpuFault fault = GpuFault::None;
            return fault;
        }
    }

    void SetGpuFault(GpuFault fault) { Fault() = fault; }

    GpuFault CurrentGpuFault() { return Fault(); }

    namespace {
        bool& SkipRcasFlag()
        {
            static bool skip = false;
            return skip;
        }
    }

    void SetSkipRcas(bool skip) { SkipRcasFlag() = skip; }

    GpuFault TakeAcquireFault()
    {
        const GpuFault f = Fault();
        if (f == GpuFault::AcquireOnce)
            Fault() = GpuFault::None;
        return f;
    }

}

namespace {

    // The frame texture and the render target hold XRGB8888 as it lies in
    // memory: bytes B, G, R, X.
    const SDL_GPUTextureFormat kFormat = SDL_GPU_TEXTUREFORMAT_B8G8R8A8_UNORM;

    // The fragment shaders' uniform block (std140: vec4s). params is read
    // by nis.frag only (x: sharpness).
    struct RegionUniforms {
        float frameRect[4]; // left, top, right, bottom in texels
        float dest[4]; // destination origin x, y; scale x, y
        float params[4];
    };

    // fsr_rcas.frag's uniform block.
    struct RcasUniforms {
        float clipRect[4]; // left, top, right, bottom in output pixels
        float params[4]; // x: RCAS's linear sharpness
    };

    // The pipelines, one per fragment shader.
    enum Pipeline {
        kNearest,
        kSharp,
        kSmooth,
        kEasu,
        kRcas,
        kNis,
        kOverlay, // the scalable text overlay, blended (text_overlay.h)
        kLit, // the world under the light map (lighting.h)
        kPipelineCount,
    };
    // Each pipeline's fragment shader and its uniform buffer count.
    struct PipelineInfo {
        const char* fragment;
        Uint32 uniformBuffers;
        Uint32 samplers = 1;
    };
    const PipelineInfo kPipelines[kPipelineCount] = {
        { "nearest.frag", 1 },
        { "sharp.frag", 1 },
        { "smooth.frag", 1 },
        { "fsr_easu.frag", 1 },
        { "fsr_rcas.frag", 1 },
        { "nis.frag", 2 }, // Region, Coefficients
        { "overlay.frag", 0 },
        { "lit.frag", 1, 3 },
    };

    // How a filter draws into the target.
    struct FilterInfo {
        Pipeline pipeline;
        bool linear; // the linear sampler (else nearest)
        bool easu; // FSR: an EASU pass first; the target pass reads its output with RcasUniforms
        bool coefficients; // NIS: push the coefficient tables as uniform buffer 1
    };

    FilterInfo Describe(Filter filter)
    {
        switch (filter) {
        case Filter::Nearest:
            break;
        case Filter::Sharp:
            return { kSharp, true, false, false };
        case Filter::Smooth:
            return { kSmooth, true, false, false };
        case Filter::Fsr:
            return { kRcas, false, true, false };
        case Filter::Nis:
            return { kNis, true, false, true };
        }
        return { kNearest, false, false, false };
    }

    // One region's draw, recorded by DrawRegion and issued by EndFrame.
    struct Draw {
        Filter filter;
        SDL_GPUViewport viewport;
        SDL_Rect scissor;
        bool world; // from the world's texture (DrawWorld)
        bool lit; // with the light map (LightWorld)
        SDL_Rect covered; // the pixels whose centres the viewport covers, inside the scissor
        RegionUniforms u;
    };

    // An overlay the output's size, kept while its version stays.
    struct Sheet {
        SDL_GPUTexture* texture = nullptr;
        int width = 0;
        int height = 0;
        SDL_GPUTransferBuffer* upload = nullptr;
        Uint32 uploadSize = 0;
        uint64_t version = 0;
        bool pending = false; // drawn with this frame
    };

    // The SDL3 GPU presenter: the frame is uploaded into a sampled texture,
    // each region is drawn as a viewport-sized triangle with its filter's
    // pipeline into a render target the output's size, and the target is
    // blitted to the swapchain. Without a window (or for a Readback frame)
    // the target is the result. FSR takes two passes: EASU draws its
    // regions into an intermediate texture the output's size, then RCAS
    // draws them from there into the target.
    class GpuBackend : public Backend {
    public:
        bool Init(SDL_Window* window) override
        {
            if (testing::CurrentGpuFault() == testing::GpuFault::Device) {
                error = "no device (test hook)";
                return false;
            }
            const LooseThreads loose; // the driver's
            device_ = SDL_CreateGPUDevice(SDL_GPU_SHADERFORMAT_SPIRV | SDL_GPU_SHADERFORMAT_MSL, false, nullptr);
            if (!device_) {
                error = std::string("no GPU device: ") + SDL_GetError();
                return false;
            }
            // Vulkan takes SPIR-V, Metal its own language.
            format_ = (SDL_GetGPUShaderFormats(device_) & SDL_GPU_SHADERFORMAT_SPIRV) != 0 ? SDL_GPU_SHADERFORMAT_SPIRV : SDL_GPU_SHADERFORMAT_MSL;
            if (window) {
                if (!SDL_ClaimWindowForGPUDevice(device_, window)) {
                    error = std::string("cannot claim the window: ") + SDL_GetError();
                    return false;
                }
                window_ = window;
                // Like the classic renderer: no vsync wait in Present. With
                // V-Sync a picture never changes halfway down the screen;
                // mailbox does that without the wait.
                const auto has = [&](SDL_GPUPresentMode m) { return SDL_WindowSupportsGPUPresentMode(device_, window_, m); };
                SDL_GPUPresentMode mode = SDL_GPU_PRESENTMODE_VSYNC;
                const char* name = "vsync";
                if (!VSync() && has(SDL_GPU_PRESENTMODE_IMMEDIATE)) {
                    mode = SDL_GPU_PRESENTMODE_IMMEDIATE;
                    name = "immediate";
                } else if (has(SDL_GPU_PRESENTMODE_MAILBOX)) {
                    mode = SDL_GPU_PRESENTMODE_MAILBOX;
                    name = "mailbox";
                }
                if (!SDL_SetGPUSwapchainParameters(device_, window_, SDL_GPU_SWAPCHAINCOMPOSITION_SDR, mode))
                    name = "vsync"; // as the window was claimed
                std::fprintf(stderr, "presenter: gpu shows pictures %s\n", name);
            } else if (offscreenWidth <= 0 || offscreenHeight <= 0) {
                error = "no window and no offscreen size";
                return false;
            }
            return CreatePipelines() && CreateSamplers();
        }

        void Shutdown() override
        {
            if (!device_)
                return;
            if (cmd_) {
                SDL_CancelGPUCommandBuffer(cmd_);
                cmd_ = nullptr;
            }
            SDL_WaitForGPUIdle(device_);
            draws_.clear();
            for (SDL_GPUGraphicsPipeline*& p : pipelines_) {
                if (p)
                    SDL_ReleaseGPUGraphicsPipeline(device_, p);
                p = nullptr;
            }
            for (SDL_GPUSampler*& s : samplers_) {
                if (s)
                    SDL_ReleaseGPUSampler(device_, s);
                s = nullptr;
            }
            if (frame_)
                SDL_ReleaseGPUTexture(device_, frame_);
            if (target_)
                SDL_ReleaseGPUTexture(device_, target_);
            if (easu_)
                SDL_ReleaseGPUTexture(device_, easu_);
            for (Sheet* const s : { &ui_, &text_, &overlay_ }) {
                if (s->texture)
                    SDL_ReleaseGPUTexture(device_, s->texture);
                if (s->upload)
                    SDL_ReleaseGPUTransferBuffer(device_, s->upload);
                *s = {};
            }
            if (upload_)
                SDL_ReleaseGPUTransferBuffer(device_, upload_);
            if (world_)
                SDL_ReleaseGPUTexture(device_, world_);
            if (worldUpload_)
                SDL_ReleaseGPUTransferBuffer(device_, worldUpload_);
            world_ = nullptr;
            worldUpload_ = nullptr;
            worldUploadSize_ = 0;
            worldTextureW_ = worldTextureH_ = 0;
            for (SDL_GPUTexture** const t : { &light_, &from_ }) {
                if (*t)
                    SDL_ReleaseGPUTexture(device_, *t);
                *t = nullptr;
            }
            for (SDL_GPUTransferBuffer** const t : { &lightUpload_, &fromUpload_ }) {
                if (*t)
                    SDL_ReleaseGPUTransferBuffer(device_, *t);
                *t = nullptr;
            }
            lightUploadSize_ = fromUploadSize_ = 0;
            lightW_ = lightH_ = 0;
            frame_ = nullptr;
            target_ = nullptr;
            easu_ = nullptr;
            targetW_ = targetH_ = 0;
            easuW_ = easuH_ = 0;
            frameW_ = frameH_ = 0;
            uploadSize_ = 0;
            upload_ = nullptr;
            if (window_)
                SDL_ReleaseWindowFromGPUDevice(device_, window_);
            window_ = nullptr;
            SDL_DestroyGPUDevice(device_);
            device_ = nullptr;
        }

        bool BeginFrame() override
        {
            lost = false;
            pass_ = nullptr;
            swapchain_ = nullptr;
            uploaded_ = false;
            worldW_ = worldH_ = 0;
            lit_ = false;
            ui_.pending = text_.pending = overlay_.pending = false;
            draws_.clear();
            const testing::GpuFault fault = testing::TakeAcquireFault();
            if (fault == testing::GpuFault::Acquire || fault == testing::GpuFault::AcquireOnce)
                return Lose("swapchain acquire failed (test hook)");
            cmd_ = SDL_AcquireGPUCommandBuffer(device_);
            if (!cmd_)
                return Lose("no command buffer");
            if (window_ && !offscreen) {
                Uint32 w = 0;
                Uint32 h = 0;
                if (!SDL_WaitAndAcquireGPUSwapchainTexture(cmd_, window_, &swapchain_, &w, &h)) {
                    SDL_CancelGPUCommandBuffer(cmd_);
                    cmd_ = nullptr;
                    return Lose("swapchain acquire failed");
                }
                if (!swapchain_ || fault == testing::GpuFault::NullSwapchain)
                    return NothingToDraw();
                outW_ = static_cast<int>(w);
                outH_ = static_cast<int>(h);
            } else if (fault == testing::GpuFault::NullSwapchain) {
                return NothingToDraw();
            } else if (window_) {
                SDL_GetWindowSizeInPixels(window_, &outW_, &outH_);
            } else {
                outW_ = offscreenWidth;
                outH_ = offscreenHeight;
            }
            // The window is in points; the target is in pixels.
            pixelsX_ = 1.0f;
            pixelsY_ = 1.0f;
            int pw = 0;
            int ph = 0;
            if (window_ && SDL_GetWindowSize(window_, &pw, &ph) && pw > 0 && ph > 0) {
                pixelsX_ = static_cast<float>(outW_) / static_cast<float>(pw);
                pixelsY_ = static_cast<float>(outH_) / static_cast<float>(ph);
            }
            if (outW_ <= 0 || outH_ <= 0 || !EnsureTexture(target_, targetW_, targetH_, outW_, outH_, SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER)) {
                Abandon();
                return Lose("no render target");
            }
            return true;
        }

        void Upload(const uint32_t* xrgb, int w, int h, int pitch) override
        {
            if (!cmd_)
                return;
            if (!EnsureTexture(frame_, frameW_, frameH_, w, h, SDL_GPU_TEXTUREUSAGE_SAMPLER)) {
                Lose("no frame texture");
                return;
            }
            if (!UploadPicture(frame_, upload_, uploadSize_, xrgb, w, h, pitch))
                return;
            uploaded_ = true;
            shown_.frameW = w;
            shown_.frameH = h;
        }

        bool Filters() const override { return true; }

        uint32_t* OpenWorld(int w, int h, int* pitch) override
        {
            worldW_ = 0;
            worldH_ = 0;
            if (!cmd_)
                return nullptr;
            if (!EnsureTexture(world_, worldTextureW_, worldTextureH_, std::max(w, worldTextureW_), std::max(h, worldTextureH_), SDL_GPU_TEXTUREUSAGE_SAMPLER)) {
                Lose("no world texture");
                return nullptr;
            }
            uint8_t* const pixels = MapPicture(worldUpload_, worldUploadSize_, w, h);
            if (!pixels)
                return nullptr;
            worldW_ = w;
            worldH_ = h;
            *pitch = w;
            return reinterpret_cast<uint32_t*>(pixels);
        }

        void CloseWorld() override { CopyPicture(world_, worldUpload_, worldW_, worldH_); }

        bool LightWorld(const lighting::Map& map, int scale) override
        {
            lit_ = false;
            if (!cmd_ || worldW_ <= 0 || map.width <= 0 || !pipelines_[kLit])
                return false;
            const SDL_GPUTextureFormat format = SDL_GPU_TEXTUREFORMAT_R16G16B16A16_FLOAT;
            const int w = std::max(map.width, lightW_);
            const int h = std::max(map.height, lightH_);
            int fromW = lightW_;
            int fromH = lightH_;
            if (!EnsureTexture(light_, lightW_, lightH_, w, h, SDL_GPU_TEXTUREUSAGE_SAMPLER, format)
                || !EnsureTexture(from_, fromW, fromH, w, h, SDL_GPU_TEXTUREUSAGE_SAMPLER, format))
                return false;
            if (!UploadLight(light_, lightUpload_, lightUploadSize_, map.light, map.width, map.height)
                || !UploadLight(from_, fromUpload_, fromUploadSize_, map.from, map.width, map.height))
                return false;
            lit_ = true;
            lightScale_ = scale;
            return true;
        }

        void DrawWorld(const SDL_FRect& dest, const RECT& clip, Filter filter) override
        {
            const int x0 = std::max({ static_cast<int>(std::floor(dest.x)), static_cast<int>(clip.left), 0 });
            const int y0 = std::max({ static_cast<int>(std::floor(dest.y)), static_cast<int>(clip.top), 0 });
            const int x1 = std::min({ static_cast<int>(std::ceil(dest.x + dest.w)), static_cast<int>(clip.right), outW_ });
            const int y1 = std::min({ static_cast<int>(std::ceil(dest.y + dest.h)), static_cast<int>(clip.bottom), outH_ });
            if (!cmd_ || worldW_ <= 0 || x1 <= x0 || y1 <= y0)
                return;
            Draw d = {};
            d.filter = filter;
            d.world = true;
            // The shaders place the picture by dest; the triangle only has to
            // cover the clip.
            d.viewport = { static_cast<float>(x0), static_cast<float>(y0), static_cast<float>(x1 - x0), static_cast<float>(y1 - y0), 0.0f, 1.0f };
            d.scissor = { x0, y0, x1 - x0, y1 - y0 };
            d.covered = d.scissor;
            d.u = {
                { 0.0f, 0.0f, static_cast<float>(worldW_), static_cast<float>(worldH_) },
                { dest.x, dest.y, dest.w / static_cast<float>(worldW_), dest.h / static_cast<float>(worldH_) },
                { sharpness, 0.0f, 0.0f, 0.0f },
            };
            if (lit_) {
                d.lit = true;
                const float texel = static_cast<float>(lightScale_ * lighting::Map::kCell);
                d.u.params[0] = filter == Filter::Smooth ? 0.0f : 1.0f;
                d.u.params[1] = static_cast<float>(lightScale_);
                d.u.params[2] = 1.0f / (texel * static_cast<float>(lightW_));
                d.u.params[3] = 1.0f / (texel * static_cast<float>(lightH_));
            }
            draws_.push_back(d);
        }

        void DrawRegion(const compose::Region& region, Filter filter) override
        {
            if (!cmd_ || !uploaded_)
                return;
            const RECT& f = region.frame;
            const float fw = static_cast<float>(f.right - f.left);
            const float fh = static_cast<float>(f.bottom - f.top);
            if (fw <= 0.0f || fh <= 0.0f)
                return;
            SDL_FRect dest;
            SDL_Rect clip;
            if (region.scale <= 0) {
                dest = WholeFrameRect(frameW_, frameH_, outW_, outH_, letterbox);
                clip = { 0, 0, outW_, outH_ };
            } else {
                const float s = region.scale;
                const RECT& win = region.window;
                const float px = pixelsX_ / WindowUnit();
                const float py = pixelsY_ / WindowUnit();
                dest = { static_cast<float>(win.left) * px, static_cast<float>(win.top) * py,
                    fw * s * px, fh * s * py };
                const int cx0 = static_cast<int>(std::lround(static_cast<float>(win.left) * px));
                const int cy0 = static_cast<int>(std::lround(static_cast<float>(win.top) * py));
                const int cx1 = static_cast<int>(std::lround(static_cast<float>(win.right) * px));
                const int cy1 = static_cast<int>(std::lround(static_cast<float>(win.bottom) * py));
                clip = { cx0, cy0, cx1 - cx0, cy1 - cy0 };
            }
            // The scissor: the destination's whole pixels, inside the region
            // and the target.
            const int x0 = std::max({ static_cast<int>(std::floor(dest.x)), clip.x, 0 });
            const int y0 = std::max({ static_cast<int>(std::floor(dest.y)), clip.y, 0 });
            const int x1 = std::min({ static_cast<int>(std::ceil(dest.x + dest.w)), clip.x + clip.w, outW_ });
            const int y1 = std::min({ static_cast<int>(std::ceil(dest.y + dest.h)), clip.y + clip.h, outH_ });
            if (x1 <= x0 || y1 <= y0)
                return;

            Draw d = {};
            // A region drawn one texel per output pixel is shown as it is:
            // fsr and nis would only sharpen the native-resolution world.
            const bool identity = dest.w == fw && dest.h == fh;
            d.filter = identity && (filter == Filter::Fsr || filter == Filter::Nis) ? Filter::Nearest : filter;
            d.viewport = { dest.x, dest.y, dest.w, dest.h, 0.0f, 1.0f };
            d.scissor = { x0, y0, x1 - x0, y1 - y0 };
            // The pixels rasterised: centres inside the viewport, in the
            // scissor. RCAS reads EASU's output only inside them.
            const int cx0 = std::max(x0, static_cast<int>(std::ceil(dest.x - 0.5f)));
            const int cy0 = std::max(y0, static_cast<int>(std::ceil(dest.y - 0.5f)));
            const int cx1 = std::min(x1, static_cast<int>(std::ceil(dest.x + dest.w - 0.5f)));
            const int cy1 = std::min(y1, static_cast<int>(std::ceil(dest.y + dest.h - 0.5f)));
            d.covered = { cx0, cy0, std::max(cx1 - cx0, 1), std::max(cy1 - cy0, 1) };
            d.u = {
                { static_cast<float>(f.left), static_cast<float>(f.top), static_cast<float>(f.right), static_cast<float>(f.bottom) },
                { dest.x, dest.y, dest.w / fw, dest.h / fh },
                { sharpness, 0.0f, 0.0f, 0.0f },
            };
            draws_.push_back(d);
            text::Placement p;
            p.frame = f;
            p.x = dest.x;
            p.y = dest.y;
            p.sx = dest.w / fw;
            p.sy = dest.h / fh;
            p.clip = { x0, y0, x1, y1 };
            p.ui = region.ui;
            placed.push_back(p);
        }

        bool OutputSize(int* w, int* h) override
        {
            if (!cmd_ || outW_ <= 0 || outH_ <= 0)
                return false;
            *w = outW_;
            *h = outH_;
            return true;
        }

        // The overlay: an output-sized texture, updated where it changed,
        // drawn by EndFrame after the regions with the blending pipeline.
        void DrawText(const text::Overlay& overlay) override { Take(text_, overlay); }
        void DrawUi(const text::Overlay& overlay) override { Take(ui_, overlay); }
        void DrawOverlay(const text::Overlay& overlay) override { Take(overlay_, overlay); }

        void Take(Sheet& s, const text::Overlay& overlay)
        {
            if (!cmd_ || overlay.width != outW_ || overlay.height != outH_ || overlay.width <= 0)
                return;
            if (!s.texture || s.width != overlay.width || s.height != overlay.height) {
                if (!EnsureTexture(s.texture, s.width, s.height, overlay.width, overlay.height, SDL_GPU_TEXTUREUSAGE_SAMPLER)) {
                    Lose("no overlay texture");
                    return;
                }
                s.version = 0;
            }
            if (s.version != overlay.version) {
                RECT r = { 0, 0, overlay.width, overlay.height };
                if (s.version + 1 == overlay.version)
                    r = overlay.dirty;
                const int w = static_cast<int>(r.right - r.left);
                const int h = static_cast<int>(r.bottom - r.top);
                if (w > 0 && h > 0 && !UploadOverlay(s, overlay, r))
                    return;
                s.version = overlay.version;
            }
            s.pending = !overlay.empty;
        }

        void EndFrame() override
        {
            if (!cmd_)
                return;
            if (!EasuPass())
                return;
            if (!BeginPass(target_))
                return;
            for (const Draw& d : draws_)
                Issue(d);
            draws_.clear();
            for (Sheet* const s : { &ui_, &text_, &overlay_ }) {
                if (s->pending)
                    IssueOverlay(*s);
                s->pending = false;
            }
            SDL_EndGPURenderPass(pass_);
            pass_ = nullptr;
            if (swapchain_) {
                SDL_GPUBlitInfo blit = {};
                blit.source.texture = target_;
                blit.source.w = static_cast<Uint32>(outW_);
                blit.source.h = static_cast<Uint32>(outH_);
                blit.destination.texture = swapchain_;
                blit.destination.w = static_cast<Uint32>(outW_);
                blit.destination.h = static_cast<Uint32>(outH_);
                blit.load_op = SDL_GPU_LOADOP_DONT_CARE;
                blit.filter = SDL_GPU_FILTER_NEAREST;
                SDL_BlitGPUTexture(cmd_, &blit);
            }
            SDL_GPUCommandBuffer* cmd = cmd_;
            cmd_ = nullptr;
            swapchain_ = nullptr;
            if (!SDL_SubmitGPUCommandBuffer(cmd)) {
                Lose("submit failed");
                return;
            }
            if (!lost) {
                shown_.outW = outW_;
                shown_.outH = outH_;
                shown_.pixelsX = pixelsX_;
                shown_.pixelsY = pixelsY_;
                shown_.letterbox = letterbox;
            }
        }

        bool Readback(std::vector<uint32_t>* xrgb, int* w, int* h) override
        {
            if (!device_ || !target_ || cmd_)
                return false;
            const Uint32 bytes = static_cast<Uint32>(targetW_) * static_cast<Uint32>(targetH_) * 4u;
            SDL_GPUTransferBufferCreateInfo info = {};
            info.usage = SDL_GPU_TRANSFERBUFFERUSAGE_DOWNLOAD;
            info.size = bytes;
            SDL_GPUTransferBuffer* down = SDL_CreateGPUTransferBuffer(device_, &info);
            if (!down)
                return false;
            bool ok = false;
            SDL_GPUCommandBuffer* cmd = SDL_AcquireGPUCommandBuffer(device_);
            if (cmd) {
                SDL_GPUCopyPass* copy = SDL_BeginGPUCopyPass(cmd);
                SDL_GPUTextureRegion from = {};
                from.texture = target_;
                from.w = static_cast<Uint32>(targetW_);
                from.h = static_cast<Uint32>(targetH_);
                from.d = 1;
                SDL_GPUTextureTransferInfo to = {};
                to.transfer_buffer = down;
                to.pixels_per_row = static_cast<Uint32>(targetW_);
                to.rows_per_layer = static_cast<Uint32>(targetH_);
                SDL_DownloadFromGPUTexture(copy, &from, &to);
                SDL_EndGPUCopyPass(copy);
                SDL_GPUFence* fence = SDL_SubmitGPUCommandBufferAndAcquireFence(cmd);
                if (fence) {
                    ok = SDL_WaitForGPUFences(device_, true, &fence, 1);
                    SDL_ReleaseGPUFence(device_, fence);
                }
            }
            if (ok) {
                const uint32_t* px = static_cast<const uint32_t*>(SDL_MapGPUTransferBuffer(device_, down, false));
                ok = px != nullptr;
                if (ok) {
                    // B, G, R, A bytes: XRGB8888 once alpha is dropped.
                    xrgb->assign(px, px + static_cast<size_t>(targetW_) * static_cast<size_t>(targetH_));
                    for (uint32_t& p : *xrgb)
                        p &= 0xFFFFFFu;
                    SDL_UnmapGPUTransferBuffer(device_, down);
                    *w = targetW_;
                    *h = targetH_;
                }
            }
            SDL_ReleaseGPUTransferBuffer(device_, down);
            return ok;
        }

        bool WindowToFrame(float x, float y, float* fx, float* fy) override { return shown_.ToFrame(x, y, fx, fy); }
        bool FrameToWindow(float fx, float fy, float* x, float* y) override { return shown_.ToWindow(fx, fy, x, y); }

        // The driver and the device's name, "vulkan <name>" or "metal <name>".
        std::string DeviceName() const override
        {
            const char* driver = device_ ? SDL_GetGPUDeviceDriver(device_) : nullptr;
            const char* name = device_ ? SDL_GetStringProperty(SDL_GetGPUDeviceProperties(device_), SDL_PROP_GPU_DEVICE_NAME_STRING, "") : "";
            return std::string(driver ? driver : "?") + (name && *name ? std::string(" ") + name : std::string());
        }

        bool FrameSize(int* w, int* h) override
        {
            if (shown_.frameW <= 0 || shown_.frameH <= 0)
                return false;
            *w = shown_.frameW;
            *h = shown_.frameH;
            return true;
        }

    private:
        bool Lose(const char* why)
        {
            lost = true;
            error = why;
            const char* sdl = SDL_GetError();
            if (sdl && *sdl && std::strstr(why, "test hook") == nullptr)
                error += std::string(": ") + sdl;
            return false;
        }

        // Minimised or occluded (an acquire that succeeded without a
        // swapchain texture): nothing to draw into, not a loss. The command
        // buffer is submitted, as an acquired swapchain requires.
        bool NothingToDraw()
        {
            SDL_SubmitGPUCommandBuffer(cmd_);
            cmd_ = nullptr;
            swapchain_ = nullptr;
            return false;
        }

        void Abandon()
        {
            if (!cmd_)
                return;
            if (swapchain_)
                SDL_SubmitGPUCommandBuffer(cmd_); // an acquired swapchain cannot be cancelled
            else
                SDL_CancelGPUCommandBuffer(cmd_);
            cmd_ = nullptr;
            swapchain_ = nullptr;
        }

        // FSR's first pass: every FSR region's EASU into easu_.
        bool EasuPass()
        {
            const bool any = std::any_of(draws_.begin(), draws_.end(), [](const Draw& d) { return Describe(d.filter).easu; });
            if (!any)
                return true;
            if (!EnsureTexture(easu_, easuW_, easuH_, outW_, outH_, SDL_GPU_TEXTUREUSAGE_COLOR_TARGET | SDL_GPU_TEXTUREUSAGE_SAMPLER)) {
                Abandon();
                Lose("no FSR intermediate texture");
                return false;
            }
            if (!BeginPass(easu_))
                return false;
            for (const Draw& d : draws_) {
                if (!Describe(d.filter).easu)
                    continue;
                SDL_BindGPUGraphicsPipeline(pass_, pipelines_[kEasu]);
                SDL_SetGPUViewport(pass_, &d.viewport);
                SDL_SetGPUScissor(pass_, &d.scissor);
                SDL_GPUTextureSamplerBinding binding = {};
                binding.texture = frame_;
                binding.sampler = samplers_[0];
                SDL_BindGPUFragmentSamplers(pass_, 0, &binding, 1);
                SDL_PushGPUFragmentUniformData(cmd_, 0, &d.u, sizeof(d.u));
                SDL_DrawGPUPrimitives(pass_, 3, 1, 0, 0);
            }
            SDL_EndGPURenderPass(pass_);
            pass_ = nullptr;
            return true;
        }

        // One region into the target.
        void Issue(const Draw& d)
        {
            if (d.lit) {
                SDL_BindGPUGraphicsPipeline(pass_, pipelines_[kLit]);
                SDL_SetGPUViewport(pass_, &d.viewport);
                SDL_SetGPUScissor(pass_, &d.scissor);
                const SDL_GPUTextureSamplerBinding bindings[3] = { { world_, samplers_[1] }, { light_, samplers_[1] }, { from_, samplers_[1] } };
                SDL_BindGPUFragmentSamplers(pass_, 0, bindings, 3);
                SDL_PushGPUFragmentUniformData(cmd_, 0, &d.u, sizeof(d.u));
                SDL_DrawGPUPrimitives(pass_, 3, 1, 0, 0);
                return;
            }
            const FilterInfo info = Describe(d.filter);
            // The test hook copies EASU's output with the nearest shader.
            const bool easuOnly = info.easu && testing::SkipRcasFlag();
            const int index = easuOnly ? kNearest : info.pipeline;
            SDL_GPUTexture* texture = info.easu ? easu_ : d.world ? world_
                                                                  : frame_;
            SDL_GPUSampler* sampler = samplers_[info.linear ? 1 : 0];
            SDL_BindGPUGraphicsPipeline(pass_, pipelines_[index]);
            SDL_SetGPUViewport(pass_, &d.viewport);
            SDL_SetGPUScissor(pass_, &d.scissor);
            SDL_GPUTextureSamplerBinding binding = {};
            binding.texture = texture;
            binding.sampler = sampler;
            SDL_BindGPUFragmentSamplers(pass_, 0, &binding, 1);
            if (easuOnly) {
                const SDL_Rect& c = d.covered;
                const RegionUniforms copy = {
                    { static_cast<float>(c.x), static_cast<float>(c.y), static_cast<float>(c.x + c.w), static_cast<float>(c.y + c.h) },
                    { static_cast<float>(c.x), static_cast<float>(c.y), 1.0f, 1.0f },
                    { 0.0f, 0.0f, 0.0f, 0.0f },
                };
                SDL_PushGPUFragmentUniformData(cmd_, 0, &copy, sizeof(copy));
            } else if (info.easu) {
                const SDL_Rect& c = d.covered;
                const RcasUniforms r = {
                    { static_cast<float>(c.x), static_cast<float>(c.y), static_cast<float>(c.x + c.w), static_cast<float>(c.y + c.h) },
                    { d.u.params[0], 0.0f, 0.0f, 0.0f },
                };
                SDL_PushGPUFragmentUniformData(cmd_, 0, &r, sizeof(r));
            } else {
                SDL_PushGPUFragmentUniformData(cmd_, 0, &d.u, sizeof(d.u));
                if (info.coefficients)
                    SDL_PushGPUFragmentUniformData(cmd_, 1, NisCoefficients(), static_cast<Uint32>(NisCoefficientsSize()));
            }
            SDL_DrawGPUPrimitives(pass_, 3, 1, 0, 0);
        }

        // One picture into the top left of texture, through buffer.
        // The memory for a picture of w x h; null when there is none.
        uint8_t* MapPicture(SDL_GPUTransferBuffer*& buffer, Uint32& size, int w, int h)
        {
            const Uint32 bytes = static_cast<Uint32>(w) * static_cast<Uint32>(h) * 4u;
            if (!buffer || size < bytes) {
                if (buffer)
                    SDL_ReleaseGPUTransferBuffer(device_, buffer);
                SDL_GPUTransferBufferCreateInfo info = {};
                info.usage = SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD;
                info.size = bytes;
                buffer = SDL_CreateGPUTransferBuffer(device_, &info);
                size = buffer ? bytes : 0;
                if (!buffer) {
                    Lose("no transfer buffer");
                    return nullptr;
                }
            }
            uint8_t* dst = static_cast<uint8_t*>(SDL_MapGPUTransferBuffer(device_, buffer, true));
            if (!dst) {
                Lose("cannot map the transfer buffer");
                return nullptr;
            }
            return dst;
        }

        bool UploadLight(SDL_GPUTexture* texture, SDL_GPUTransferBuffer*& buffer, Uint32& size, const std::vector<uint16_t>& texels, int w, int h)
        {
            // Two of a picture's pixels are as large as one of these texels.
            uint8_t* const to = MapPicture(buffer, size, w * 2, h);
            if (!to)
                return false;
            std::memcpy(to, texels.data(), static_cast<size_t>(w) * static_cast<size_t>(h) * 8u);
            CopyPicture(texture, buffer, w, h);
            return true;
        }

        // Unmaps it and has it copied to the texture's top left part.
        void CopyPicture(SDL_GPUTexture* texture, SDL_GPUTransferBuffer* buffer, int w, int h)
        {
            SDL_UnmapGPUTransferBuffer(device_, buffer);

            SDL_GPUCopyPass* copy = SDL_BeginGPUCopyPass(cmd_);
            SDL_GPUTextureTransferInfo from = {};
            from.transfer_buffer = buffer;
            from.pixels_per_row = static_cast<Uint32>(w);
            from.rows_per_layer = static_cast<Uint32>(h);
            SDL_GPUTextureRegion to = {};
            to.texture = texture;
            to.w = static_cast<Uint32>(w);
            to.h = static_cast<Uint32>(h);
            to.d = 1;
            SDL_UploadToGPUTexture(copy, &from, &to, true);
            SDL_EndGPUCopyPass(copy);
        }

        bool UploadPicture(SDL_GPUTexture* texture, SDL_GPUTransferBuffer*& buffer, Uint32& size, const uint32_t* xrgb, int w, int h, int pitch)
        {
            uint8_t* const dst = MapPicture(buffer, size, w, h);
            if (!dst)
                return false;
            const uint8_t* src = reinterpret_cast<const uint8_t*>(xrgb);
            const size_t row = static_cast<size_t>(w) * 4u;
            for (int y = 0; y < h; y++)
                std::memcpy(dst + static_cast<size_t>(y) * row, src + static_cast<size_t>(y) * static_cast<size_t>(pitch), row);
            CopyPicture(texture, buffer, w, h);
            return true;
        }

        bool UploadOverlay(Sheet& s, const text::Overlay& overlay, const RECT& r)
        {
            const Uint32 w = static_cast<Uint32>(r.right - r.left);
            const Uint32 h = static_cast<Uint32>(r.bottom - r.top);
            const Uint32 bytes = w * h * 4u;
            if (!s.upload || s.uploadSize < bytes) {
                if (s.upload)
                    SDL_ReleaseGPUTransferBuffer(device_, s.upload);
                SDL_GPUTransferBufferCreateInfo info = {};
                info.usage = SDL_GPU_TRANSFERBUFFERUSAGE_UPLOAD;
                info.size = bytes;
                s.upload = SDL_CreateGPUTransferBuffer(device_, &info);
                s.uploadSize = s.upload ? bytes : 0;
                if (!s.upload) {
                    Lose("no overlay transfer buffer");
                    return false;
                }
            }
            uint8_t* dst = static_cast<uint8_t*>(SDL_MapGPUTransferBuffer(device_, s.upload, true));
            if (!dst) {
                Lose("cannot map the overlay transfer buffer");
                return false;
            }
            for (Uint32 y = 0; y < h; y++) {
                const uint32_t* src = overlay.pixels.data() + static_cast<size_t>(r.top + static_cast<LONG>(y)) * static_cast<size_t>(overlay.width) + static_cast<size_t>(r.left);
                std::memcpy(dst + static_cast<size_t>(y) * w * 4u, src, static_cast<size_t>(w) * 4u);
            }
            SDL_UnmapGPUTransferBuffer(device_, s.upload);
            SDL_GPUCopyPass* copy = SDL_BeginGPUCopyPass(cmd_);
            SDL_GPUTextureTransferInfo from = {};
            from.transfer_buffer = s.upload;
            from.pixels_per_row = w;
            from.rows_per_layer = h;
            SDL_GPUTextureRegion to = {};
            to.texture = s.texture;
            to.x = static_cast<Uint32>(r.left);
            to.y = static_cast<Uint32>(r.top);
            to.w = w;
            to.h = h;
            to.d = 1;
            // Cycle only when the whole texture is rewritten. SDL's rule
            // (SDL_gpu.h, "cycling"): a cycled texture is a fresh resource
            // whose previous contents are undefined while an earlier command
            // buffer may still use the old one, so a cycled partial upload
            // would leave every texel outside the dirty rectangle undefined
            // (text vanishing or stale). Without cycling the upload is
            // ordered before this command buffer's pass that samples it.
            const bool whole = r.left == 0 && r.top == 0 && static_cast<int>(w) == overlay.width && static_cast<int>(h) == overlay.height;
            SDL_UploadToGPUTexture(copy, &from, &to, whole);
            SDL_EndGPUCopyPass(copy);
            return true;
        }

        void IssueOverlay(const Sheet& s)
        {
            const SDL_GPUViewport viewport = { 0.0f, 0.0f, static_cast<float>(outW_), static_cast<float>(outH_), 0.0f, 1.0f };
            const SDL_Rect scissor = { 0, 0, outW_, outH_ };
            SDL_BindGPUGraphicsPipeline(pass_, pipelines_[kOverlay]);
            SDL_SetGPUViewport(pass_, &viewport);
            SDL_SetGPUScissor(pass_, &scissor);
            SDL_GPUTextureSamplerBinding binding = {};
            binding.texture = s.texture;
            binding.sampler = samplers_[0];
            SDL_BindGPUFragmentSamplers(pass_, 0, &binding, 1);
            SDL_DrawGPUPrimitives(pass_, 3, 1, 0, 0);
        }

        bool BeginPass(SDL_GPUTexture* texture)
        {
            SDL_GPUColorTargetInfo target = {};
            target.texture = texture;
            target.clear_color = { 0.0f, 0.0f, 0.0f, 1.0f };
            target.load_op = SDL_GPU_LOADOP_CLEAR;
            target.store_op = SDL_GPU_STOREOP_STORE;
            target.cycle = true;
            pass_ = SDL_BeginGPURenderPass(cmd_, &target, 1, nullptr);
            if (!pass_) {
                Abandon();
                Lose("cannot begin the render pass");
                return false;
            }
            return true;
        }

        bool EnsureTexture(SDL_GPUTexture*& texture, int& tw, int& th, int w, int h, SDL_GPUTextureUsageFlags usage, SDL_GPUTextureFormat format = kFormat)
        {
            if (texture && tw == w && th == h)
                return true;
            if (texture)
                SDL_ReleaseGPUTexture(device_, texture);
            SDL_GPUTextureCreateInfo info = {};
            info.type = SDL_GPU_TEXTURETYPE_2D;
            info.format = format;
            info.usage = usage;
            info.width = static_cast<Uint32>(w);
            info.height = static_cast<Uint32>(h);
            info.layer_count_or_depth = 1;
            info.num_levels = 1;
            info.sample_count = SDL_GPU_SAMPLECOUNT_1;
            texture = SDL_CreateGPUTexture(device_, &info);
            tw = texture ? w : 0;
            th = texture ? h : 0;
            return texture != nullptr;
        }

        SDL_GPUShader* MakeShader(const char* name, SDL_GPUShaderStage stage, Uint32 samplers, Uint32 uniforms)
        {
            const unsigned char* code = nullptr;
            size_t size = 0;
            if (!ShaderCode(name, format_, &code, &size))
                return nullptr;
            SDL_GPUShaderCreateInfo info = {};
            info.code_size = size;
            info.code = code;
            // Metal allows no function called main: spirv-cross renames it.
            info.entrypoint = format_ == SDL_GPU_SHADERFORMAT_MSL ? "main0" : "main";
            info.format = format_;
            info.stage = stage;
            info.num_samplers = samplers;
            info.num_uniform_buffers = uniforms;
            return SDL_CreateGPUShader(device_, &info);
        }

        bool CreatePipelines()
        {
            if (testing::CurrentGpuFault() == testing::GpuFault::Pipeline) {
                error = "the graphics pipeline cannot be created (test hook)";
                return false;
            }
            SDL_GPUShader* vert = MakeShader("quad.vert", SDL_GPU_SHADERSTAGE_VERTEX, 0, 0);
            if (!vert) {
                error = std::string("the quad shader does not load: ") + SDL_GetError();
                return false;
            }
            bool ok = true;
            for (int i = 0; i < kPipelineCount && ok; i++) {
                const char* name = kPipelines[i].fragment;
                SDL_GPUShader* frag = MakeShader(name, SDL_GPU_SHADERSTAGE_FRAGMENT, kPipelines[i].samplers, kPipelines[i].uniformBuffers);
                // Without this one the world is drawn as it is.
                if (!frag && i == kLit)
                    continue;
                if (!frag) {
                    error = std::string(name) + " does not load: " + SDL_GetError();
                    ok = false;
                    break;
                }
                SDL_GPUColorTargetDescription color = {};
                color.format = kFormat;
                if (i == kOverlay) {
                    // Premultiplied: source plus destination times one
                    // minus source alpha.
                    color.blend_state.enable_blend = true;
                    color.blend_state.src_color_blendfactor = SDL_GPU_BLENDFACTOR_ONE;
                    color.blend_state.dst_color_blendfactor = SDL_GPU_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
                    color.blend_state.color_blend_op = SDL_GPU_BLENDOP_ADD;
                    color.blend_state.src_alpha_blendfactor = SDL_GPU_BLENDFACTOR_ONE;
                    color.blend_state.dst_alpha_blendfactor = SDL_GPU_BLENDFACTOR_ONE_MINUS_SRC_ALPHA;
                    color.blend_state.alpha_blend_op = SDL_GPU_BLENDOP_ADD;
                }
                SDL_GPUGraphicsPipelineCreateInfo info = {};
                info.vertex_shader = vert;
                info.fragment_shader = frag;
                info.primitive_type = SDL_GPU_PRIMITIVETYPE_TRIANGLELIST;
                info.rasterizer_state.fill_mode = SDL_GPU_FILLMODE_FILL;
                info.rasterizer_state.cull_mode = SDL_GPU_CULLMODE_NONE;
                info.target_info.color_target_descriptions = &color;
                info.target_info.num_color_targets = 1;
                pipelines_[i] = SDL_CreateGPUGraphicsPipeline(device_, &info);
                SDL_ReleaseGPUShader(device_, frag);
                if (!pipelines_[i] && i != kLit) {
                    error = std::string("the ") + name + " pipeline cannot be created: " + SDL_GetError();
                    ok = false;
                }
            }
            SDL_ReleaseGPUShader(device_, vert);
            return ok;
        }

        bool CreateSamplers()
        {
            const SDL_GPUFilter filters[2] = { SDL_GPU_FILTER_NEAREST, SDL_GPU_FILTER_LINEAR };
            for (int i = 0; i < 2; i++) {
                SDL_GPUSamplerCreateInfo info = {};
                info.min_filter = filters[i];
                info.mag_filter = filters[i];
                info.mipmap_mode = SDL_GPU_SAMPLERMIPMAPMODE_NEAREST;
                info.address_mode_u = SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
                info.address_mode_v = SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
                info.address_mode_w = SDL_GPU_SAMPLERADDRESSMODE_CLAMP_TO_EDGE;
                samplers_[i] = SDL_CreateGPUSampler(device_, &info);
                if (!samplers_[i]) {
                    error = std::string("no sampler: ") + SDL_GetError();
                    return false;
                }
            }
            return true;
        }

        SDL_GPUDevice* device_ = nullptr;
        SDL_GPUShaderFormat format_ = SDL_GPU_SHADERFORMAT_SPIRV; // the device's
        SDL_Window* window_ = nullptr;
        SDL_GPUGraphicsPipeline* pipelines_[kPipelineCount] = {};
        SDL_GPUSampler* samplers_[2] = {}; // nearest, linear
        SDL_GPUTexture* frame_ = nullptr;
        int frameW_ = 0;
        int frameH_ = 0;
        SDL_GPUTransferBuffer* upload_ = nullptr;
        Uint32 uploadSize_ = 0;
        // The world under the camera zoom (OpenWorld): the texture only
        // grows, the picture is its top left part.
        SDL_GPUTexture* world_ = nullptr;
        int worldTextureW_ = 0;
        int worldTextureH_ = 0;
        int worldW_ = 0; // this frame's picture, 0 for none
        int worldH_ = 0;
        SDL_GPUTransferBuffer* worldUpload_ = nullptr;
        Uint32 worldUploadSize_ = 0;
        // The light over it (LightWorld): both textures the same size, which
        // only grows.
        SDL_GPUTexture* light_ = nullptr;
        SDL_GPUTexture* from_ = nullptr;
        int lightW_ = 0;
        int lightH_ = 0;
        SDL_GPUTransferBuffer* lightUpload_ = nullptr;
        Uint32 lightUploadSize_ = 0;
        SDL_GPUTransferBuffer* fromUpload_ = nullptr;
        Uint32 fromUploadSize_ = 0;
        int lightScale_ = 1;
        bool lit_ = false; // this frame's world
        SDL_GPUTexture* target_ = nullptr;
        int targetW_ = 0;
        int targetH_ = 0;
        SDL_GPUTexture* easu_ = nullptr; // FSR: EASU's output, the target's size
        int easuW_ = 0;
        int easuH_ = 0;
        std::vector<Draw> draws_;
        Sheet ui_; // DrawUi
        Sheet text_; // DrawText
        Sheet overlay_; // DrawOverlay
        // The frame being recorded.
        SDL_GPUCommandBuffer* cmd_ = nullptr;
        SDL_GPUTexture* swapchain_ = nullptr;
        SDL_GPURenderPass* pass_ = nullptr;
        bool uploaded_ = false;
        int outW_ = 0;
        int outH_ = 0;
        float pixelsX_ = 1.0f; // output pixels per window point
        float pixelsY_ = 1.0f;
        // The last frame shown, for the whole-frame mouse mapping.
        FramePlacement shown_;
    };

}

std::unique_ptr<Backend> MakeGpuBackend() { return std::make_unique<GpuBackend>(); }

int RunGpuProbe()
{
    // The game's own backend, offscreen at 1x1: the device, every
    // pipeline and sampler, and one frame drawn and submitted.
    std::string said;
    bool ok = false;
    if (!SDL_Init(SDL_INIT_VIDEO)) {
        said = std::string("unavailable no SDL video: ") + SDL_GetError();
    } else {
        GpuBackend backend;
        backend.offscreen = true;
        backend.offscreenWidth = 1;
        backend.offscreenHeight = 1;
        if (backend.Init(nullptr)) {
            const uint32_t pixel = 0;
            if (backend.BeginFrame()) {
                backend.Upload(&pixel, 1, 1, 4);
                backend.DrawRegion(WholeFrameRegion(1, 1), Filter::Nearest);
                backend.EndFrame();
            }
            ok = !backend.lost;
        }
        said = ok ? "ok " + backend.DeviceName() : "unavailable " + backend.error;
        backend.Shutdown();
    }
    std::printf("probe-gpu: %s\n", said.c_str());
    std::fflush(stdout);
    return ok ? 0 : 1;
}

}
