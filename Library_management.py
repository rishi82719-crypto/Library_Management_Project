import json
import random
import string 
from pathlib import Path
from datetime import datetime

"""The above portion is called as libraries that we use in this project."""

class Library:
    database = "library.json"
    data = {"books" : [] , "members" : []}

    # Load existing data to json or create your json if data is not existed.
    if Path(database).exists():
        with open(database,"r") as f:
            content = f.read().strip()   # .strip() - spaces remove ho jayenge.
            if content:
                data = json.loads(content)   # Here storing data to .json file
    else:
        with open(database,"w") as f:
            json.dump(data,f,indent=4)

    
    

    def gen_id(Prefix = "B"):  # Creating random_id, so here (import string, import random) libraries are used.
        random_id = ""
        for i in range(5):
            random_id += random.choice(string.ascii_uppercase + string.digits)   

        return Prefix + "-" + random_id

    @classmethod   # I don't want ki koi isse bahar(main function) se use kare.
    def save_data(cls):  # This is for saving data to json file.
        with open(cls.database,"w") as f:
            json.dump(cls.data,f,indent=4,default=str)


    def add_book(self):
        title = input("Enter book title: ")
        author = input("Enter the book author: ")
        copies = int(input("How many copies: "))

        book = {
            "id" : Library.gen_id(),
            "title" : title,
            "author" : author,
            "total_copies" : copies,
            "available_copies" : copies,
            "added_on" : datetime.now().strftime("%Y-%m-%d %H:%M:%S")    # Here using datetime wali libraries which added local date automatically.
        }

        Library.data["books"].append(book)  # Here a data of a book is created that you store in a dictionary data = {}
        Library.save_data()                 # For save data into json file.
        print("Book added Successfully")


    def list_books(self):
        if not Library.data["books"]:   # If no book found.
            print("Sorry no books found")
            return  # If no book found, then no need to read code so return.
        for b in Library.data["books"]: #data - dictionary, data["books"] - List, b traversing inside list(data["books"]) is also a dictionary.
            print(f"{b['id']:12} {b['title'][:24]:25} {b['author'][:19]:20} {b['total_copies']}/{b['available_copies']:>3}")  # Lenght of author and book name and total spaces.

        print()


    def add_member(self):  # Same as add_book
        name = input("Enter the name: ")
        email = input("Please enter your email: ")

        member = {
            "id" : Library.gen_id("M"),
            "name" : name,
            "email" : email,
            "borrowed" : []
        }

        Library.data['members'].append(member)
        Library.save_data()
        print("Member added successfully.")


    def list_member(self):    # Same as list_book
        if not Library.data["members"]:
            print("Oops! member not exist.")
            return
        for m in Library.data['members']:
            print(f"{m['id']:20} {m['name'][:20]:20} {m['email'][:30]:20} {m['borrowed']}")

        print()


    def borrow(self):
        member_id = input("Enter the member ID: ").strip()  # .strip() - spaces remove ho jayenge.
        members = [m for m in Library.data['members'] if m['id'] == member_id]
        if not members:
            print("no such ID exists.")
            return
        member = members[0]

        book_id = input("Enter the book ID: ").strip()
        books = [b for b in Library.data['books'] if b['id'] == book_id]
        if not books:
            print("no such ID exists.")
            return
        book = books[0]

        if book['available_copies'] <= 0:
            print("Sorry! no book exist.")
            return

        borrow_entry = {
            "book_id" : book['id'],
            "title" : book['title'],
            "borrow_on" : datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        member['borrowed'].append(borrow_entry)
        book['available_copies'] -= 1
        Library.save_data()
        print("Borrowed successfully.")


    def return_book(self):
        member_id = input("Enter the member ID: ").strip()  # .strip() - spaces remove ho jayenge.
        members = [m for m in Library.data['members'] if m['id'] == member_id]
        if not members:
            print("no such ID exists.")
            return
        member = members[0]

        if not member['borrowed']:  # if no any book borrowed.
            print("No any book borrowed.")
            return

        print("Borrowed Books")
        for i, b in enumerate(member['borrowed'], start=1):
            print(f"{i}. {b['title']} ({b['book_id']})")
            
        try:
            choice = int(input("Enter number to return: "))
            selected = member['borrowed'].pop(choice-1)  # (choice-1) -> Because list start from 0 index.
        except Exception as err:
            print("Invalid value")

        books = [bk for bk in Library.data['books'] if bk['id'] == selected['book_id']]
        if books:
            books[0]['available_copies'] += 1

        Library.save_data()
        


hello = Library()   # hello is an object that call all function define inside the class.

while(True):
    print("="*50)
    print("Library Management System")
    print("="*50)
    print("1. Add Book")
    print("2. List Books")
    print("3. Add Members")
    print("4. list members")
    print("5. Borrow Book")
    print("6. Return Book")
    print("0. Exit the portal")
    print("-"*50)

    choice = input("What task you want to do: ")

    if choice == "1":
        hello.add_book()

    if choice == "2":
        hello.list_books()

    if choice == "3":
        hello.add_member()

    if choice == "4":
        hello.list_member()

    if choice == "5":
        hello.borrow()

    if choice == "6":
        hello.return_book()

    if choice == "0":
        exit(0)

