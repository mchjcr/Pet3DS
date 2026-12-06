DEVKITPRO ?= /opt/devkitpro
DEVKITARM ?= $(DEVKITPRO)/devkitARM
CTRULIB ?= $(DEVKITPRO)/libctru
PYTHON ?= .venv/bin/python
APP_ICON ?= $(CURDIR)/icon.png
export DEVKITPRO DEVKITARM CTRULIB APP_ICON
include $(DEVKITARM)/3ds_rules

TARGET := Pet3DS-UI
BUILD := build
SOURCES := source
INCLUDES := include
APP_TITLE := Pet3DS
VERSION_SCRIPT := $(if $(TOPDIR),$(TOPDIR),$(CURDIR))/tools/app_version.py
APP_VERSION_LABEL := $(shell python3 "$(VERSION_SCRIPT)" --display)
APP_DESCRIPTION := HOME Menu pets - v$(APP_VERSION_LABEL)
APP_AUTHOR := Pet3DS
export APP_TITLE APP_DESCRIPTION APP_AUTHOR
CIA_VERSION ?= $(shell python3 "$(VERSION_SCRIPT)" --numeric)

ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS := -g -Wall -Wextra -O2 -mword-relocations -ffunction-sections $(ARCH)
CFLAGS += $(INCLUDE) -D__3DS__
LDFLAGS = -specs=3dsx.specs -g $(ARCH) -Wl,-Map,$(notdir $*.map)
LIBS := -lcitro2d -lcitro3d -lctru -lm

ifneq ($(BUILD),$(notdir $(CURDIR)))
export OUTPUT := $(CURDIR)/$(TARGET)
export TOPDIR := $(CURDIR)
export VPATH := $(CURDIR)/source
export DEPSDIR := $(CURDIR)/$(BUILD)
export OFILES := $(notdir $(patsubst %.c,%.o,$(filter-out source/home_native.c,$(wildcard source/*.c))))
export INCLUDE := -I$(CURDIR)/include -I$(CTRULIB)/include
export LIBPATHS := -L$(CTRULIB)/lib
export LD := $(CC)
export _3DSXDEPS := $(OUTPUT).smdh
export _3DSXFLAGS := --smdh=$(OUTPUT).smdh --romfs=$(CURDIR)/romfs

.PHONY: all assets cia clean
all: assets
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -C $(BUILD) -f $(CURDIR)/Makefile

assets:
	$(PYTHON) tools/build_assets.py
	$(PYTHON) tools/build_home_support.py
	$(PYTHON) tools/build_battery_support.py
	$(PYTHON) tools/build_ui_assets.py

cia: all
	$(PYTHON) tools/build_cia.py --version $(CIA_VERSION)

clean:
	rm -rf $(BUILD) $(TARGET).3dsx $(TARGET).smdh $(TARGET).elf $(TARGET).map Pet3DS.cia
else
$(OUTPUT).3dsx: $(OUTPUT).elf $(_3DSXDEPS)
$(OUTPUT).elf: $(OFILES)
$(OUTPUT).smdh: $(TOPDIR)/include/app_version.h $(TOPDIR)/tools/app_version.py
$(OFILES): $(wildcard $(TOPDIR)/include/*.h)
-include $(DEPSDIR)/*.d
endif
