# ATM

A small cash machine that runs in the terminal, written in Python. It needs nothing but Python 3.10 or newer.

```
python atm.py
```

Choose "Open an account" first, write down your card number, then insert the card.

```
Welcome, Asma.

1. Balance
2. Deposit
3. Withdraw
4. Change PIN
5. Statement
6. Send money
7. Take card back
Choose: 3
Amount to withdraw: Rs 1500
Please take your cash.
Balance: Rs 3,500
```

## Rules

- Amounts must be a multiple of Rs 500.
- You can withdraw up to Rs 50,000 a day, and never more than your balance.
- You can send any whole amount to another account. You see the owner's name and confirm first.
- Three wrong PINs in a row block the card, even if you restart the program.

## Files

| File | Job |
|---|---|
| `account.py` | The balance and the rules for moving money |
| `bank.py` | Card numbers, PINs and saving to `accounts.json` |
| `atm.py` | The menus |
| `test_atm.py` | The tests. Run them with `pip install pytest` and `pytest`. |

PINs are stored as salted hashes, not as plain numbers. This is a learning project: anyone who can open
`accounts.json` can still change a balance or guess a 4-digit PIN, so do not use it for real money.
