"""Paket `python -m kutuphane` komutuyla çalıştırıldığında giriş noktası."""

from __future__ import annotations

from kutuphane.cli import calistir

if __name__ == "__main__":
    raise SystemExit(calistir())
