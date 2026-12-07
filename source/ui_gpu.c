#include "ui_gpu.h"
#include "ui_view.h"
#include "ui_texture.h"
#include "ui_catalogue.h"
#include "catalogue.h"
#include "startup.h"

#include <citro2d.h>
#include <string.h>
#include <math.h>

static C3D_RenderTarget *targets[2];
static C2D_TextBuf textBuffer;
static C2D_SpriteSheet sheet;
static C2D_Font font;
static Tex3DS_SubTexture thumbs[UI_ICON_INDEX + 1];
static C2D_Image atlas;
static UiState *state;
static bool c3dReady, c2dReady;
static const char *initError = "Could not initialize the graphical interface.";
const char *uiGpuError(void) { return initError; }
static bool gpuFail(const char *message) {
    initError = message;
    startupTrace(message);
    return false;
}

typedef struct {
    C3D_Tex texture;
    Tex3DS_SubTexture subtex;
    C2D_Image image;
    const uint8_t *pixels;
    unsigned frame;
    unsigned variant;
    unsigned action;
    bool ready;
} LiveTexture;

static LiveTexture live[MAX_PETS + 1];

static void screen(void *context, unsigned index) {
    (void)context;
    C2D_TargetClear(targets[index], C2D_Color32(0, 0, 0, 255));
    C2D_SceneBegin(targets[index]);
}

static void rect(void *context, UiRect r, float radius, uint32_t color) {
    (void)context;
    if (radius <= 0) {
        C2D_DrawRectSolid(r.x, r.y, 0, r.width, r.height, color);
        return;
    }
    radius = fminf(radius, fminf(r.width, r.height) * 0.5f);
    float diameter = radius * 2;
    C2D_DrawRectSolid(r.x + radius, r.y, 0, r.width - diameter, r.height, color);
    C2D_DrawRectSolid(r.x, r.y + radius, 0, r.width, r.height - diameter, color);
    C2D_DrawEllipseSolid(r.x, r.y, 0, diameter, diameter, color);
    C2D_DrawEllipseSolid(r.x + r.width - diameter, r.y, 0, diameter, diameter, color);
    C2D_DrawEllipseSolid(r.x, r.y + r.height - diameter, 0, diameter, diameter, color);
    C2D_DrawEllipseSolid(r.x + r.width - diameter, r.y + r.height - diameter, 0, diameter, diameter, color);
}

static void text(void *context, UiRect r, float scale, uint32_t color, const char *label, UiTextAlign align) {
    (void)context;
    C2D_Text parsed;
    C2D_TextFontParse(&parsed, font, textBuffer, label);
    C2D_TextOptimize(&parsed);
    float width, height;
    C2D_TextGetDimensions(&parsed, scale, scale, &width, &height);
    if (align != UI_TEXT_WRAP && width > r.width) {
        scale *= r.width / width;
        C2D_TextGetDimensions(&parsed, scale, scale, &width, &height);
    }
    float y = align == UI_TEXT_WRAP ? r.y : r.y + (r.height - height) * 0.5f;
    float x = align == UI_TEXT_CENTER ? r.x + (r.width - width) * 0.5f : r.x;
    if (align == UI_TEXT_WRAP) C2D_DrawText(&parsed, C2D_WithColor | C2D_WordWrap, x, y, 0, scale, scale, color, (float)r.width);
    else C2D_DrawText(&parsed, C2D_WithColor, x, y, 0, scale, scale, color);
}

static void thumbnail(void *context, unsigned variant, UiRect r) {
    (void)context;
    C2D_Image image = {atlas.tex, &thumbs[variant]};
    float scale = fminf(r.width / 32.0f, r.height / 32.0f);
    C2D_DrawImageAt(image, r.x + (r.width - 32 * scale) * 0.5f, r.y + (r.height - 32 * scale) * 0.5f, 0, NULL, scale, scale);
}

static bool upload(LiveTexture *gpu, const Pet *pet) {
    const Animation *a = &pet->animation;
    if (gpu->pixels == a->pixels && gpu->frame == a->frame && gpu->variant == pet->variant && gpu->action == pet->currentAnimation) return true;
    if (!uiTexturePack(gpu->texture.data, a)) return false;
    C3D_TexFlush(&gpu->texture);
    gpu->subtex = (Tex3DS_SubTexture){.width = a->width, .height = a->height, .left = 0,
        .top = 1, .right = a->width / (float)UI_TEXTURE_SIZE, .bottom = 1 - a->height / (float)UI_TEXTURE_SIZE};
    gpu->pixels = a->pixels;
    gpu->frame = a->frame;
    gpu->variant = pet->variant;
    gpu->action = pet->currentAnimation;
    return true;
}

