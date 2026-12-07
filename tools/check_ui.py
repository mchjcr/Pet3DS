"""Exercise the UI model and render its production drawing commands for review."""

import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont
from build_assets import ROOT

HARNESS = r'''
#include "ui.h"
#include "ui_view.h"
#include "ui_catalogue.h"
#include "catalogue.h"
#include "app_version.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static FILE *output;
static unsigned previewPets;
static bool versionShown;
static void quoted(const char *text) {
    fputc('"',output);
    for (const unsigned char *p=(const unsigned char *)text; *p; p++) {
        if (*p=='"' || *p=='\\') fputc('\\',output);
        if (*p=='\n') fputs("\\n",output);
        else fputc(*p,output);
    }
    fputc('"',output);
}
static void screen(void *context,unsigned index) {
    (void)context;
    if (index==0) previewPets=0;
    fprintf(output,"{\"type\":\"screen\",\"screen\":%u}\n",index);
}
static void rect(void *context,UiRect r,float radius,uint32_t color) {
    (void)context;
    fprintf(output,"{\"type\":\"rect\",\"x\":%d,\"y\":%d,\"w\":%d,\"h\":%d,\"radius\":%g,\"color\":%u}\n",r.x,r.y,r.width,r.height,radius,color);
}
static void text(void *context,UiRect r,float scale,uint32_t color,const char *label,UiTextAlign align) {
    (void)context;
    if(!strcmp(label,"v" PET3DS_VERSION)) versionShown=true;
    fprintf(output,"{\"type\":\"text\",\"x\":%d,\"y\":%d,\"w\":%d,\"h\":%d,\"scale\":%g,\"color\":%u,\"align\":%d,\"text\":",r.x,r.y,r.width,r.height,scale,color,align);
    quoted(label);
    fputs("}\n",output);
}
static void thumbnail(void *context,unsigned variant,UiRect r) {
    (void)context;
    fprintf(output,"{\"type\":\"thumb\",\"variant\":%u,\"x\":%d,\"y\":%d,\"w\":%d,\"h\":%d}\n",variant,r.x,r.y,r.width,r.height);
}
static void pet(void *context,const Pet *p,float x,float y,float scale) {
    (void)context;
    previewPets++;
    fprintf(output,"{\"type\":\"pet\",\"variant\":%u,\"action\":%u,\"frame\":%u,\"direction\":%d,\"x\":%g,\"y\":%g,\"scale\":%g}\n",p->variant,p->currentAnimation,p->animation.frame,p->motion.direction,x,y,scale);
}
static void snapshot(UiState *ui,const char *name) {
    char path[128];
    snprintf(path,sizeof(path),"%s.jsonl",name);
    output=fopen(path,"w");
    assert(output);
    versionShown=false;
    UiCanvas canvas={NULL,screen,rect,text,thumbnail,pet};
    uiRender(ui,&canvas);
    assert(versionShown);
    fclose(output);
}
static void hitboxes(const UiState *ui) {
    UiHit hits[24];
    unsigned count=uiHits(ui,hits,24);
    for (unsigned i=0;i<count;i++) {
        UiRect r=hits[i].rect;
        assert(r.x>=0 && r.y>=0 && r.x+r.width<=320 && r.y+r.height<=240);
        if (!hits[i].enabled) continue;
        UiHit hit=uiHitTest(ui,r.x+r.width/2,r.y+r.height/2);
        assert(hit.action==hits[i].action && hit.index==hits[i].index);
        for(unsigned j=i+1;j<count;j++) {
            UiRect q=hits[j].rect;
            assert(r.x>=q.x+q.width || q.x>=r.x+r.width || r.y>=q.y+q.height || q.y>=r.y+r.height);
        }
    }
}
int main(void) {
    UiState ui;
    assert(uiInit(&ui));
    assert(ui.count==2);
    for(unsigned i=0;i<30;i++) uiStep(&ui,0.1f);
    hitboxes(&ui);
    snapshot(&ui,"my-pets");
    assert(previewPets==2);
    float previewTime=ui.pets[0].motion.stateTime;
    uiStep(&ui,0.05f);
    assert(ui.pets[0].motion.stateTime>previewTime);
    const uint8_t *unchangedPixels=ui.pets[0].animation.pixels;
    uiCommand(&ui,UI_PICK_CARD,0);
    uiCommand(&ui,UI_COMMIT,0);
    assert(!ui.dirty && ui.count==2 && ui.pets[0].animation.pixels==unchangedPixels);
    uiCommand(&ui,UI_TAB_CATALOGUE,0);
    assert(uiItemCount(&ui)==UI_SPECIES_COUNT && UI_SPECIES_COUNT==61);
    hitboxes(&ui);
    snapshot(&ui,"catalog");
    uiCommand(&ui,UI_PICK_CARD,1);
    assert(ui.mode==UI_EDITOR && ui.newPet);
    uiCommand(&ui,UI_COLOR_NEXT,0);
    uiCommand(&ui,UI_SCREEN_TOP,0);
    uiCommand(&ui,UI_SIZE_LARGE,0);
    assert(ui.pets[0].screen==0 && ui.count==2 && !ui.dirty);
    for(unsigned i=0;i<5;i++) uiStep(&ui,0.1f);
    hitboxes(&ui);
    snapshot(&ui,"edit-pet");
    uiCommand(&ui,UI_MODE_FIXED,0);
    uiCommand(&ui,UI_ANIMATION_NEXT,0);
    hitboxes(&ui);
    snapshot(&ui,"fixed-animation");
    uiCommand(&ui,UI_MODE_AUTO,0);
    uiCommand(&ui,UI_COMMIT,0);
    assert(ui.count==3 && ui.pets[2].screen==1 && ui.pets[2].scale==2 && ui.dirty);
    uiCommand(&ui,UI_PREVIEW_TOP,0);
    snapshot(&ui,"top-preview");
    assert(previewPets==1);
    uiCommand(&ui,UI_PREVIEW_BOTTOM,0);
    snapshot(&ui,"bottom-preview");
    assert(previewPets==2);
    unsigned variant=ui.pets[2].variant;
    uiCommand(&ui,UI_PICK_CARD,2);
    assert(!ui.newPet && ui.draft.animation.pixels!=ui.pets[2].animation.pixels);
    uiCommand(&ui,UI_COLOR_NEXT,0);
    uiCommand(&ui,UI_SCREEN_BOTTOM,0);
    uiCommand(&ui,UI_BACK,0);
    assert(ui.pets[2].variant==variant && ui.pets[2].screen==1);
    uiCommand(&ui,UI_EXIT,0);
    assert(ui.mode==UI_EXIT_PROMPT && ui.running);
    hitboxes(&ui);
    snapshot(&ui,"save-on-exit");
    uiCommand(&ui,UI_BACK,0);
    assert(ui.count==MAX_PETS);
    hitboxes(&ui);
    snapshot(&ui,"three-pets");
    uiCommand(&ui,UI_TAB_CATALOGUE,0);
    uiCommand(&ui,UI_PICK_CARD,1);
    uiCommand(&ui,UI_COMMIT,0);
    assert(ui.mode==UI_MESSAGE && ui.count==MAX_PETS);
    hitboxes(&ui);
    uiCommand(&ui,UI_DISMISS,0);
    uiCommand(&ui,UI_BACK,0);
    uiFocusMove(&ui,(int)UI_SPECIES_COUNT-1-(int)uiFocus(&ui));
    uiCommand(&ui,UI_PAGE_NEXT,0);
    assert(uiFocus(&ui)==UI_SPECIES_COUNT-1);
    uiCommand(&ui,UI_PAGE_PREVIOUS,0);
    assert(uiFocus(&ui)==UI_SPECIES_COUNT-5);
    uiCommand(&ui,UI_TAB_PETS,0);
    uiCommand(&ui,UI_PICK_CARD,MAX_PETS-1);
    unsigned before=ui.count;
    uiCommand(&ui,UI_DELETE,0);
    assert(ui.count==before-1 && ui.mode==UI_LIST && ui.dirty);
    uiCommand(&ui,UI_TAB_CATALOGUE,0);
    uiFocusMove(&ui,-(int)uiFocus(&ui));
    uiTouch(&ui,true,24,70);
    UiHit release=uiTouch(&ui,false,0,0);
    assert(release.action==UI_PICK_CARD && release.index==0);
    uiTouch(&ui,true,24,70);
    uiTouch(&ui,true,24,156);
    release=uiTouch(&ui,false,0,0);
    assert(release.action==UI_NONE);
    uiTouch(&ui,true,110,70);
    uiTouch(&ui,true,40,70);
    release=uiTouch(&ui,false,0,0);
    assert(release.action==UI_PAGE_NEXT);
    uiCommand(&ui,release.action,0);
    assert(uiFocus(&ui)==4);
    for(unsigned i=0;i<UI_SPECIES_COUNT;i++) {
        uiFocusMove(&ui,(int)i-(int)uiFocus(&ui));
        hitboxes(&ui);
    }
    uiMessage(&ui,"Pets applied","Restart the console to see your selection in the HOME Menu.");
    ui.busy=true;
    UiHit busyHits[24];
    assert(uiHits(&ui,busyHits,24)==0);
    uiCommand(&ui,UI_BACK,0);
    assert(ui.mode==UI_MESSAGE);
    ui.busy=false;
    hitboxes(&ui);
    snapshot(&ui,"pets-applied");
    uiCommand(&ui,UI_EXIT,0);
    assert(ui.mode==UI_EXIT_PROMPT && ui.running);
    uiCommand(&ui,UI_EXIT,0);
    assert(ui.mode==UI_LIST && ui.running);
    uiCommand(&ui,UI_TAB_PETS,0);
    uiCommand(&ui,UI_PICK_CARD,0);
    assert(ui.draft.tilt==1);
    uiCommand(&ui,UI_TILT,0);
    assert(ui.draft.tilt==0 && ui.pets[0].tilt==1);
    uiCommand(&ui,UI_BACK,0);
    assert(ui.pets[0].tilt==1);
    uiCommand(&ui,UI_PICK_CARD,0);
    uiCommand(&ui,UI_TILT,0);
    uiCommand(&ui,UI_COMMIT,0);
    assert(ui.pets[0].tilt==0 && ui.dirty);
    assert(configSave(ui.pets,ui.count));
    Pet reloaded[MAX_PETS]={0};
    unsigned count=0;
    assert(configLoad(reloaded,&count) && count==ui.count && reloaded[0].tilt==0);
    for(unsigned i=0;i<count;i++) animationFree(&reloaded[i].animation);
    ui.detectedRegion=HOME_USA;
    ui.homeVersion=30720;
    uiCommand(&ui,UI_HOME_SETTINGS,0);
    assert(ui.mode==UI_HOME_OPTIONS && !ui.home.battery && ui.home.pets);
    hitboxes(&ui);
    uiCommand(&ui,UI_BATTERY,0);
    assert(ui.home.battery && ui.dirty);
    uiCommand(&ui,UI_HOME_PETS,0);
    assert(!ui.home.pets && ui.count==count);
    snapshot(&ui,"home-settings-usa");
    assert(homeOptionsSave(&ui.home));
    HomeOptions options;
    assert(homeOptionsLoad(&options) && options.battery && !options.pets && options.region==HOME_AUTO);
    uiCommand(&ui,UI_HOME_REGION,0);
    uiCommand(&ui,UI_HOME_REGION,0);
    assert(ui.home.region==HOME_EUR);
    ui.detectedRegion=HOME_EUR;
    ui.homeVersion=29696;
    hitboxes(&ui);
    snapshot(&ui,"home-settings-eur");
    uiCommand(&ui,UI_HOME_PETS,0);
    assert(ui.home.pets);
    uiCommand(&ui,UI_HOME_PETS,0);
    assert(!ui.home.pets);
    uiCommand(&ui,UI_HOME_REGION,0);
    assert(ui.home.region==HOME_JPN);
    uiCommand(&ui,UI_HOME_REGION,0);
    assert(ui.home.region==HOME_KOR);
    uiCommand(&ui,UI_BATTERY,0); // A previously enabled option can always be turned off.
    assert(!ui.home.battery);
    uiCommand(&ui,UI_BATTERY,0);
    assert(!ui.home.battery);
    for(unsigned i=0;i<3;i++) uiCommand(&ui,UI_HOME_REGION,0);
    assert(ui.home.region==HOME_AUTO);
    ui.detectedRegion=HOME_UNKNOWN;
    ui.homeVersion=0;
    hitboxes(&ui);
    snapshot(&ui,"home-settings-unknown");
    uiCommand(&ui,UI_BACK,0);
    assert(ui.mode==UI_LIST && ui.dirty);
    FILE *bad=fopen("sdmc:/3ds/Pet3DS/home.cfg","w");
    assert(bad); fputs("PET3DS_HOME 1 999 1 1\n",bad); fclose(bad);
    assert(!homeOptionsLoad(&options) && options.region==HOME_AUTO && !options.battery && options.pets);
    ui.mode=UI_LIST;
    uiCommand(&ui,UI_TAB_CATALOGUE,0);
    unsigned covered=0;
    for(unsigned i=0;i<UI_SPECIES_COUNT;i++) {
        for(unsigned n=0;n<UI_SPECIES[i].count;n++) {
            unsigned variant=UI_VARIANTS[UI_SPECIES[i].first+n];
            assert(variant<VARIANT_COUNT);
            assert(!strcmp(VARIANTS[variant].species,UI_SPECIES[i].key));
            assert(!strcmp(uiSpeciesLabel(variant),UI_SPECIES[i].label));
            covered++;
        }
    }
    assert(covered==VARIANT_COUNT);
    for(unsigned i=27;i<UI_SPECIES_COUNT;i++) {
        if(i==27 || strcmp(UI_SPECIES[i].group,UI_SPECIES[i-1].group)) {
            uiFocusMove(&ui,(int)i-(int)uiFocus(&ui));
            char name[64];snprintf(name,sizeof(name),"catalogue-group-%u",i);
            snapshot(&ui,name);
        }
        uiCommand(&ui,UI_PICK_CARD,i);
        assert(ui.mode==UI_EDITOR && ui.draft.animation.frameCount>0);
        const char *species=UI_SPECIES[i].key;
        if(!strcmp(species,"doki-doki-rpg")) {
            const char *characters[] = {"Monika", "Sayori", "Natsuki", "Yuri", "MC"};
            unsigned actions = 12;
            unsigned first = ui.draft.variant;
            assert(UI_SPECIES[i].count == 5);
            for(unsigned character=0;character<5;character++) {
                char label[64];uiColorLabel(ui.draft.variant,label,sizeof(label));
                assert(!strcmp(label,characters[character]));
                assert(!ui.draft.profile.nextCount[PET_CLIMB]);
                uiCommand(&ui,UI_MODE_FIXED,0);
                unsigned seen=0;
                for(unsigned action=0;action<actions;action++) {
                    assert(ui.draft.action == action);
                    seen++;
                    uiCommand(&ui,UI_ANIMATION_NEXT,0);
                }
                assert(seen == actions && ui.draft.action == 0);
                char name[64];snprintf(name,sizeof(name),"edit-%s-%u",species,character);
                snapshot(&ui,name);
                uiCommand(&ui,UI_COLOR_NEXT,0);
            }
            assert(ui.draft.variant == first);
        } else if(!strcmp(species,"hinata") || !strcmp(species,"sailor-moon")) {
            const char *labels[] = {"Idle", "Walk", "Run", "Front step", "Back step"};
            assert(UI_SPECIES[i].count == 1 && !ui.draft.profile.nextCount[PET_CLIMB]);
            uiCommand(&ui,UI_MODE_FIXED,0);
            for(unsigned action=0;action<5;action++) {
                assert(!strcmp(uiAnimationLabel(&ui.draft),labels[action]));
                uiCommand(&ui,UI_ANIMATION_NEXT,0);
            }
            assert(ui.draft.action == 0);
            char name[64];snprintf(name,sizeof(name),"edit-%s",species);snapshot(&ui,name);
        } else if(!strcmp(species,"djinn")) {
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Idle"));
            snapshot(&ui,"edit-djinn");
            uiCommand(&ui,UI_COLOR_NEXT,0);
            char label[64];uiColorLabel(ui.draft.variant,label,sizeof(label));
            assert(!strcmp(label,"Mars / Forge"));
            uiCommand(&ui,UI_MODE_FIXED,0);
            uiCommand(&ui,UI_ANIMATION_NEXT,0);
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Walk"));
            uiCommand(&ui,UI_ANIMATION_NEXT,0);
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Run"));
        } else if(ui.draft.profile.speed==0) {
            float position=ui.draft.motion.x;
            for(unsigned frame=0;frame<30;frame++) {
                ui.tiltDirection=frame%2 ? -1 : 1;
                uiStep(&ui,0.1f);
                assert(ui.draft.motion.x==position && !ui.draft.motion.tiltDriven);
            }
            char name[64];snprintf(name,sizeof(name),"edit-%s",species);
            snapshot(&ui,name);
            uiCommand(&ui,UI_TILT,0);
            assert(ui.draft.motion.x==position);
        } else if(strcmp(UI_SPECIES[i].group,"Pokemon")) {
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Idle"));
            uiCommand(&ui,UI_MODE_FIXED,0);
            uiCommand(&ui,UI_ANIMATION_NEXT,0);
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Walk"));
            if(!strcmp(species,"miku")) {
                snapshot(&ui,"edit-miku");
                unsigned initial=ui.draft.variant;
                assert(UI_SPECIES[i].count==3);
                for(unsigned style=0;style<UI_SPECIES[i].count;style++) {
                    uiCommand(&ui,UI_COLOR_NEXT,0);
                    assert(!strcmp(VARIANTS[ui.draft.variant].species,"miku"));
                    assert(!strcmp(uiAnimationLabel(&ui.draft),"Walk"));
                    char name[64];snprintf(name,sizeof(name),"edit-miku-style-%u",style);
                    snapshot(&ui,name);
                }
                assert(ui.draft.variant==initial);
                uiCommand(&ui,UI_COLOR_PREVIOUS,0);
                assert(!strcmp(VARIANTS[ui.draft.variant].color,"shimeji"));
                uiCommand(&ui,UI_COLOR_NEXT,0);
                assert(ui.draft.variant==initial);
            }
            if(!strcmp(species,"kirby")) snapshot(&ui,"edit-kirby");
            if(!strcmp(species,"agumon")) snapshot(&ui,"edit-agumon");
            uiCommand(&ui,UI_ANIMATION_NEXT,0);
            assert(!strcmp(uiAnimationLabel(&ui.draft),"Run"));
        } else {
            uiCommand(&ui,UI_MODE_FIXED,0);
            const char *expected = (!strcmp(species,"espeon") || !strcmp(species,"mimikyu")) ? "Sleep" : "Pose";
            for(unsigned a=0;a<PET_ACTIONS && strcmp(uiAnimationLabel(&ui.draft),expected);a++)
                uiCommand(&ui,UI_ANIMATION_NEXT,0);
            assert(!strcmp(uiAnimationLabel(&ui.draft),expected));
            if(!strcmp(species,"pikachu")) snapshot(&ui,"edit-pikachu");
        }
        uiCommand(&ui,UI_BACK,0);
    }
    ui.mode=UI_LUMA_PROMPT;ui.returnMode=UI_HOME_OPTIONS;ui.lumaApplyPending=true;
    hitboxes(&ui);snapshot(&ui,"luma-confirmation");
    assert(!uiCommand(&ui,UI_APPLY,0) && !uiCommand(&ui,UI_SAVE,0));
    assert(!uiCommand(&ui,UI_BACK,0) && ui.mode==UI_HOME_OPTIONS && !ui.lumaApplyPending);
    ui.mode=UI_LUMA_PROMPT;ui.lumaApplyPending=true;
    assert(uiCommand(&ui,UI_LUMA_ENABLE,0) && ui.mode==UI_HOME_OPTIONS && !ui.lumaApplyPending);
    assert(!uiCommand(&ui,UI_LUMA_ENABLE,0));
    ui.mode=UI_LIST;
    uiCommand(&ui,UI_UPDATES_OPEN,0);
    assert(ui.mode==UI_UPDATES);
    hitboxes(&ui);snapshot(&ui,"updates");
    assert(!uiCommand(&ui,UI_UPDATE_INSTALL,0));
    assert(!uiCommand(&ui,UI_UPDATE_OFFER,0) && ui.mode==UI_UPDATES);
    ui.updateAvailable=true;strcpy(ui.updateVersion,"1.0.7");
    uiCommand(&ui,UI_UPDATE_OFFER,0);
    assert(ui.mode==UI_UPDATE_PROMPT);
    hitboxes(&ui);snapshot(&ui,"update-confirmation");
    assert(uiCommand(&ui,UI_UPDATE_INSTALL,0));
    uiCommand(&ui,UI_BACK,0);
    assert(ui.mode==UI_UPDATES && !uiCommand(&ui,UI_UPDATE_INSTALL,0));
    assert(uiCommand(&ui,UI_UPDATE_CHECK,0));
    ui.busy=true;assert(!uiCommand(&ui,UI_UPDATE_CHECK,0));ui.busy=false;
    ui.updateInstalled=true;uiMessage(&ui,"Update installed","Close and reopen Pet3DS.");
    hitboxes(&ui);snapshot(&ui,"update-installed");
    uiCommand(&ui,UI_DISMISS,0);assert(!ui.running);
    ui.updateInstalled=false;ui.updateRestart=false;ui.running=true;ui.homeReload=true;
    uiMessage(&ui,"Pets applied","Return to HOME to reload the menu.");
    hitboxes(&ui);snapshot(&ui,"home-reload-ready");
    assert(!uiCommand(&ui,UI_BACK,0) && !ui.running);
    ui.homeReload=false;ui.running=true;ui.consoleRestart=true;ui.mode=UI_LIST;
    uiMessage(&ui,"HOME code updated","Restart the console once to activate the new engine.");
    hitboxes(&ui);snapshot(&ui,"home-engine-restart");
    assert(!uiCommand(&ui,UI_BACK,0) && ui.running && !ui.consoleRestart);
    ui.consoleRestart=true;uiMessage(&ui,"HOME code updated","Restart the console once.");
    assert(!uiCommand(&ui,UI_DISMISS,0) && !ui.running && ui.consoleRestart);
    uiFree(&ui);
    puts("UI state, edits, cancel, limits, touch release, drag, paging and hitboxes passed");
    return 0;
}
'''


