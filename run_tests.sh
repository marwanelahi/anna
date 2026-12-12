#!/bin/bash
cd "$(dirname "$0")" || exit 1
for file in tests/test_*.py; do
    output=$(PYTHONPATH=. python "$file" 2>&1) || { echo "FAILED: $file"; echo "$output"; exit 1; }
    echo "$output" | grep -v "Anna's AI error"
done
echo "ALL TESTS PASSED"
