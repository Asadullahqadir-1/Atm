"""Keeps the accounts in a file. PINs are stored as salted hashes, never as plain numbers."""
import hashlib
import hmac
import json
import os
import secrets
from dataclasses import asdict
from pathlib import Path

from account import Account, AtmError

MAX_TRIES = 3


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 200_000).hex()


def check_pin(pin: str) -> None:
    if not (len(pin) == 4 and pin.isascii() and pin.isdigit()):
        raise AtmError("The PIN must be 4 digits.")


class Bank:
    def __init__(self, path="accounts.json"):
        self.path = Path(path)
        self.cards = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def open_account(self, name: str, pin: str) -> str:
        """Create an account and return its card number."""
        if not name.strip():
            raise AtmError("Enter a name.")
        check_pin(pin)
        number = f"{secrets.randbelow(10**8):08}"
        while number in self.cards:
            number = f"{secrets.randbelow(10**8):08}"
        salt = secrets.token_hex(16)
        self.cards[number] = {"salt": salt, "pin": hash_pin(pin, salt), "wrong_tries": 0,
                              "account": asdict(Account(name.strip()))}
        self._write()
        return number

    def log_in(self, number: str, pin: str) -> Account:
        card = self.cards.get(number)
        if card is None:
            raise AtmError("Wrong card number or PIN.")
        if card["wrong_tries"] >= MAX_TRIES:
            raise AtmError("This card is blocked after too many wrong PINs.")
        # Written before the check, so closing the program does not give extra tries
        card["wrong_tries"] += 1
        self._write()
        if not hmac.compare_digest(card["pin"], hash_pin(pin, card["salt"])):
            raise AtmError("Wrong card number or PIN.")
        card["wrong_tries"] = 0
        self._write()
        return Account(**card["account"])

    def change_pin(self, number: str, old: str, new: str) -> None:
        """The old PIN is asked for again, in case the customer walked away from the machine."""
        check_pin(new)
        if old == new:
            raise AtmError("Choose a PIN that is different from the old one.")
        self.log_in(number, old)
        salt = secrets.token_hex(16)
        self.cards[number].update(salt=salt, pin=hash_pin(new, salt))
        self._write()

    def owner(self, number: str) -> str:
        """The name to check before sending money."""
        if number not in self.cards:
            raise AtmError("There is no account with that card number.")
        return self.cards[number]["account"]["name"]

    def transfer(self, number: str, account: Account, to: str, amount: int, day: str) -> None:
        self.owner(to)
        if to == number:
            raise AtmError("You cannot send money to your own account.")
        receiver = Account(**self.cards[to]["account"])
        account.send(amount, day)
        receiver.receive(amount, day)
        # Both accounts are saved in one step, so money can never leave one without reaching the other
        self.cards[to]["account"] = asdict(receiver)
        self.save(number, account)

    def save(self, number: str, account: Account) -> None:
        self.cards[number]["account"] = asdict(account)
        self._write()

    def _write(self) -> None:
        # Write a new file first, so a crash halfway cannot destroy the old one
        new = self.path.with_suffix(".tmp")
        new.write_text(json.dumps(self.cards, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(new, self.path)
