#!/bin/sh
# Альтернатива без Python: копирует хук в .git/hooks.
set -e
cd "$(dirname "$0")/.."
cp hooks/pre-commit .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
echo "pre-commit хук установлен: .git/hooks/pre-commit"
