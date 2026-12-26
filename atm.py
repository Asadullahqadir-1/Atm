"""A small ATM for the terminal. Run: python atm.py"""
from datetime import date
from getpass import getpass

from account import AtmError
from bank import Bank


def ask_amount(question: str) -> int:
    try:
        return int(input(question).replace(",", ""))
    except ValueError:
        raise AtmError("Enter the amount in numbers, such as 1500.") from None


def use_card(bank: Bank, number: str, account) -> None:
    print(f"\nWelcome, {account.name}.")
    while True:
        print("\n1. Balance\n2. Deposit\n3. Withdraw\n4. Change PIN\n5. Statement\n6. Send money\n7. Take card back")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                pass
            elif choice == "2":
                account.deposit(ask_amount("Amount to deposit: Rs "), date.today().isoformat())
                bank.save(number, account)
            elif choice == "3":
                account.withdraw(ask_amount("Amount to withdraw: Rs "), date.today().isoformat())
                bank.save(number, account)
                print("Please take your cash.")
            elif choice == "4":
                old = getpass("Old PIN: ")
                new = getpass("New PIN: ")
                if getpass("New PIN again: ") != new:
                    raise AtmError("The two new PINs are not the same.")
                bank.change_pin(number, old, new)
                print("Your PIN was changed.")
                continue
            elif choice == "5":
                for day, amount, balance in account.history:
                    print(f"{day:10}  {amount:+10,}  balance {balance:,}")
                if not account.history:
                    print("Nothing yet.")
                continue
            elif choice == "6":
                to = input("Card number to send to: ").strip()
                name = bank.owner(to)
                amount = ask_amount("Amount to send: Rs ")
                if input(f"Send Rs {amount:,} to {name}? Type yes: ").strip().lower() != "yes":
                    print("Nothing was sent.")
                    continue
                bank.transfer(number, account, to, amount, date.today().isoformat())
                print("Sent.")
            elif choice == "7":
                return
            else:
                raise AtmError("Choose a number from 1 to 7.")
            print(f"Balance: Rs {account.balance:,}")
        except AtmError as e:
            print(e)


def main() -> None:
    bank = Bank()
    while True:
        print("\n1. Insert card\n2. Open an account\n3. Exit")
        choice = input("Choose: ").strip()
        try:
            if choice == "1":
                number = input("Card number: ").strip()
                use_card(bank, number, bank.log_in(number, getpass("PIN (hidden while you type): ")))
            elif choice == "2":
                name = input("Your name: ")
                number = bank.open_account(name, getpass("Choose a 4-digit PIN (hidden while you type): "))
                print(f"Your card number is {number}. Write it down.")
            elif choice == "3":
                return
            else:
                raise AtmError("Choose a number from 1 to 3.")
        except AtmError as e:
            print(e)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