static void petImage(void *context, const Pet *pet, float x, float y, float scale) {
    (void)context;
    if (!pet->animation.pixels) return;
    unsigned index = MAX_PETS;
    for (unsigned i = 0; i < MAX_PETS; i++) if (pet == state->pets + i) index = i;
    LiveTexture *gpu = live + index;
    if (!upload(gpu, pet)) return;
    float horizontal = scale;
    if (pet->motion.direction < 0) {
        x += pet->animation.width * scale;
        horizontal = -scale;
    }
    C2D_DrawImageAt(gpu->image, x, y, 0, NULL, horizontal, scale);
}

bool uiGpuInit(UiState *ui) {
    state = ui;
    startupTrace("GPU: initializing Citro3D");
    c3dReady = C3D_Init(C3D_DEFAULT_CMDBUF_SIZE);
    if (!c3dReady) return gpuFail("Could not initialize Citro3D.");
    startupTrace("GPU: initializing Citro2D");
    c2dReady = C2D_Init(C2D_DEFAULT_MAX_OBJECTS);
    if (!c2dReady) return gpuFail("Could not initialize Citro2D.");
    C2D_Prepare();
    startupTrace("GPU: creating render targets");
    targets[0] = C2D_CreateScreenTarget(GFX_TOP, GFX_LEFT);
    targets[1] = C2D_CreateScreenTarget(GFX_BOTTOM, GFX_LEFT);
    if (!targets[0] || !targets[1]) return gpuFail("Could not create the screen render targets.");
    textBuffer = C2D_TextBufNew(4096);
    if (!textBuffer) return gpuFail("Could not allocate the interface text buffer.");
    startupTrace("GPU: loading system font");
    font = C2D_FontLoadSystem(CFG_REGION_USA);
    // NULL selects the normal shared system font in Citro2D. It is a valid
    // success result, used by TextFontParse and the glyph helpers as a fallback.
    startupTrace("GPU: loading thumbnail atlas");
    sheet = C2D_SpriteSheetLoad("romfs:/ui/thumbnails.t3x");
    if (!sheet) return gpuFail("Could not load romfs:/ui/thumbnails.t3x.");
    startupTrace("GPU: reading thumbnail texture");
    atlas = C2D_SpriteSheetGetImage(sheet, 0);
    if (!atlas.tex || !atlas.subtex) return gpuFail("The thumbnail atlas has no valid texture.");
    Tex3DS_SubTexture source = *atlas.subtex;
    float unitX = (source.right - source.left) / UI_THUMB_ATLAS_WIDTH;
    float unitY = (source.top - source.bottom) / UI_THUMB_ATLAS_HEIGHT;
    for (unsigned i = 0; i <= UI_ICON_INDEX; i++) {
        unsigned x = i % 16 * 32, y = i / 16 * 32;
        thumbs[i] = (Tex3DS_SubTexture){32, 32, source.left + x * unitX, source.top - y * unitY,
                                      source.left + (x + 32) * unitX, source.top - (y + 32) * unitY};
    }
    C3D_TexSetFilter(atlas.tex, GPU_NEAREST, GPU_NEAREST);
    startupTrace("GPU: allocating live pet textures");
    for (unsigned i = 0; i <= MAX_PETS; i++) {
        if (!C3D_TexInit(&live[i].texture, UI_TEXTURE_SIZE, UI_TEXTURE_SIZE, GPU_RGBA8))
            return gpuFail("Could not allocate a pet preview texture.");
        live[i].ready = true;
        live[i].image = (C2D_Image){&live[i].texture, &live[i].subtex};
        C3D_TexSetFilter(&live[i].texture, GPU_NEAREST, GPU_NEAREST);
    }
    return true;
}

void uiGpuDraw(const UiState *ui) {
    if (!C3D_FrameBegin(C3D_FRAME_SYNCDRAW)) return;
    C2D_TextBufClear(textBuffer);
    UiCanvas canvas = {NULL, screen, rect, text, thumbnail, petImage};
    uiRender(ui, &canvas);
    C3D_FrameEnd(0);
}

void uiGpuFree(void) {
    // HOME Close can leave Citro3D's VBlank callbacks disabled. FrameSync
    // would wait forever. Fini drains the GPU queue without waiting for VBlank,
    // before textures and Citro2D's vertex buffers are released.
    if (c3dReady) C3D_Fini();
    c3dReady = false;
    for (unsigned i = 0; i <= MAX_PETS; i++) {
        if (live[i].ready) C3D_TexDelete(&live[i].texture);
        memset(&live[i], 0, sizeof(live[i]));
    }
    if (sheet) C2D_SpriteSheetFree(sheet);
    if (font) C2D_FontFree(font);
    if (textBuffer) C2D_TextBufDelete(textBuffer);
    if (c2dReady) C2D_Fini();
    c2dReady = false;
    sheet = NULL;
    font = NULL;
    textBuffer = NULL;
    atlas = (C2D_Image){0};
    targets[0] = targets[1] = NULL;
    state = NULL;
}
