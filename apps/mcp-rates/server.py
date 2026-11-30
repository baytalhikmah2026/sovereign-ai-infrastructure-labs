"""Meridian Bank's rates desk as an MCP server (Lab 71).

Tools:     convert (money from one currency to another), transfer_fee (what a transfer costs)
Resource:  rates://today (today's reference rates)
Prompt:    explain_fee (a ready-made question about a transfer)

Run as `python server.py` and it speaks MCP over stdio (one local client starts it).
With MCP_TRANSPORT=http it serves Streamable HTTP on port 8000 at /mcp (Lab 73).
"""

import os
from decimal import ROUND_HALF_UP, Decimal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel

mcp = MCPServer(
    "meridian-rates",
    instructions="Meridian Bank's rates desk: currency conversion and transfer fees.",
)

# Reference rates: 1 EUR buys this much of each currency (fixed for the labs)
RATES_PER_EUR = {
    "EUR": Decimal("1"),
    "USD": Decimal("1.0850"),
    "GBP": Decimal("0.8550"),
    "CHF": Decimal("0.9420"),
}
CENT = Decimal("0.01")


class Conversion(BaseModel):
    amount: str
    from_currency: str
    to_currency: str
    rate: str
    converted: str


class TransferFee(BaseModel):
    amount: str
    currency: str
    destination: str
    fee: str
    total: str


def _rate(code: str) -> Decimal:
    code = code.upper()
    if code not in RATES_PER_EUR:
        raise ToolError(f"Unknown currency {code}. Known: {', '.join(RATES_PER_EUR)}")
    return RATES_PER_EUR[code]


@mcp.tool()
def convert(amount: float, from_currency: str, to_currency: str) -> Conversion:
    """Convert an amount of money between EUR, USD, GBP and CHF at today's reference rate."""
    if amount <= 0:
        raise ToolError("The amount must be greater than zero.")
    rate = _rate(to_currency) / _rate(from_currency)
    converted = (Decimal(str(amount)) * rate).quantize(CENT, rounding=ROUND_HALF_UP)
    return Conversion(
        amount=f"{Decimal(str(amount)):.2f}",
        from_currency=from_currency.upper(),
        to_currency=to_currency.upper(),
        rate=f"{rate:.6f}",
        converted=f"{converted:.2f}",
    )


@mcp.tool()
def transfer_fee(amount: float, currency: str, destination: str) -> TransferFee:
    """Fee for sending money. destination is "eu" (SEPA, free) or "international" (0.5%, at least 5, at most 50)."""
    _rate(currency)
    value = Decimal(str(amount))
    if destination == "eu":
        fee = Decimal("0")
    elif destination == "international":
        fee = min(max(value * Decimal("0.005"), Decimal("5")), Decimal("50"))
    else:
        raise ToolError('destination must be "eu" or "international".')
    fee = fee.quantize(CENT, rounding=ROUND_HALF_UP)
    return TransferFee(
        amount=f"{value:.2f}",
        currency=currency.upper(),
        destination=destination,
        fee=f"{fee:.2f}",
        total=f"{value + fee:.2f}",
    )


@mcp.resource("rates://today")
def rates_today() -> str:
    """Today's reference rates, one line per currency."""
    return "\n".join(f"1 EUR = {rate} {code}" for code, rate in RATES_PER_EUR.items())


@mcp.prompt()
def explain_fee(amount: str, currency: str) -> str:
    """A ready-made question a customer might ask about an international transfer."""
    return f"I want to send {amount} {currency} to a friend in Canada. What will it cost me in total?"


if __name__ == "__main__":
    if os.environ.get("MCP_TRANSPORT") == "http":
        mcp.run(transport="streamable-http", host="0.0.0.0", port=8000, stateless_http=True, json_response=True)
    else:
        mcp.run()
