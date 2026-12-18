import json
import logging
import os

DATA_FILE = "library.json"
LOG_FILE = "library.log"

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)


# ---------- Custom exceptions ----------
class LibraryError(Exception):
    """Base class for all library errors."""


class BookNotAvailable(LibraryError):
    pass


class LimitExceeded(LibraryError):
    pass


class NotBorrowed(LibraryError):
    pass


# ---------- Book ----------
class Book:
    def __init__(self, title, author, copies):
        self.title = title
        self.author = author
        self.copies = copies


# ---------- Member and StudentMember ----------
class Member:
    kind = "member"   # saved to JSON so load() knows which class to build
    limit = 3

    def __init__(self, name, borrowed=None):
        self.name = name
        self.borrowed = borrowed if borrowed is not None else []

    def fine(self, days):
        # No fine up to 14 days, then Tk 5 per extra day
        late_days = max(0, days - 14)
        return late_days * 5


class StudentMember(Member):
    kind = "student"
    limit = 2

    def fine(self, days):
        return super().fine(days) / 2   # students pay half


# ---------- Library ----------
class Library:
    def __init__(self):
        self.books = {}       # title -> Book
        self.members = {}     # name -> Member
        self.total_fine = 0   # total fines collected so far

    def _warn(self, error):
        """Log the error as a WARNING, then hand it back so it can be raised."""
        logging.warning(f"{type(error).__name__}: {error}")
        return error

    def borrow(self, member, title):
        book = self.books.get(title)
        if book is None or book.copies <= 0:
            raise self._warn(BookNotAvailable(f"{title} is not available in the library right now"))
        if len(member.borrowed) >= member.limit:
            raise self._warn(
                LimitExceeded(f"{member.name} cannot borrow more than {member.limit} books at a time")
            )
        book.copies -= 1
        member.borrowed.append(title)
        logging.info(f"{member.name} borrowed: {title}")

    def return_book(self, member, title, days):
        if title not in member.borrowed:
            raise self._warn(NotBorrowed(f"{member.name} has not borrowed '{title}'"))
        member.borrowed.remove(title)
        self.books[title].copies += 1
        fine = member.fine(days)
        self.total_fine += fine
        logging.info(f"{member.name} returned: {title} (after {days} days, fine Tk {fine:g})")
        return fine

    # ---------- save / load ----------
    def save(self):
        data = {
            "total_fine": self.total_fine,
            "books": [
                {"title": b.title, "author": b.author, "copies": b.copies}
                for b in self.books.values()
            ],
            "members": [
                {"name": m.name, "type": m.kind, "borrowed": m.borrowed}
                for m in self.members.values()
            ],
        }
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def load(self):
        if not os.path.exists(DATA_FILE):
            self._seed()
            return
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
        self.total_fine = data.get("total_fine", 0)
        self.books = {
            b["title"]: Book(b["title"], b["author"], b["copies"]) for b in data["books"]
        }
        self.members = {}
        for m in data["members"]:
            # The saved "type" decides which class to rebuild
            cls = StudentMember if m["type"] == "student" else Member
            self.members[m["name"]] = cls(m["name"], m["borrowed"])

    def _seed(self):
        """Starting data, used when library.json does not exist."""
        for title, author, copies in [
            ("Pather Panchali", "Bibhutibhushan Bandyopadhyay", 2),
            ("Himu", "Humayun Ahmed", 1),
            ("Feluda Samagra", "Satyajit Ray", 1),
        ]:
            self.books[title] = Book(title, author, copies)
        self.members["Karim"] = Member("Karim")
        self.members["Nila"] = StudentMember("Nila")

    # ---------- display helpers ----------
    def show_books(self):
        for b in self.books.values():
            print(f"  {b.title} - {b.author} | copies: {b.copies}")

    def show_members(self):
        for m in self.members.values():
            kind = "student" if m.kind == "student" else "regular"
            books = ", ".join(m.borrowed) if m.borrowed else "none"
            print(f"  {m.name} ({kind}) | limit {m.limit} | holding: {books}")
        print(f"  Total fines collected: Tk {self.total_fine:g}")


# ---------- Menu ----------
MENU = """
===== Neighborhood Library =====
1. Borrow a book
2. Return a book (after how many days)
3. Book status
4. Member status
0. Exit"""


def ask_member(lib):
    name = input("Member name: ").strip()
    member = lib.members.get(name)
    if member is None:
        print("No member found with that name")
    return member


def main():
    lib = Library()
    lib.load()

    while True:
        print(MENU)
        choice = input("Your choice: ").strip()

        if choice == "0":
            print("Goodbye!")
            break

        try:
            if choice == "1":
                member = ask_member(lib)
                if member:
                    title = input("Book title: ").strip()
                    lib.borrow(member, title)
                    print(f"{member.name} borrowed '{title}'")

            elif choice == "2":
                member = ask_member(lib)
                if member:
                    title = input("Book title: ").strip()
                    days = int(input("Returned after how many days: "))
                    fine = lib.return_book(member, title, days)
                    print(f"Book returned. Fine: Tk {fine:g}")

            elif choice == "3":
                lib.show_books()

            elif choice == "4":
                lib.show_members()

            else:
                print("Please choose a number from 0 to 4")
                continue

        except LibraryError as e:        # catches all three custom errors
            print(f"Warning: {e}")
        except ValueError:
            print("Warning: please enter a number for the days (e.g. 20)")

        lib.save()                        # save after every action


if __name__ == "__main__":
    main()