def color(value):
    return (value & 255, value >> 8 & 255, value >> 16 & 255, value >> 24 & 255)


def render(commands, variants, atlas, destination):
    screens = [Image.new("RGBA", (400, 240)), Image.new("RGBA", (320, 240))]
    index = 0
    font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
    for item in commands:
        kind = item["type"]
        if kind == "screen":
            index = item["screen"]
            continue
        image = screens[index]
        draw = ImageDraw.Draw(image)
        if kind == "rect":
            draw.rounded_rectangle((item["x"], item["y"], item["x"] + item["w"] - 1, item["y"] + item["h"] - 1), radius=item["radius"], fill=color(item["color"]))
        elif kind == "text":
            font = ImageFont.truetype(font_path, max(8, round(item["scale"] * 30)))
            label = item["text"]
            if item["align"] == 2:
                lines, line = [], ""
                for word in label.split():
                    test = (line + " " + word).strip()
                    if font.getlength(test) > item["w"] and line:
                        lines.append(line)
                        line = word
                    else:
                        line = test
                lines.append(line)
                label = "\n".join(lines)
                x, y = item["x"], item["y"]
            else:
                width = font.getlength(label)
                if width > item["w"]:
                    font = ImageFont.truetype(font_path, max(6, round(font.size * item["w"] / width)))
                    width = font.getlength(label)
                x = item["x"] + ((item["w"] - width) / 2 if item["align"] == 1 else 0)
                y = item["y"] + (item["h"] - font.size) / 2
            bounds = font.getbbox(label.split("\n")[0])
            draw.multiline_text((x, y - bounds[1]), label, font=font, fill=color(item["color"]), spacing=3)
        elif kind == "thumb":
            variant = item["variant"]
            x, y = variant % 16 * 32, variant // 16 * 32
            sprite = atlas.crop((x, y, x + 32, y + 32))
            size = min(item["w"], item["h"])
            sprite = sprite.resize((size, size), Image.Resampling.NEAREST)
            image.alpha_composite(sprite, (item["x"] + (item["w"] - size) // 2, item["y"] + (item["h"] - size) // 2))
        elif kind == "pet":
            animation = variants[item["variant"]]["animations"][item["action"]]
            packed = (ROOT / "romfs/pets" / animation["file"]).read_bytes()
            w, h, frames = struct.unpack_from("<3H", packed, 6)
            start = 12 + frames * 2 + item["frame"] * w * h * 4
            sprite = Image.frombytes("RGBA", (w, h), packed[start:start + w * h * 4])
            if item["direction"] < 0:
                sprite = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            sprite = sprite.resize((round(w * item["scale"]), round(h * item["scale"])), Image.Resampling.NEAREST)
            image.alpha_composite(sprite, (round(item["x"]), round(item["y"])))
    combined = Image.new("RGBA", (400, 488), (8, 20, 28, 255))
    combined.alpha_composite(screens[0], (0, 0))
    combined.alpha_composite(screens[1], (40, 248))
    combined.resize((800, 976), Image.Resampling.NEAREST).convert("RGB").save(destination)


def main():
    output = ROOT / "build/ui-preview"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pet3ds-ui-") as temp:
        temp = Path(temp)
        (temp / "romfs:").symlink_to(ROOT / "romfs")
        sd = temp / "sdmc:/3ds/Pet3DS"
        sd.mkdir(parents=True)
        (sd / "pets.cfg").write_text("PET3DS 1\nchicken gray walk 1\nclippy green walk 2\n")
        source = temp / "ui-test.c"
        source.write_text(HARNESS)
        binary = temp / "check"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", "-I", str(ROOT / "include"),
                        str(source), str(ROOT / "source/ui.c"), str(ROOT / "source/ui_view.c"), str(ROOT / "source/pets.c"),
                        str(ROOT / "source/behavior.c"), str(ROOT / "source/home_options.c"), str(ROOT / "source/storage.c"), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], cwd=temp, check=True)
        variants = json.loads((ROOT / "assets/catalogue.json").read_text())["variants"]
        order = json.loads((ROOT / "build/ui-catalogue-order.json").read_text())
        group_names = ["VS Code Pets", "Pokemon", "Digimon", "Golden Sun", "Hatsune Miku", "Kirby", "Mario", "Sonic", "Zelda", "Doki Doki", "Naruto", "Sailor Moon", "Aquarium", "Kawaii food"]
        assert list(dict.fromkeys(row["group"] for row in order)) == group_names
        assert [row["species"] for row in order[:27]] == list(dict.fromkeys(v["type"] for v in variants[:95]))
        assert sorted(index for row in order for index in row["variants"]) == list(range(len(variants)))
        source = json.loads((ROOT / "assets/characters/sources.json").read_text())
        pokemon = [entry["species"] for entry in sorted(source["pokemon"], key=lambda e: int(e["dex"]))]
        assert [row["species"] for row in order if row["group"] == "Pokemon"] == pokemon
        assert next(row["variants"] for row in order if row["species"] == "miku") == [104, 125, 126]
        atlas = Image.open(ROOT / "build/ui-thumbnails.png").convert("RGBA")
        assert (len(variants) % 16 + 1) * 32 <= atlas.width
        assert (len(variants) // 16 + 1) * 32 <= atlas.height
        for path in sorted(temp.glob("*.jsonl")):
            shutil.copy2(path, output / path.name)
            render([json.loads(line) for line in path.read_text().splitlines()], variants, atlas, output / (path.stem + ".png"))
    (output / "report.json").write_text(json.dumps({"status": "passed", "font_preview": "Arial approximation of the native 3DS system font",
        "checks": ["legacy configuration", "new pet", "editing", "cancel retains existing pet", "three-pet limit", "deletion",
                   "unsaved exit prompt", "catalogue boundaries", "touch release", "drag cancellation", "swipe paging", "touch target bounds"]}, indent=2) + "\n")
    print(f"Production UI layout previews written in {output}")


if __name__ == "__main__":
    main()
