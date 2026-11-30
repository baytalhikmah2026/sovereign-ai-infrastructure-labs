"""Contracts for every approved tool (Lab 75).

For each tool: what the model may send (arguments) and what the server must give back (output).
The gateway checks both. Arguments that don't fit go back to the model as a correction to make;
output that doesn't fit is withheld. A tool without a contract is never called.
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    # A field the contract doesn't know is an error, never silently ignored
    model_config = ConfigDict(extra="forbid")


AccountId = Annotated[str, Field(pattern=r"^ACC-\d{4}$", description="like ACC-1001")]
CustomerId = Annotated[str, Field(pattern=r"^C-\d{3}$", description="like C-100")]
Currency = Literal["EUR", "USD", "GBP", "CHF"]
Money = Annotated[Decimal, Field(ge=0, decimal_places=2)]


# What the model may send
class GetAccountArgs(Strict):
    account_id: AccountId


class ListAccountsArgs(Strict):
    customer_id: CustomerId


class SearchPoliciesArgs(Strict):
    keyword: str = Field(min_length=2, max_length=40)


class ConvertArgs(Strict):
    amount: Decimal = Field(gt=0, le=1_000_000)
    from_currency: Currency
    to_currency: Currency


class TransferFeeArgs(Strict):
    amount: Decimal = Field(gt=0, le=1_000_000)
    currency: Currency
    destination: Literal["eu", "international"]


class RunJavascriptArgs(Strict):
    code: str = Field(min_length=1, max_length=8000)


# What the servers must give back
class AccountOut(Strict):
    account_id: AccountId
    customer_id: CustomerId
    customer_name: str
    type: Literal["current", "savings"]
    balance: Money
    currency: Currency
    status: Literal["open", "frozen"]


class AccountListOut(Strict):
    customer_id: CustomerId
    accounts: list[AccountOut]


class PolicyHitOut(Strict):
    code: str = Field(pattern=r"^POL-\d+$")
    title: str


class PolicySearchOut(Strict):
    keyword: str
    matches: list[PolicyHitOut]


class ConversionOut(Strict):
    amount: Money
    from_currency: Currency
    to_currency: Currency
    rate: Decimal = Field(gt=0)
    converted: Money


class TransferFeeOut(Strict):
    amount: Money
    currency: Currency
    destination: Literal["eu", "international"]
    fee: Money
    total: Money


class RunResultOut(Strict):
    ok: bool
    output: str = Field(max_length=4000)
    error: str = Field(max_length=4000)


CONTRACTS: dict[str, tuple[type[BaseModel], type[BaseModel]]] = {
    "bankdata__get_account": (GetAccountArgs, AccountOut),
    "bankdata__list_accounts": (ListAccountsArgs, AccountListOut),
    "bankdata__search_policies": (SearchPoliciesArgs, PolicySearchOut),
    "rates__convert": (ConvertArgs, ConversionOut),
    "rates__transfer_fee": (TransferFeeArgs, TransferFeeOut),
    "sandbox__run_javascript": (RunJavascriptArgs, RunResultOut),
}
