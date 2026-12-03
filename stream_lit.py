import streamlit as st
import json
import random
import string
import pandas as pd

from pathlib import Path
from datetime import datetime


# ---------------- PAGE CONFIGURATION ----------------

st.set_page_config(
    page_title="Library Management System",
    page_icon="📚",
    layout="wide"
)


# ---------------- DATABASE ----------------

database = "library.json"

data = {
    "books": [],
    "members": []
}


# Load existing data or create new JSON file

if Path(database).exists():
    with open(database, "r") as f:
        content = f.read().strip()

        if content:
            data = json.loads(content)

else:
    with open(database, "w") as f:
        json.dump(data, f, indent=4)


# Save data into JSON file

def save_data():
    with open(database, "w") as f:
        json.dump(data, f, indent=4)


# ---------------- GENERATE ID ----------------

def gen_id(prefix="B"):

    random_id = ""

    for i in range(5):
        random_id += random.choice(
            string.ascii_uppercase + string.digits
        )

    return prefix + "-" + random_id


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

.main {
    background-color: #f5f7fb;
}

h1 {
    color: #243b55;
}

h2, h3 {
    color: #243b55;
}

[data-testid="stMetric"] {
    background-color: white;
    padding: 20px;
    border-radius: 12px;
    box-shadow: 0px 2px 8px rgba(0,0,0,0.08);
}

