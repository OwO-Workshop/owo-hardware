CC ?= clang
CFLAGS_COMMON := -std=c11 -Wall -Wextra -Werror -Wpedantic -Wshadow -Wconversion -O2 -g
SANITIZE_FLAGS := -fsanitize=address,undefined -fno-omit-frame-pointer

CORE_INC := core
CORE_HDRS := $(wildcard core/*.h)
CORE_SRCS := \
	core/owo_pad_rgb_budget.c \
	core/owo_pad_usb_source.c

TEST_HDRS := tests/test_framework.h
TEST_SRCS := \
	tests/test_pins.c \
	tests/test_rgb_budget.c \
	tests/test_usb_source.c \
	tests/test_main.c

QMK_KB_DIR := keyboards/owo_pad
QMK_HDRS := $(wildcard $(QMK_KB_DIR)/*.h $(QMK_KB_DIR)/keymaps/vial/*.h tests/qmk_stubs/*.h)
QMK_INTEGRATION_SRCS := \
	$(CORE_SRCS) \
	$(QMK_KB_DIR)/owo_pad.c \
	$(QMK_KB_DIR)/keymaps/vial/keymap.c \
	tests/test_owo_pad_qmk_integration.c

BUILD_DIR := build_host
BIN_TESTS := $(BUILD_DIR)/owo_pad_host_tests
BIN_QMK_TESTS := $(BUILD_DIR)/owo_pad_qmk_integration_tests

.PHONY: all test clean

all: test

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BIN_TESTS): $(CORE_SRCS) $(CORE_HDRS) $(TEST_SRCS) $(TEST_HDRS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -I$(CORE_INC) -Itests $(CORE_SRCS) $(TEST_SRCS) -o $@

$(BIN_QMK_TESTS): $(QMK_INTEGRATION_SRCS) $(CORE_HDRS) $(QMK_HDRS) $(TEST_HDRS) | $(BUILD_DIR)
	$(CC) $(CFLAGS_COMMON) $(SANITIZE_FLAGS) -DQMK_KEYBOARD_H=\"owo_pad.h\" -I$(CORE_INC) -I$(QMK_KB_DIR) -Itests -Itests/qmk_stubs $(QMK_INTEGRATION_SRCS) -o $@

test: $(BIN_TESTS) $(BIN_QMK_TESTS)
	./$(BIN_TESTS)
	./$(BIN_QMK_TESTS)
	python3 tests/validate_qmk_vial_json.py

clean:
	rm -rf $(BUILD_DIR)
