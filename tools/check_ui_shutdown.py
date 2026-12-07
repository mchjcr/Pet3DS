"""Exercise production GPU cleanup with HOME-suspended and active GPU states."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

HEADER = r'''
#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { void *data; } C3D_Tex;
typedef struct { int unused; } C3D_RenderTarget;
typedef struct { unsigned width, height; float left, top, right, bottom; } Tex3DS_SubTexture;
typedef struct { C3D_Tex *tex; const Tex3DS_SubTexture *subtex; } C2D_Image;
typedef void *C2D_TextBuf;
typedef void *C2D_SpriteSheet;
typedef void *C2D_Font;
typedef struct { int unused; } C2D_Text;
enum { GPU_RGBA8, GPU_NEAREST, GFX_TOP, GFX_BOTTOM, GFX_LEFT,
       C3D_FRAME_SYNCDRAW = 1, C2D_WithColor = 2, C2D_WordWrap = 4 };
#define C3D_DEFAULT_CMDBUF_SIZE 4096
#define C2D_DEFAULT_MAX_OBJECTS 4096
bool C3D_Init(unsigned);
void C3D_Fini(void);
void C3D_FrameSync(void);
bool C3D_FrameBegin(unsigned);
void C3D_FrameEnd(unsigned);
bool C3D_TexInit(C3D_Tex *, unsigned, unsigned, int);
void C3D_TexDelete(C3D_Tex *);
void C3D_TexFlush(C3D_Tex *);
void C3D_TexSetFilter(C3D_Tex *, int, int);
bool C2D_Init(unsigned);
void C2D_Fini(void);
void C2D_Prepare(void);
C3D_RenderTarget *C2D_CreateScreenTarget(int, int);
uint32_t C2D_Color32(unsigned, unsigned, unsigned, unsigned);
void C2D_TargetClear(C3D_RenderTarget *, uint32_t);
void C2D_SceneBegin(C3D_RenderTarget *);
void C2D_DrawRectSolid(float, float, float, float, float, uint32_t);
void C2D_DrawEllipseSolid(float, float, float, float, float, uint32_t);
void C2D_DrawImageAt(C2D_Image, float, float, float, void *, float, float);
C2D_TextBuf C2D_TextBufNew(unsigned);
void C2D_TextBufDelete(C2D_TextBuf);
void C2D_TextBufClear(C2D_TextBuf);
void C2D_TextFontParse(C2D_Text *, C2D_Font, C2D_TextBuf, const char *);
void C2D_TextOptimize(C2D_Text *);
void C2D_TextGetDimensions(C2D_Text *, float, float, float *, float *);
void C2D_DrawText(C2D_Text *, unsigned, float, float, float, float, float, uint32_t, ...);
#define CFG_REGION_USA 1
C2D_Font C2D_FontLoadSystem(int);
void C2D_FontFree(C2D_Font);
C2D_SpriteSheet C2D_SpriteSheetLoad(const char *);
C2D_Image C2D_SpriteSheetGetImage(C2D_SpriteSheet, unsigned);
void C2D_SpriteSheetFree(C2D_SpriteSheet);
'''

HARNESS = r'''
#include <assert.h>
#include <stdio.h>
#include SOURCE_FILE
static bool vblankEnabled, queueIdle;
static unsigned c3dExits, c2dExits, releases;
static bool fontAvailable = true, atlasAvailable = true;
static unsigned textureAllocations, failTexture;
bool C3D_Init(unsigned size) { (void)size; queueIdle=false; return true; }
bool C2D_Init(unsigned size) { (void)size; return true; }
void C2D_Prepare(void) {}
C3D_RenderTarget *C2D_CreateScreenTarget(int screen, int side) {
    (void)screen;(void)side;static C3D_RenderTarget target;return &target;
}
C2D_TextBuf C2D_TextBufNew(unsigned size) { (void)size; return (void *)1; }
C2D_Font C2D_FontLoadSystem(int region) { (void)region; return fontAvailable ? (void *)1 : NULL; }
C2D_SpriteSheet C2D_SpriteSheetLoad(const char *path) { (void)path;return (void *)1; }
C2D_Image C2D_SpriteSheetGetImage(C2D_SpriteSheet s,unsigned index) {
    (void)s;(void)index;static C3D_Tex texture;
    static const Tex3DS_SubTexture uv={512,512,0,1,1,0};
    return atlasAvailable ? (C2D_Image){&texture,&uv} : (C2D_Image){0};
}
bool C3D_TexInit(C3D_Tex *texture,unsigned w,unsigned h,int format) {
    (void)w;(void)h;(void)format;
    if(++textureAllocations==failTexture)return false;
    texture->data=(void *)1;return true;
}
void C3D_TexSetFilter(C3D_Tex *texture,int min,int mag) { (void)texture;(void)min;(void)mag; }
void C3D_FrameSync(void) {
    // HOME Close never resumes the VBlank callbacks removed on suspension.
    assert(vblankEnabled && "shutdown waited for disabled VBlank callbacks");
    queueIdle = true;
}
void C3D_Fini(void) { queueIdle = true; c3dExits++; }
void C2D_Fini(void) { assert(queueIdle); c2dExits++; }
void C3D_TexDelete(C3D_Tex *texture) { assert(queueIdle && texture->data); releases++; }
void C2D_SpriteSheetFree(C2D_SpriteSheet value) { assert(queueIdle && value); releases++; }
void C2D_FontFree(C2D_Font value) { assert(queueIdle && value); releases++; }
void C2D_TextBufDelete(C2D_TextBuf value) { assert(queueIdle && value); releases++; }
static void setup(bool suspended) {
    c3dReady = c2dReady = true;
    vblankEnabled = !suspended;
    queueIdle = suspended; // Citro3D drained the queue in its suspend hook.
    c3dExits = c2dExits = releases = 0;
    for (unsigned i = 0; i <= MAX_PETS; i++) {
        live[i].ready = true;
        live[i].texture.data = (void *)1;
    }
    sheet = font = textBuffer = (void *)1;
}
int main(void) {
    setup(true);
    uiGpuFree();
    assert(c3dExits == 1 && c2dExits == 1 && releases == MAX_PETS + 4);
    assert(!c3dReady && !c2dReady && !sheet && !font && !textBuffer);
    uiGpuFree();
    assert(c3dExits == 1 && c2dExits == 1 && releases == MAX_PETS + 4);
    setup(false);
    uiGpuFree();
    assert(queueIdle && c3dExits == 1 && c2dExits == 1);
    // Partial initialization must drain the queue before freeing its texture.
    c3dReady = true;
    c2dReady = false;
    queueIdle = false;
    live[0].ready = true;
    live[0].texture.data = (void *)1;
    unsigned before = releases;
    uiGpuFree();
    assert(queueIdle && releases == before + 1);
    uiGpuFree();
    assert(releases == before + 1);
    UiState ui={0};
    fontAvailable=false;
    // Citro2D uses a NULL handle for the normal mapped system font.
    assert(uiGpuInit(&ui) && !font);uiGpuFree();
    assert(!c3dReady && !c2dReady && !font && !sheet);
    fontAvailable=true;atlasAvailable=false;
    assert(!uiGpuInit(&ui));assert(strstr(uiGpuError(),"thumbnail atlas"));uiGpuFree();
    assert(!c3dReady && !c2dReady && !font && !sheet);
    atlasAvailable=true;textureAllocations=0;failTexture=3;
    assert(!uiGpuInit(&ui));uiGpuFree();
    assert(!live[0].ready && !live[1].ready);
    puts("HOME Close without VBlank, START exit, partial initialization and repeated GPU cleanup passed");
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "source/ui_gpu.c")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="pet3ds-shutdown-") as directory:
        temp = Path(directory)
        (temp / "citro2d.h").write_text(HEADER)
        source = temp / "shutdown.c"
        source.write_text(HARNESS.replace("SOURCE_FILE", json.dumps(str(args.source.resolve()), ensure_ascii=False)))
        binary = temp / "check"
        # Dead-code removal keeps the test focused on the production destructor;
        # drawing APIs are declared for compilation but never simulated.
        import sys
        linker = "-Wl,-dead_strip" if sys.platform == "darwin" else "-Wl,--gc-sections"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-ffunction-sections",
                        "-fsanitize=address,undefined", "-I", str(temp), "-I", str(ROOT / "include"),
                        str(source), linker, "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()
