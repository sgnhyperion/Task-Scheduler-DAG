SHELL := /bin/bash
GRADER_DIR := $(shell dirname $(realpath $(lastword $(MAKEFILE_LIST))))/grader
PROJECT_DIR := $(shell dirname $(realpath $(lastword $(MAKEFILE_LIST))))

.PHONY: test-public clean

test-public:
	@$(GRADER_DIR)/grade.sh $(PROJECT_DIR)/tests/public1

clean:
	@echo "Nothing to clean."
