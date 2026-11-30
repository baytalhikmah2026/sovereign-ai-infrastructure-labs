"""Meridian Bank's account and policy data as an MCP server (Lab 72).

The model never writes SQL. It can only call these tools, and every tool runs one fixed,
parameterised query on a read-only connection.

Tools:     get_account, list_accounts, search_policies
Resource:  policy://{code}
"""

import os
import sqlite3

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from pydantic import BaseModel

DB_PATH = os.environ.get("BANK_DB", "/data/bank.db")

mcp = MCPServer(
    "meridian-bankdata",
    instructions="Read-only access to Meridian Bank's demo accounts and policies.",
)


class Account(BaseModel):
    account_id: str
    customer_id: str
    customer_name: str
    type: str
    balance: str
    currency: str
    status: str


class AccountList(BaseModel):
    customer_id: str
    accounts: list[Account]


class PolicyHit(BaseModel):
    code: str
    title: str


class PolicySearch(BaseModel):
    keyword: str
    matches: list[PolicyHit]


def _query(sql: str, params: tuple) -> list[sqlite3.Row]:
    # mode=ro: the connection itself can't change anything, whatever the query says
    with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        return db.execute(sql, params).fetchall()


ACCOUNT_SQL = (
    "SELECT a.id, a.customer_id, c.name, a.type, a.balance, a.currency, a.status "
    "FROM accounts a JOIN customers c ON c.id = a.customer_id"
)


def _account(row: sqlite3.Row) -> Account:
    return Account(
        account_id=row["id"],
        customer_id=row["customer_id"],
        customer_name=row["name"],
        type=row["type"],
        balance=row["balance"],
        currency=row["currency"],
        status=row["status"],
    )


@mcp.tool()
def get_account(account_id: str) -> Account:
    """Look up one account by its ID, for example "ACC-1001". Returns owner, type, balance, currency and status."""
    rows = _query(ACCOUNT_SQL + " WHERE a.id = ?", (account_id.strip().upper(),))
    if not rows:
        raise ToolError(f"No account {account_id}. Account IDs look like ACC-1001.")
    return _account(rows[0])


@mcp.tool()
def list_accounts(customer_id: str) -> AccountList:
    """List all accounts of one customer by customer ID, for example "C-100"."""
    customer_id = customer_id.strip().upper()
    rows = _query(ACCOUNT_SQL + " WHERE a.customer_id = ? ORDER BY a.id", (customer_id,))
    if not rows:
        raise ToolError(f"No accounts for customer {customer_id}. Customer IDs look like C-100.")
    return AccountList(customer_id=customer_id, accounts=[_account(r) for r in rows])


@mcp.tool()
def search_policies(keyword: str) -> PolicySearch:
    """Find bank policies whose title or text mentions a keyword, for example "frozen" or "transfer"."""
    pattern = f"%{keyword.strip().lower()}%"
    rows = _query(
        "SELECT code, title FROM policies WHERE lower(title) LIKE ? OR lower(text) LIKE ? ORDER BY code",
        (pattern, pattern),
    )
    return PolicySearch(keyword=keyword, matches=[PolicyHit(code=r["code"], title=r["title"]) for r in rows])


@mcp.resource("policy://{code}")
def policy(code: str) -> str:
    """The full text of one bank policy, for example policy://POL-7."""
    rows = _query("SELECT code, title, text FROM policies WHERE code = ?", (code.upper(),))
    if not rows:
        raise ResourceError(f"No policy {code}.")
    return f"{rows[0]['code']} {rows[0]['title']}: {rows[0]['text']}"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000, stateless_http=True, json_response=True)
