import pytest

from account import Account, AtmError


def test_deposit_and_withdraw():
    account = Account("Asma", 1000)
    account.deposit(2000)
    account.withdraw(1500, "2027-01-01")
    assert account.balance == 1500


@pytest.mark.parametrize("amount", [0, -500, 250, 750])
def test_only_whole_notes(amount):
    account = Account("Asma", 5000)
    with pytest.raises(AtmError, match="multiple"):
        account.withdraw(amount, "2027-01-01")
    with pytest.raises(AtmError, match="multiple"):
        account.deposit(amount)
    assert account.balance == 5000


def test_cannot_take_more_than_the_balance():
    account = Account("Asma", 1000)
    with pytest.raises(AtmError, match="too low"):
        account.withdraw(1500, "2027-01-01")
    assert account.balance == 1000


def test_daily_limit_starts_again_the_next_day():
    account = Account("Asma", 200_000)
    account.withdraw(49_500, "2027-01-01")
    with pytest.raises(AtmError, match="Rs 500 more"):
        account.withdraw(1000, "2027-01-01")
    account.withdraw(1000, "2027-01-02")
    assert account.balance == 149_500
