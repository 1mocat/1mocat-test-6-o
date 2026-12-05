"""Python implementation of ``src/program.cbl``.

Run this script with ``cobol/`` as the current working directory, as with
the original COBOL program.
"""

from pathlib import Path


ACCOUNT_RECORD_SIZE = 34
BOOK_RECORD_SIZE = 28
TRANSACTION_RECORD_SIZE = 22


def records(path: Path, size: int) -> list[bytearray]:
    """Read a fixed-width sequential file into mutable records."""
    content = path.read_bytes()
    if len(content) % size:
        raise ValueError(f"{path} does not contain complete {size}-byte records")
    return [bytearray(content[offset : offset + size]) for offset in range(0, len(content), size)]


def write_records(path: Path, items: list[bytearray]) -> None:
    path.write_bytes(b"".join(items))


def main() -> None:
    input_path = Path("src/INPUT.DAT")
    raw_input = input_path.read_bytes()
    if not raw_input:
        print("Error: Input file is empty")
        return

    # PIC X fields are read at their declared positions. The checked-in input
    # is a short record, so missing trailing numeric zeroes are treated as
    # COBOL space padding only where the numeric field is expected.
    buyer_id = raw_input[0:4].ljust(4, b" ")
    seller_id = raw_input[4:8].ljust(4, b" ")
    book_id = raw_input[8:12].ljust(4, b" ")
    amount_text = raw_input[12:22].decode("ascii").strip()
    amount = int(amount_text or "0")

    accounts_path = Path("data/ACCOUNTS.DAT")
    books_path = Path("data/BOOKS.DAT")
    transactions_path = Path("data/TRANSACTIONS.DAT")
    accounts = records(accounts_path, ACCOUNT_RECORD_SIZE)
    books = records(books_path, BOOK_RECORD_SIZE)

    buyer_found = any(record[0:4] == buyer_id for record in accounts)
    seller_found = any(record[0:4] == seller_id for record in accounts)
    matching_books = [record for record in books if record[0:4] == book_id]
    book_found = bool(matching_books)
    valid_owner = any(record[24:28] == seller_id for record in matching_books)

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    for record in accounts:
        if record[0:4] == buyer_id:
            balance = int(record[24:34]) - amount
            record[24:34] = f"{balance:010d}".encode("ascii")
        if record[0:4] == seller_id:
            balance = int(record[24:34]) + amount
            record[24:34] = f"{balance:010d}".encode("ascii")
    write_records(accounts_path, accounts)

    for record in books:
        if record[0:4] == book_id:
            record[24:28] = buyer_id
    write_records(books_path, books)

    transaction = bytearray(TRANSACTION_RECORD_SIZE)
    transaction[0:4] = book_id
    transaction[4:14] = f"{amount:010d}".encode("ascii")
    transaction[14:18] = seller_id
    transaction[18:22] = buyer_id
    with transactions_path.open("ab") as output:
        output.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
