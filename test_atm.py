import pytest

import atm
from account import Account, AtmError
from bank import Bank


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


@pytest.fixture
def bank(tmp_path):
    return Bank(tmp_path / "accounts.json")


def test_money_is_still_there_after_a_restart(bank):
    number = bank.open_account("Asma", "4821")
    account = bank.log_in(number, "4821")
    account.deposit(3000)
    bank.save(number, account)
    assert Bank(bank.path).log_in(number, "4821").balance == 3000


def test_pin_is_not_stored(bank):
    number = bank.open_account("Asma", "4821")
    card = bank.cards[number]
    assert "4821" not in (card["pin"], card["salt"]) and len(card["pin"]) == 64


def test_card_is_blocked_after_three_wrong_pins_even_after_a_restart(bank):
    number = bank.open_account("Asma", "4821")
    for _ in range(3):
        with pytest.raises(AtmError, match="Wrong"):
            Bank(bank.path).log_in(number, "0000")
    with pytest.raises(AtmError, match="blocked"):
        Bank(bank.path).log_in(number, "4821")


def test_right_pin_resets_the_count(bank):
    number = bank.open_account("Asma", "4821")
    for _ in range(4):
        with pytest.raises(AtmError, match="Wrong"):
            bank.log_in(number, "0000")
        bank.log_in(number, "4821")


@pytest.mark.parametrize("pin", ["", "123", "12345", "12a4", "١٢٣٤"])
def test_pin_must_be_four_digits(bank, pin):
    with pytest.raises(AtmError, match="4 digits"):
        bank.open_account("Asma", pin)


def test_a_whole_visit(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(atm, "getpass", lambda _: "4821")
    monkeypatch.setattr("bank.secrets.randbelow", lambda _: 42)
    answers = iter(["2", "Asma", "1", "00000042", "2", "5,000", "3", "1500", "3", "abc", "3", "9000", "9", "5", "7", "3"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    atm.main()
    shown = capsys.readouterr().out
    assert "Your card number is 00000042" in shown and "Balance: Rs 3,500" in shown
    assert "in numbers" in shown and "too low" in shown and "-1,500  balance 3,500" in shown and "1 to 7" in shown
    assert Bank().log_in("00000042", "4821").balance == 3500


def test_change_pin(bank):
    number = bank.open_account("Asma", "4821")
    bank.change_pin(number, "4821", "1357")
    assert Bank(bank.path).log_in(number, "1357").name == "Asma"
    for old, new, message in (("4821", "2468", "Wrong"), ("1357", "1357", "different"), ("1357", "12", "4 digits")):
        with pytest.raises(AtmError, match=message):
            bank.change_pin(number, old, new)
    assert bank.log_in(number, "1357")


def test_guessing_the_old_pin_blocks_the_card(bank):
    number = bank.open_account("Asma", "4821")
    for _ in range(3):
        with pytest.raises(AtmError, match="Wrong"):
            bank.change_pin(number, "0000", "1357")
    with pytest.raises(AtmError, match="blocked"):
        bank.change_pin(number, "4821", "1357")


def test_statement_keeps_the_last_ten_changes(bank):
    account = Account("Asma")
    for n in range(1, 13):
        account.deposit(500 * n, f"day {n}")
    with pytest.raises(AtmError):
        account.withdraw(1_000_000, "day 13")
    assert len(account.history) == 10 and account.history[-1] == ["day 12", 6000, account.balance]


def test_accounts_saved_before_statements_still_open(bank):
    number = bank.open_account("Asma", "4821")
    del bank.cards[number]["account"]["history"]
    assert bank.log_in(number, "4821").history == []


def test_money_moves_from_one_account_to_the_other(bank):
    asma, bilal = bank.open_account("Asma", "4821"), bank.open_account("Bilal", "1357")
    account = bank.log_in(asma, "4821")
    account.deposit(1000, "day 1")
    bank.transfer(asma, account, bilal, 750, "day 2")  # 750 is fine, because no notes are needed
    saved = Bank(bank.path)
    assert (saved.log_in(asma, "4821").balance, saved.log_in(bilal, "1357").balance) == (250, 750)
    assert saved.log_in(bilal, "1357").history == [["day 2", 750, 750]]


@pytest.mark.parametrize("amount", [0, -100, 1001])
def test_a_refused_transfer_changes_nothing(bank, amount):
    asma, bilal = bank.open_account("Asma", "4821"), bank.open_account("Bilal", "1357")
    account = bank.log_in(asma, "4821")
    account.deposit(1000, "day 1")
    with pytest.raises(AtmError):
        bank.transfer(asma, account, bilal, amount, "day 2")
    for to in (asma, "no such card"):
        with pytest.raises(AtmError):
            bank.transfer(asma, account, to, 100, "day 2")
    assert account.balance == 1000 and bank.log_in(bilal, "1357").balance == 0


def test_sending_from_the_menu_asks_first(bank, monkeypatch, capsys):
    asma, bilal = bank.open_account("Asma", "4821"), bank.open_account("Bilal", "1357")
    account = bank.log_in(asma, "4821")
    account.deposit(1000, "day 1")
    answers = iter(["6", bilal, "300", "no", "6", bilal, "300", "yes", "7"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    atm.use_card(bank, asma, account)
    shown = capsys.readouterr().out
    assert "Nothing was sent." in shown and "Balance: Rs 700" in shown
    assert bank.log_in(bilal, "1357").balance == 300
