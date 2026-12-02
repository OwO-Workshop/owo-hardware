CC ?= clang
CFLAGS_COMMON := -std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -Wno-sign-conversion -O2 -g
SANITIZE_FLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer

CORE_INC := components/owo_core/include
DRV_INC := components/owo_drivers/include
ISO_C11_HDRS := \
	$(wildcard $(CORE_INC)/*.h) \
	$(DRV_INC)/owo_driver_core.h \
	$(DRV_INC)/max98357_audio_core.h
ISO_C11_SRCS := \
	components/owo_core/src/owo_error.c \
	components/owo_core/src/owo_pogo_dock.c \
	components/owo_core/src/owo_cobs_crc.c \
	components/owo_core/src/owo_audio_dsp.c \
	components/owo_core/src/owo_rgb_budget.c \
	components/owo_core/src/owo_display_core.c \
	components/owo_core/src/owo_state.c \
	components/owo_core/src/owo_protocol.c \
	components/owo_drivers/src/owo_driver_core.c \
	components/owo_drivers/src/max98357_audio_core.c

POSIX_SRCS := \
	components/owo_drivers/src/storage_fs_core.c

CORE_SRCS := $(ISO_C11_SRCS) $(POSIX_SRCS)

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

.PHONY: all test check-c11-portability clean

all: test

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

check-c11-portability: $(ISO_C11_SRCS) $(ISO_C11_HDRS)
	$(CC) $(CFLAGS_COMMON) -DCONFIG_OWO_BOARD_TERMINAL_V3=1 -I$(CORE_INC) -I$(DRV_INC) -fsyntax-only $(ISO_C11_SRCS)
	@if grep -nE '(<(sys/|unistd\.h|dirent\.h|pthread\.h)|(^|[^A-Za-z0-9_])(off_t|ssize_t|fseeko|ftello|strnlen|strdup|strndup|usleep|nanosleep|clock_gettime|dprintf|mkstemp|mkdtemp|fileno|fdopen|strlcpy|strlcat|M_PI)([^A-Za-z0-9_]|$$))' $(ISO_C11_SRCS) $(ISO_C11_HDRS); then \
		echo "ERROR: POSIX/BSD header or non-ISO-C11 symbol found in pure ISO C11 sources"; \
		exit 1; \
	else \
		rc=$$?; if [ $$rc -ne 1 ]; then exit $$rc; fi; \
	fi

$(BIN_TERMINAL): $(CORE_SRCS) $(TEST_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -DCONFIG_OWO_BOARD_TERMINAL_V3=1 -I$(CORE_INC) -I$(DRV_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -lm -lpthread -o $@

$(BIN_WAVESHARE): $(CORE_SRCS) $(TEST_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -DCONFIG_OWO_BOARD_WAVESHARE_241=1 -I$(CORE_INC) -I$(DRV_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -lm -lpthread -o $@

test: check-c11-portability $(BIN_TERMINAL) $(BIN_WAVESHARE)
	./$(BIN_TERMINAL)
	./$(BIN_WAVESHARE)

clean:
	rm -rf $(BUILD_DIR)