.stButton button {
    border-radius: 8px;
    height: 40px;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

st.sidebar.title("📚 Library System")

st.sidebar.markdown("---")

menu = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Add Book",
        "View Books",
        "Add Member",
        "View Members",
        "Borrow Book",
        "Return Book"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info("Library Management System")


# ==================================================
# DASHBOARD
# ==================================================

if menu == "Dashboard":

    st.title("📚 Library Management Dashboard")

    st.write("Welcome to your Library Management System!")

    st.markdown("---")

    total_books = sum(
        b["total_copies"] for b in data["books"]
    )

    available_books = sum(
        b["available_copies"] for b in data["books"]
    )

    total_members = len(data["members"])

    borrowed_books = total_books - available_books

    # Dashboard Cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Books",
        total_books
    )

    col2.metric(
        "Available Books",
        available_books
    )

    col3.metric(
        "Total Members",
        total_members
    )

    col4.metric(
        "Borrowed Books",
        borrowed_books
    )

    st.markdown("---")

    st.subheader("Recently Added Books")

    if data["books"]:

        recent_books = data["books"][-5:]

        df = pd.DataFrame(recent_books)

        st.dataframe(
            df[["id", "title", "author", "total_copies",
                "available_copies"]],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No books available.")


# ==================================================
# ADD BOOK
# ==================================================

elif menu == "Add Book":

    st.title("📖 Add New Book")

    st.write("Enter the book details below.")

    with st.form("add_book_form"):

        title = st.text_input("Book Title")

        author = st.text_input("Author Name")

        copies = st.number_input(
            "Number of Copies",
            min_value=1,
            step=1
        )

        submit = st.form_submit_button(
            "Add Book",
            use_container_width=True
        )

        if submit:

            if title.strip() and author.strip():

                book = {
                    "id": gen_id("B"),
                    "title": title.strip(),
                    "author": author.strip(),
                    "total_copies": copies,
                    "available_copies": copies,
                    "added_on": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                }

                data["books"].append(book)

                save_data()

                st.success("Book added successfully!")

            else:

                st.error("Please enter book title and author.")


# ==================================================
# VIEW BOOKS
# ==================================================

elif menu == "View Books":

    st.title("📚 All Books")

    if data["books"]:

        df = pd.DataFrame(data["books"])

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        search = st.text_input("Search Book")

        if search:

            result = df[
                df["title"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

            st.write("Search Results")

            st.dataframe(
                result,
                use_container_width=True,
                hide_index=True
            )

    else:

        st.warning("No books found.")


# ==================================================
# ADD MEMBER
# ==================================================

elif menu == "Add Member":

    st.title("👤 Add New Member")

    with st.form("add_member_form"):

        name = st.text_input("Member Name")

        email = st.text_input("Email Address")

        submit = st.form_submit_button(
            "Add Member",
            use_container_width=True
        )

        if submit:

            if name.strip() and email.strip():

                member = {
                    "id": gen_id("M"),
                    "name": name.strip(),
                    "email": email.strip(),
                    "borrowed": []
                }

                data["members"].append(member)

                save_data()

                st.success("Member added successfully!")

            else:

                st.error("Please fill all the details.")


# ==================================================
# VIEW MEMBERS
# ==================================================

elif menu == "View Members":

    st.title("👥 All Members")

    if data["members"]:

        member_list = []

        for m in data["members"]:

            member_list.append({
                "ID": m["id"],
                "Name": m["name"],
                "Email": m["email"],
                "Borrowed Books": len(m["borrowed"])
            })

        df = pd.DataFrame(member_list)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.warning("No members found.")


# ==================================================
# BORROW BOOK
# ==================================================

elif menu == "Borrow Book":

    st.title("📕 Borrow a Book")

    if not data["members"]:

        st.warning("Please add a member first.")

    elif not data["books"]:

        st.warning("No books available in the library.")

    else:

        members = data["members"]

        available = [
            b for b in data["books"]
            if b["available_copies"] > 0
        ]

        if not available:

            st.warning("No available books to borrow.")

        else:

            with st.form("borrow_form"):

                member_id = st.selectbox(
                    "Select Member",
                    [m["id"] for m in members],
                    format_func=lambda x: next(
                        f"{m['name']} ({m['id']})"
                        for m in members if m["id"] == x
                    )
                )

                book_id = st.selectbox(
                    "Select Book",
                    [b["id"] for b in available],
                    format_func=lambda x: next(
                        f"{b['title']} ({b['id']})"
                        for b in available if b["id"] == x
                    )
                )

                submit = st.form_submit_button(
                    "Borrow Book",
                    use_container_width=True
                )

                if submit:

                    member = next(
                        m for m in members
                        if m["id"] == member_id
                    )

                    book = next(
                        b for b in data["books"]
                        if b["id"] == book_id
                    )

                    borrow_entry = {
                        "book_id": book["id"],
                        "title": book["title"],
                        "borrow_on": datetime.now().strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )
                    }

                    member["borrowed"].append(borrow_entry)

                    book["available_copies"] -= 1

                    save_data()

                    st.success(
                        f"Successfully borrowed: {book['title']}"
                    )


# ==================================================
# RETURN BOOK
# ==================================================

elif menu == "Return Book":

    st.title("📗 Return a Book")

    if not data["members"]:

        st.warning("No members registered.")

    else:

        members_with_books = [
            m for m in data["members"]
            if m["borrowed"]
        ]

        if not members_with_books:

            st.info("No borrowed books found.")

        else:

            member_id = st.selectbox(
                "Select Member",
                [m["id"] for m in members_with_books],
                format_func=lambda x: next(
                    f"{m['name']} ({m['id']})"
                    for m in members_with_books
                    if m["id"] == x
                )
            )

            member = next(
                m for m in members_with_books
                if m["id"] == member_id
            )

            borrowed = member["borrowed"]

            selected_index = st.selectbox(
                "Select Book to Return",
                range(len(borrowed)),
                format_func=lambda i: (
                    f"{borrowed[i]['title']} "
                    f"({borrowed[i]['book_id']})"
                )
            )

            if st.button(
                "Return Book",
                use_container_width=True
            ):

                selected = borrowed.pop(selected_index)

                book = next(
                    (
                        b for b in data["books"]
                        if b["id"] == selected["book_id"]
                    ),
                    None
                )

                if book:

                    book["available_copies"] += 1

                    save_data()

                    st.success(
                        f"Successfully returned: {selected['title']}"
                    )

                else:

                    st.error("Book record not found.")


# ---------------- FOOTER ----------------

st.sidebar.markdown("---")

st.sidebar.caption("Library Management System | Python + Streamlit")