"""One bank account. Money is counted in whole rupees, so there are no rounding errors."""
from dataclasses import dataclass, field

NOTE = 500             # the machine only holds 500-rupee notes
DAILY_LIMIT = 50_000
HISTORY = 10           # how many lines a statement shows


class AtmError(Exception):
    """Something the customer should be told, such as a balance that is too low."""


@dataclass
class Account:
    name: str
    balance: int = 0
    history: list[list] = field(default_factory=list)  # [day, amount, balance], newest last
    withdrawn: dict[str, int] = field(default_factory=dict)  # day -> amount taken out that day

    def deposit(self, amount: int, day: str = "") -> None:
        self._check(amount)
        self.balance += amount
        self._record(day, amount)

    def withdraw(self, amount: int, day: str) -> None:
        self._check(amount)
        if amount > self.balance:
            raise AtmError("Your balance is too low.")
        left_today = DAILY_LIMIT - self.withdrawn.get(day, 0)
        if amount > left_today:
            raise AtmError(f"You can withdraw Rs {left_today:,} more today.")
        self.balance -= amount
        self.withdrawn = {day: self.withdrawn.get(day, 0) + amount}
        self._record(day, -amount)

    def send(self, amount: int, day: str) -> None:
        """Money that moves between accounts needs no notes, so any whole amount is fine."""
        if amount <= 0:
            raise AtmError("The amount must be more than zero.")
        if amount > self.balance:
            raise AtmError("Your balance is too low.")
        self.balance -= amount
        self._record(day, -amount)

    def receive(self, amount: int, day: str) -> None:
        self.balance += amount
        self._record(day, amount)

    def _record(self, day: str, amount: int) -> None:
        self.history = [*self.history, [day, amount, self.balance]][-HISTORY:]

    @staticmethod
    def _check(amount: int) -> None:
        if amount <= 0 or amount % NOTE:
            raise AtmError(f"The amount must be a multiple of Rs {NOTE}.")
