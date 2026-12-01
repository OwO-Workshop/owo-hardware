CC ?= clang
CFLAGS_COMMON := -std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -O2 -g
SANITIZE_FLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer

CORE_INC := core
CORE_SRCS := \
	core/owo_pad_rgb_budget.c \
	core/owo_pad_usb_source.c \
	core/owo_pad_keymap_logic.c

TEST_SRCS := \
	tests/test_pins.c \
	tests/test_rgb_budget.c \
	tests/test_usb_source.c \
	tests/test_keymap_logic.c \
	tests/test_main.c

BUILD_DIR := build_host
BIN_TESTS := $(BUILD_DIR)/owo_pad_host_tests

.PHONY: all test clean

all: test

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BIN_TESTS): $(CORE_SRCS) $(TEST_SRCS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -I$(CORE_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -o $@

test: $(BIN_TESTS)
	./$(BIN_TESTS)
	python3 tests/validate_qmk_vial_json.py

clean:
	rm -rf $(BUILD_DIR)
