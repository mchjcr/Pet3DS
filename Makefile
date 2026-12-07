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
CFLAGS += $(INCLUDE) -D__3DS__ -fstack-usage
CFLAGS += $(EXTRA_CFLAGS)
LDFLAGS = -specs=3dsx.specs -g $(ARCH) -Wl,-Map,$(notdir $*.map)
TLS_ROOT := $(if $(TOPDIR),$(TOPDIR),$(CURDIR))/build/tls/mbedtls-3.6.5
GZIP_ROOT := $(if $(TOPDIR),$(TOPDIR),$(CURDIR))/build/gzip
LZ4_ROOT := $(if $(TOPDIR),$(TOPDIR),$(CURDIR))/build/lz4
LIBS := -lcitro2d -lcitro3d -lz -llz4 -lmbedtls -lmbedx509 -lmbedcrypto -lctru -lm

ifneq ($(BUILD),$(notdir $(CURDIR)))
export OUTPUT := $(CURDIR)/$(TARGET)
export TOPDIR := $(CURDIR)
export VPATH := $(CURDIR)/source
export DEPSDIR := $(CURDIR)/$(BUILD)
export OFILES := $(notdir $(patsubst %.c,%.o,$(filter-out source/home_native.c,$(wildcard source/*.c))))
export INCLUDE := -I$(CURDIR)/include -I$(CTRULIB)/include -I$(TLS_ROOT)/include -I$(GZIP_ROOT)/zlib-1.4 -I$(LZ4_ROOT)/lz4-1.10.0/lib
export LIBPATHS := -L$(CTRULIB)/lib -L$(TLS_ROOT)/library -L$(GZIP_ROOT)/arm -L$(LZ4_ROOT)/arm
export LD := $(CC)
export _3DSXDEPS := $(OUTPUT).smdh
ROMFS_STAGE := $(shell python3 $(CURDIR)/tools/stage_romfs.py --path)
export _3DSXFLAGS := --smdh=$(OUTPUT).smdh --romfs=$(ROMFS_STAGE)

.PHONY: all assets cia clean
all: assets
	@mkdir -p $(BUILD)
	@$(MAKE) --no-print-directory -C $(BUILD) -f $(CURDIR)/Makefile

assets:
	$(PYTHON) tools/setup_update_tls.py
	$(PYTHON) tools/setup_update_gzip.py
	$(PYTHON) tools/setup_update_lz4.py
	@mkdir -p romfs/update
	cp assets/update/cacert.pem romfs/update/cacert.pem
	cp assets/update/MBEDTLS-LICENSE.txt romfs/update/MBEDTLS-LICENSE.txt
	cp assets/update/MPL-LICENSE.txt romfs/update/MPL-LICENSE.txt
	cp assets/update/JSMN-LICENSE.txt romfs/update/JSMN-LICENSE.txt
	cp assets/update/ZLIB-LICENSE.txt romfs/update/ZLIB-LICENSE.txt
	cp assets/update/LZ4-LICENSE.txt romfs/update/LZ4-LICENSE.txt
	$(PYTHON) tools/build_assets.py
	$(PYTHON) tools/build_home_support.py
	$(PYTHON) tools/build_battery_support.py
	$(PYTHON) tools/build_ui_assets.py
	$(PYTHON) tools/stage_romfs.py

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
