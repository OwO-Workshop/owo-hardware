CC ?= clang
CFLAGS_COMMON := -std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -Wno-sign-conversion -O2 -g
SANITIZE_FLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer

CORE_INC := components/owo_core/include
DRV_INC := components/owo_drivers/include
CORE_SRCS := \
	components/owo_core/src/owo_error.c \
	components/owo_core/src/owo_pogo_dock.c \
	components/owo_core/src/owo_cobs_crc.c \
	components/owo_core/src/owo_audio_dsp.c \
	components/owo_core/src/owo_rgb_budget.c \
	components/owo_core/src/owo_display_core.c \
	components/owo_core/src/owo_state.c \
	components/owo_core/src/owo_protocol.c \
	components/owo_drivers/src/owo_driver_core.c \
	components/owo_drivers/src/storage_fs_core.c \
	components/owo_drivers/src/max98357_audio_core.c

TEST_SRCS := \
	tests/test_pins.c \
	tests/test_pogo_dock.c \
	tests/test_cobs_crc.c \
	tests/test_audio_dsp.c \
	tests/test_rgb_budget.c \
	tests/test_display_core.c \
	tests/test_state_wipe.c \
	tests/test_protocol_integration.c \
	tests/test_drivers.c \
	tests/test_main.c

BUILD_DIR := build_host
BIN_TERMINAL := $(BUILD_DIR)/owo_tests_terminal_v3
BIN_WAVESHARE := $(BUILD_DIR)/owo_tests_waveshare_241

.PHONY: all test clean

all: test

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BIN_TERMINAL): $(CORE_SRCS) $(TEST_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -DCONFIG_OWO_BOARD_TERMINAL_V3=1 -I$(CORE_INC) -I$(DRV_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -lm -lpthread -o $@

$(BIN_WAVESHARE): $(CORE_SRCS) $(TEST_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -DCONFIG_OWO_BOARD_WAVESHARE_241=1 -I$(CORE_INC) -I$(DRV_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -lm -lpthread -o $@

test: $(BIN_TERMINAL) $(BIN_WAVESHARE)
	./$(BIN_TERMINAL)
	./$(BIN_WAVESHARE)

clean:
	rm -rf $(BUILD_DIR)
