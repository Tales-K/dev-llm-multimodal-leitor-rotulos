#!/usr/bin/env bash
# Gera relatorio.pdf a partir de relatorio.md (pandoc -> HTML -> PDF pelo Chromium sem interface).
set -euo pipefail
cd "$(dirname "$0")"
pandoc relatorio.md -s --metadata lang=pt-BR --css estilo.css --self-contained -o relatorio.html
chromium --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="$PWD/relatorio.pdf" "file://$PWD/relatorio.html" 2>/dev/null
rm -f relatorio.html
echo "gerado: $PWD/relatorio.pdf"
