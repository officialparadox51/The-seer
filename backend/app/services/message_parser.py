"""
Detect crypto token references inside Telegram message text.

Patterns detected:
  - EVM contract addresses  : 0x[hex]{40}
  - Solana contract addresses: base58, 32-44 chars (heuristic)
  - Dollar-sign tickers      : $PEPE  $SOL  (2-12 uppercase letters)
  - Explicit CA labels       : "CA: <address>", "contract: <address>"
"""

import re
from dataclasses import dataclass

# ── Regex patterns ─────────────────────────────────────────────────────────────
_EVM_RE = re.compile(r"\b(0x[a-fA-F0-9]{40})\b")
_SOL_RE = re.compile(r"\b([1-9A-HJ-NP-Za-km-z]{32,44})\b")
_TICKER_RE = re.compile(r"\$([A-Z]{2,12})\b")
_CA_LABEL_RE = re.compile(
    r"(?:CA|contract|address|addr)[:\s]+([0-9A-Za-z]{32,66})",
    re.IGNORECASE,
)

# Common Solana program IDs / system addresses to exclude
_SOL_BLACKLIST = {
    "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",  # Token program
    "11111111111111111111111111111111",               # System program
    "So11111111111111111111111111111111111111112",    # wSOL
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v", # USDC
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB",  # USDT
}

# Well-known tickers to skip (not useful "calls")
_TICKER_BLACKLIST = {"USD", "ETH", "BTC", "BNB", "SOL", "USDT", "USDC", "NFT", "API"}


@dataclass
class DetectedToken:
    address: str
    symbol: str | None
    detection_type: str   # "evm", "solana", "ticker", "ca_label"
    raw_match: str


def parse_message(text: str) -> list[DetectedToken]:
    """Return all unique token references found in *text*."""
    found: dict[str, DetectedToken] = {}

    def add(address: str, symbol: str | None, dtype: str, raw: str) -> None:
        key = address.lower()
        if key not in found:
            found[key] = DetectedToken(address=address, symbol=symbol, detection_type=dtype, raw_match=raw)

    # 1. EVM addresses (highest confidence)
    for m in _EVM_RE.finditer(text):
        addr = m.group(1)
        add(addr, None, "evm", addr)

    # 2. Explicit CA / contract labels
    for m in _CA_LABEL_RE.finditer(text):
        addr = m.group(1)
        if _EVM_RE.match(addr):
            add(addr, None, "evm", addr)
        elif len(addr) >= 32:
            add(addr, None, "solana", addr)

    # 3. Solana addresses (lower confidence — exclude blacklist, require long enough)
    for m in _SOL_RE.finditer(text):
        addr = m.group(1)
        if addr in _SOL_BLACKLIST:
            continue
        if len(addr) < 32 or len(addr) > 44:
            continue
        # Avoid matching plain English words
        if addr.isalpha() and len(addr) < 10:
            continue
        add(addr, None, "solana", addr)

    # 4. Dollar-sign tickers (lowest confidence — need price lookup to validate)
    for m in _TICKER_RE.finditer(text):
        ticker = m.group(1)
        if ticker in _TICKER_BLACKLIST:
            continue
        key = f"$ticker:{ticker}"
        if key not in found:
            found[key] = DetectedToken(
                address=key,
                symbol=ticker,
                detection_type="ticker",
                raw_match=f"${ticker}",
            )

    return list(found.values())
