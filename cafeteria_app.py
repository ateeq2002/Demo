import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

# --- Database Setup ---

def create_database():
    """Connects to SQLite database and creates tables if they don't exist."""
    conn = sqlite3.connect('cafeteria.db')
    cursor = conn.cursor()

    # Create Student table (Student_ID is distinct from Order_ID and Item_ID)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Student (
            student_id TEXT PRIMARY KEY,
            student_name TEXT NOT NULL
        )
    ''')

    # Create Staff table (Staff_ID is distinct from Order_ID and Item_ID)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Staff (
            staff_id TEXT PRIMARY KEY,
            staff_name TEXT NOT NULL
        )
    ''')

    # Create Item table (Item_ID is now manually assigned - AUTOINCREMENT REMOVED)
    # Item_ID remains the PRIMARY KEY and must be UNIQUE.
    # It is distinct from Order_ID.
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Item (
            item_id INTEGER PRIMARY KEY, 
            item_name TEXT NOT NULL UNIQUE,
            base_price REAL NOT NULL
        )
    ''')

    # Create Order table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS "Order" ( -- "Order" is a reserved keyword, so quote it
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT,
            staff_id TEXT,
            order_date TEXT,
            total REAL, -- Total cost of items in the order (calculated automatically)
            FOREIGN KEY (student_id) REFERENCES Student(student_id),
            FOREIGN KEY (staff_id) REFERENCES Staff(staff_id)
        )
    ''')

    # Create Order_Item table (Links Order_ID and Item_ID - they are separate foreign keys here)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Order_Item (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT, -- Unique ID for each line item
            order_id INTEGER, -- Foreign Key linking to the Order table
            item_id INTEGER, -- Foreign Key linking to the Item table
            quantity INTEGER NOT NULL,
            price_at_order REAL NOT NULL, -- Price at the time the item was ordered
            FOREIGN KEY (order_id) REFERENCES "Order"(order_id),
            FOREIGN KEY (item_id) REFERENCES Item(item_id)
        )
    ''')

    # Create Payment table (Payment_ID is distinct, linked to Order_ID)
    # Added columns for amount given and change
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Payment (
            payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER, -- Foreign Key linking to the Order table
            payment_mode TEXT,
            amount_given REAL NOT NULL, -- The amount the customer paid
            change_amount REAL NOT NULL, -- The change returned to the customer
            payment_date TEXT,
            transaction_details TEXT,
            FOREIGN KEY (order_id) REFERENCES "Order"(order_id)
        )
    ''')

    conn.commit()
    conn.close()

def delete_all_records():
    """Deletes all rows from all application tables."""
    conn = sqlite3.connect('cafeteria.db')
    cursor = conn.cursor()
    try:
        # Order matters due to foreign key constraints (delete from child tables first)
        cursor.execute("DELETE FROM Payment")
        cursor.execute("DELETE FROM Order_Item")
        cursor.execute("DELETE FROM \"Order\"") # Quote "Order"
        cursor.execute("DELETE FROM Student")
        cursor.execute("DELETE FROM Staff")
        cursor.execute("DELETE FROM Item")
        conn.commit()
        messagebox.showinfo("Success", "All records deleted successfully.")
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"An error occurred while deleting records: {e}")
        conn.rollback()
    finally:
        conn.close()


# --- Database Operations (CRUD - Create, Read, Update, Delete) ---

def execute_query(query, params=()):
    """Helper function to execute SQL queries that don't need lastrowid."""
    conn = sqlite3.connect('cafeteria.db')
    cursor = conn.cursor()
    try:
        cursor.execute(query, params)
        conn.commit()
        return cursor.fetchall()
    except sqlite3.Error as e:
        # Provide more specific error details from the database
        messagebox.showerror("Database Error", f"An error occurred: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()

# Insert functions (add_item modified to accept item_id)
def add_student(student_id, student_name):
    query = "INSERT INTO Student (student_id, student_name) VALUES (?, ?)"
    execute_query(query, (student_id, student_name))

def add_staff(staff_id, staff_name):
    query = "INSERT INTO Staff (staff_id, staff_name) VALUES (?, ?)"
    execute_query(query, (staff_id, staff_name))

# Modified add_item to accept item_id
def add_item(item_id, item_name, base_price):
    """Adds an item with a manually assigned item_id."""
    query = "INSERT INTO Item (item_id, item_name, base_price) VALUES (?, ?, ?)"
    execute_query(query, (item_id, item_name, base_price))

def add_order(student_id, staff_id, total):
    """Adds an order and returns the generated order_id."""
    conn = sqlite3.connect('cafeteria.db')
    cursor = conn.cursor()
    try:
        order_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        query = "INSERT INTO \"Order\" (student_id, staff_id, order_date, total) VALUES (?, ?, ?, ?)"
        cursor.execute(query, (student_id, staff_id, order_date, total))
        order_id = cursor.lastrowid # Get the last inserted row ID here
        conn.commit()
        return order_id # Return the obtained ID
    except sqlite3.Error as e:
        messagebox.showerror("Database Error", f"An error occurred during add_order: {e}")
        conn.rollback()
        return None
    finally:
        conn.close()


def add_order_item(order_id, item_id, quantity, price_at_order):
    query = "INSERT INTO Order_Item (order_id, item_id, quantity, price_at_order) VALUES (?, ?, ?, ?)"
    execute_query(query, (order_id, item_id, quantity, price_at_order))

# Modified add_payment to accept and store amount given and change
def add_payment(order_id, payment_mode, amount_given, change_amount, transaction_details=""):
    payment_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    query = "INSERT INTO Payment (order_id, payment_mode, amount_given, change_amount, payment_date, transaction_details) VALUES (?, ?, ?, ?, ?, ?)"
    execute_query(query, (order_id, payment_mode, amount_given, change_amount, payment_date, transaction_details))

# View functions
def get_students():
    query = "SELECT * FROM Student"
    return execute_query(query)

def get_staff():
    query = "SELECT * FROM Staff"
    return execute_query(query)

def get_items():
    query = "SELECT item_id, item_name, base_price FROM Item" # Select item_id explicitly
    return execute_query(query)

def get_orders():
    query = '''
        SELECT o.order_id, s.student_name, st.staff_name, o.order_date, o.total
        FROM "Order" o
        LEFT JOIN Student s ON o.student_id = s.student_id
        LEFT JOIN Staff st ON o.staff_id = st.staff_id
    '''
    return execute_query(query)

# Moved get_payments definition here to be available when called by get_all_payments
# Modified query to select new columns
def get_payments(order_id=None):
    query = "SELECT payment_id, order_id, payment_mode, amount_given, change_amount, payment_date, transaction_details FROM Payment"
    if order_id:
        query += " WHERE order_id = ?"
        return execute_query(query, (order_id,))
    return execute_query(query)


# Function to get all order items (used for the "show all" view)
def get_all_order_items():
    query = '''
        SELECT oi.order_id, i.item_name, oi.quantity, oi.price_at_order
        FROM Order_Item oi
        JOIN Item i ON oi.item_id = i.item_id
        ORDER BY oi.order_id -- Order by order ID for better readability
    '''
    return execute_query(query)

# Function to get all payments (used for the "show all" view)
# This function now calls the modified get_payments
def get_all_payments():
     return get_payments()


# --- Tkinter GUI ---

class CafeteriaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Cafeteria Order System")

        # Configure basic style
        self.style = ttk.Style()
        # You can choose different themes here, e.g., 'clam', 'alt', 'default', 'classic'
        self.style.theme_use('clam')

        # Configure colors (example colors)
        self.style.configure('TFrame', background='#f0f0f0') # Light gray background for frames
        self.style.configure('TLabel', background='#f0f0f0')
        self.style.configure('TNotebook', background='#cccccc') # Slightly darker for notebook tabs
        self.style.configure('TNotebook.Tab', background='#e0e0e0', padding=[10, 5])
        self.style.map('TNotebook.Tab', background=[('selected', '#ffffff')]) # White background for selected tab

        # Configure Treeview style
        self.style.configure("Treeview",
                             background="#ffffff", # White background for rows
                             foreground="black",
                             rowheight=25, # Height of each row
                             fieldbackground="#e0e0e0") # Light gray background for the treeview field

        # Configure Treeview heading style
        self.style.configure("Treeview.Heading",
                             font=('Arial', 10, 'bold'),
                             background="#cccccc", # Gray background for headings
                             foreground="black",
                             padding=[5, 5])

        # Removed tag_configure calls from here


        # Removed the problematic line that caused TclError for padding on treearea


        # Create database and tables on startup
        create_database()

        # --- Notebook (Tabs) ---
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(pady=10, padx=10, fill="both", expand=True)

        # Create frames for each tab
        self.student_frame = ttk.Frame(self.notebook, padding="10")
        self.staff_frame = ttk.Frame(self.notebook, padding="10")
        self.item_frame = ttk.Frame(self.notebook, padding="10") # Modified for manual item_id input
        self.order_frame = ttk.Frame(self.notebook, padding="10") # Modified for itemized input
        self.view_order_frame = ttk.Frame(self.notebook, padding="10") # Show all details
        self.payment_frame = ttk.Frame(self.notebook, padding="10") # Modified for amount given/change
        self.admin_frame = ttk.Frame(self.notebook, padding="10") # Admin tab


        self.notebook.add(self.student_frame, text='Students')
        self.notebook.add(self.staff_frame, text='Staff')
        self.notebook.add(self.item_frame, text='Items')
        self.notebook.add(self.order_frame, text='Add Order') # Modified tab name
        self.notebook.add(self.view_order_frame, text='View Orders')
        self.notebook.add(self.payment_frame, text='Payments')
        self.notebook.add(self.admin_frame, text='Admin') # Add Admin tab

        # --- Build Tab Contents ---
        self.setup_student_tab()
        self.setup_staff_tab()
        self.setup_item_tab() # Calls the modified setup function
        self.setup_add_order_tab()
        self.setup_view_order_tab()
        self.setup_payment_tab()
        self.setup_admin_tab() # Setup Admin tab

        # Bind notebook tab change event to refresh data in the active tab
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_change)

        # Initialize temporary storage for pending order items
        self.pending_order_items = [] # List to hold items added to the current order


    def on_tab_change(self, event):
        """Refreshes data in the currently selected tab."""
        selected_tab_index = self.notebook.index(self.notebook.select())
        tab_text = self.notebook.tab(selected_tab_index, "text")

        # Check the text of the tab to determine which data to load
        if tab_text == 'Students':
            self.load_students()
        elif tab_text == 'Staff':
            self.load_staff()
        elif tab_text == 'Items':
            self.load_items()
        elif tab_text == 'Add Order':
             # Clear pending order details when navigating to this tab
             self.clear_pending_order_gui()
             pass # No data loading needed
        elif tab_text == 'View Orders':
            self.load_orders() # Loads the main order list
            self.load_all_order_items_gui() # Loads ALL order items
            self.load_all_payments_gui() # Loads ALL payments
        elif tab_text == 'Payments':
            self.load_payments() # Loads payments for the Payments tab
        elif tab_text == 'Admin':
             # No loading needed on this tab
             pass


    def setup_student_tab(self):
        # Labels and Entry fields for Student
        ttk.Label(self.student_frame, text="Student ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.student_id_entry = ttk.Entry(self.student_frame, width=30)
        self.student_id_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.student_frame, text="Student Name:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.student_name_entry = ttk.Entry(self.student_frame, width=30)
        self.student_name_entry.grid(row=1, column=1, padx=5, pady=5)

        # Button to add student
        ttk.Button(self.student_frame, text="Add Student", command=self.add_student_gui).grid(row=2, column=0, columnspan=2, pady=10)

        # Treeview to display students
        self.student_tree = ttk.Treeview(self.student_frame, columns=("ID", "Name"), show="headings")
        self.student_tree.heading("ID", text="Student ID")
        self.student_tree.heading("Name", text="Student Name")
        self.student_tree.grid(row=3, column=0, columnspan=2, pady=10, sticky="nsew")

        # Apply alternating row tags (Moved here)
        self.student_tree.tag_configure('oddrow', background='#f5f5f5')
        self.student_tree.tag_configure('evenrow', background='#ffffff')


        # Configure grid weights for resizing
        self.student_frame.columnconfigure(1, weight=1)
        self.student_frame.rowconfigure(3, weight=1)


    def add_student_gui(self):
        student_id = self.student_id_entry.get()
        student_name = self.student_name_entry.get()
        if student_id and student_name:
            add_student(student_id, student_name)
            messagebox.showinfo("Success", f"Student '{student_name}' added.")
            self.load_students() # Refresh the student list on this tab
            self.student_id_entry.delete(0, tk.END)
            self.student_name_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Input Error", "Please enter both Student ID and Name.")

    def load_students(self):
        for row in self.student_tree.get_children():
            self.student_tree.delete(row)
        students = get_students()
        if students:
            for i, student in enumerate(students):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.student_tree.insert("", tk.END, values=student, tags=(tag,))

    def setup_staff_tab(self):
        # Labels and Entry fields for Staff
        ttk.Label(self.staff_frame, text="Staff ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.staff_id_entry = ttk.Entry(self.staff_frame, width=30)
        self.staff_id_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.staff_frame, text="Staff Name:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.staff_name_entry = ttk.Entry(self.staff_frame, width=30)
        self.staff_name_entry.grid(row=1, column=1, padx=5, pady=5)

        # Button to add staff
        ttk.Button(self.staff_frame, text="Add Staff", command=self.add_staff_gui).grid(row=2, column=0, columnspan=2, pady=10)

        # Treeview to display staff
        self.staff_tree = ttk.Treeview(self.staff_frame, columns=("ID", "Name"), show="headings")
        self.staff_tree.heading("ID", text="Staff ID")
        self.staff_tree.heading("Name", text="Staff Name")
        self.staff_tree.grid(row=3, column=0, columnspan=2, pady=10, sticky="nsew")

        # Apply alternating row tags (Moved here)
        self.staff_tree.tag_configure('oddrow', background='#f5f5f5')
        self.staff_tree.tag_configure('evenrow', background='#ffffff')

        # Configure grid weights for resizing
        self.staff_frame.columnconfigure(1, weight=1)
        self.staff_frame.rowconfigure(3, weight=1)

    def add_staff_gui(self):
        staff_id = self.staff_id_entry.get()
        staff_name = self.staff_name_entry.get()
        if staff_id and staff_name:
            add_staff(staff_id, staff_name)
            messagebox.showinfo("Success", f"Staff '{staff_name}' added.")
            self.load_staff() # Refresh the staff list on this tab
            self.staff_id_entry.delete(0, tk.END)
            self.staff_name_entry.delete(0, tk.END)
        else:
            messagebox.showwarning("Input Error", "Please enter both Staff ID and Name.")

    def load_staff(self):
        for row in self.staff_tree.get_children():
            self.staff_tree.delete(row)
        staff = get_staff()
        if staff:
            for i, s in enumerate(staff):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.staff_tree.insert("", tk.END, values=s, tags=(tag,))

    def setup_item_tab(self):
        # Labels and Entry fields for Item (Added item_id input)
        ttk.Label(self.item_frame, text="Item ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.item_id_entry = ttk.Entry(self.item_frame, width=30)
        self.item_id_entry.grid(row=0, column=1, padx=5, pady=5)
        ttk.Label(self.item_frame, text="Note: Must be unique integer.").grid(row=0, column=2, padx=5, pady=5, sticky="w")


        ttk.Label(self.item_frame, text="Item Name:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.item_name_entry = ttk.Entry(self.item_frame, width=30)
        self.item_name_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(self.item_frame, text="Base Price:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.base_price_entry = ttk.Entry(self.item_frame, width=30)
        self.base_price_entry.grid(row=2, column=1, padx=5, pady=5)

        # Button to add item
        ttk.Button(self.item_frame, text="Add Item", command=self.add_item_gui).grid(row=3, column=0, columnspan=2, pady=10)

        # Treeview to display items
        self.item_tree = ttk.Treeview(self.item_frame, columns=("ID", "Name", "Price"), show="headings")
        self.item_tree.heading("ID", text="Item ID") # Item ID is displayed here as entered
        self.item_tree.heading("Name", text="Item Name")
        self.item_tree.heading("Price", text="Base Price")
        self.item_tree.grid(row=4, column=0, columnspan=3, pady=10, sticky="nsew") # Adjusted columnspan


        # Apply alternating row tags (Moved here)
        self.item_tree.tag_configure('oddrow', background='#f5f5f5')
        self.item_tree.tag_configure('evenrow', background='#ffffff')


        # Configure grid weights for resizing
        self.item_frame.columnconfigure(1, weight=1)
        self.item_frame.rowconfigure(4, weight=1) # Adjusted rowconfigure


    def add_item_gui(self):
        item_id_str = self.item_id_entry.get() # Get item_id from input
        item_name = self.item_name_entry.get()
        base_price_str = self.base_price_entry.get()

        if not item_id_str or not item_name or not base_price_str:
            messagebox.showwarning("Input Error", "Please enter Item ID, Item Name, and Base Price.")
            return

        try:
            item_id = int(item_id_str) # Convert item_id to integer
            if item_id <= 0:
                 messagebox.showwarning("Input Error", "Item ID must be a positive integer.")
                 return

            base_price = float(base_price_str)
            if base_price < 0:
                 messagebox.showwarning("Input Error", "Base Price cannot be negative.")
                 return


            # Call add_item with item_id
            add_item(item_id, item_name, base_price)
            messagebox.showinfo("Success", f"Item '{item_name}' (ID: {item_id}) added.")
            self.load_items() # Refresh the item list on this tab
            self.item_id_entry.delete(0, tk.END) # Clear item_id entry
            self.item_name_entry.delete(0, tk.END)
            self.base_price_entry.delete(0, tk.END)

        except ValueError:
            messagebox.showwarning("Input Error", "Item ID and Base Price must be numbers.")
        except sqlite3.IntegrityError as e:
             # Handle potential unique constraint violation for item_id or item_name
             messagebox.showerror("Database Error", f"Could not add item. It might already exist or ID is not unique: {e}")


    def load_items(self):
        for row in self.item_tree.get_children():
            self.item_tree.delete(row)
        items = get_items()
        if items:
            for i, item in enumerate(items):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                # item[0] is the manually entered item_id, which we display
                self.item_tree.insert("", tk.END, values=item, tags=(tag,))

    def setup_add_order_tab(self):
        # Input fields for Student and Staff IDs
        ttk.Label(self.order_frame, text="Student ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.order_student_id_entry = ttk.Entry(self.order_frame, width=30)
        self.order_student_id_entry.grid(row=0, column=1, padx=5, pady=5, columnspan=2)

        ttk.Label(self.order_frame, text="Staff ID:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.order_staff_id_entry = ttk.Entry(self.order_frame, width=30)
        self.order_staff_id_entry.grid(row=1, column=1, padx=5, pady=5, columnspan=2)

        # Separator
        ttk.Separator(self.order_frame, orient='horizontal').grid(row=2, column=0, columnspan=4, sticky='ew', pady=10) # Adjusted columnspan

        # Input fields for adding individual items
        ttk.Label(self.order_frame, text="Add Item Details:").grid(row=3, column=0, padx=5, pady=5, sticky="w")

        ttk.Label(self.order_frame, text="Item ID:").grid(row=4, column=0, padx=5, pady=5, sticky="w")
        self.pending_item_id_entry = ttk.Entry(self.order_frame, width=15)
        self.pending_item_id_entry.grid(row=4, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(self.order_frame, text="Quantity:").grid(row=4, column=2, padx=5, pady=5, sticky="w")
        self.pending_quantity_entry = ttk.Entry(self.order_frame, width=10)
        self.pending_quantity_entry.grid(row=4, column=3, padx=5, pady=5, sticky="w")

        ttk.Label(self.order_frame, text="Price at Order:").grid(row=5, column=0, padx=5, pady=5, sticky="w")
        self.pending_price_entry = ttk.Entry(self.order_frame, width=15)
        self.pending_price_entry.grid(row=5, column=1, padx=5, pady=5, sticky="w")
        ttk.Label(self.order_frame, text="(Price for ONE item)").grid(row=5, column=2, padx=5, pady=5, sticky="w", columnspan=2) # Adjusted columnspan


        # Button to add item to the pending list
        ttk.Button(self.order_frame, text="Add Item to Order", command=self.add_item_to_pending_order).grid(row=6, column=0, columnspan=4, pady=10)

        # Separator
        ttk.Separator(self.order_frame, orient='horizontal').grid(row=7, column=0, columnspan=4, sticky='ew', pady=10)

        # Treeview to display pending items
        ttk.Label(self.order_frame, text="Pending Items:").grid(row=8, column=0, padx=5, pady=5, sticky="w")
        self.pending_items_tree = ttk.Treeview(self.order_frame, columns=("Item ID", "Quantity", "Price", "Subtotal"), show="headings")
        self.pending_items_tree.heading("Item ID", text="Item ID")
        self.pending_items_tree.heading("Quantity", text="Quantity")
        self.pending_items_tree.heading("Price", text="Price")
        self.pending_items_tree.heading("Subtotal", text="Subtotal")
        self.pending_items_tree.grid(row=9, column=0, columnspan=4, pady=10, sticky="nsew")

        # Apply alternating row tags (Moved here)
        self.pending_items_tree.tag_configure('oddrow', background='#f5f5f5')
        self.pending_items_tree.tag_configure('evenrow', background='#ffffff')


        # Label to display running total
        ttk.Label(self.order_frame, text="Order Total:").grid(row=10, column=0, padx=5, pady=5, sticky="w")
        self.pending_total_label = ttk.Label(self.order_frame, text="0.00", font=('Arial', 12, 'bold'))
        self.pending_total_label.grid(row=10, column=1, padx=5, pady=5, sticky="w", columnspan=3) # Adjusted columnspan


        # Button to finalize and save the order
        ttk.Button(self.order_frame, text="Finalize Order", command=self.finalize_order_gui).grid(row=11, column=0, columnspan=4, pady=20)


        # Configure grid weights
        self.order_frame.columnconfigure(1, weight=1)
        self.order_frame.columnconfigure(3, weight=1) # Ensure column 3 gets weight too
        self.order_frame.rowconfigure(9, weight=1) # Treeview row can expand


    def add_item_to_pending_order(self):
        item_id_str = self.pending_item_id_entry.get()
        quantity_str = self.pending_quantity_entry.get()
        price_str = self.pending_price_entry.get()

        if not item_id_str or not quantity_str or not price_str:
            messagebox.showwarning("Input Error", "Please enter Item ID, Quantity, and Price.")
            return

        try:
            item_id = int(item_id_str)
            quantity = int(quantity_str)
            price_at_order = float(price_str)

            if item_id <= 0 or quantity <= 0 or price_at_order < 0:
                messagebox.showwarning("Input Error", "Item ID and Quantity must be positive integers. Price cannot be negative.")
                return

            # Optional: Check if item_id exists in the Item table
            item_exists = execute_query("SELECT 1 FROM Item WHERE item_id = ?", (item_id,))
            if not item_exists:
                 messagebox.showwarning("Input Error", f"Item ID '{item_id}' does not exist in the Items list. Add the item on the 'Items' tab first.")
                 return


            subtotal = quantity * price_at_order

            # Add item to the temporary list
            self.pending_order_items.append({'item_id': item_id, 'quantity': quantity, 'price_at_order': price_at_order, 'subtotal': subtotal})

            # Update the pending items Treeview
            self.update_pending_items_treeview()

            # Update the running total
            self.update_pending_total()

            # Clear individual item input fields
            self.pending_item_id_entry.delete(0, tk.END)
            self.pending_quantity_entry.delete(0, tk.END)
            self.pending_price_entry.delete(0, tk.END)

        except ValueError:
            messagebox.showwarning("Input Error", "Item ID, Quantity, and Price must be numbers.")


    def update_pending_items_treeview(self):
        # Clear current items in the treeview
        for row in self.pending_items_tree.get_children():
            self.pending_items_tree.delete(row)

        # Insert items from the pending_order_items list
        for i, item in enumerate(self.pending_order_items):
            tag = 'evenrow' if i % 2 == 0 else 'oddrow'
            self.pending_items_tree.insert("", tk.END, values=(item['item_id'], item['quantity'], item['price_at_order'], f"{item['subtotal']:.2f}"), tags=(tag,)) # Format subtotal


    def update_pending_total(self):
        total = sum(item['subtotal'] for item in self.pending_order_items)
        self.pending_total_label.config(text=f"{total:.2f}") # Format total

    def clear_pending_order_gui(self):
         """Clears all pending order inputs and display."""
         self.order_student_id_entry.delete(0, tk.END)
         self.order_staff_id_entry.delete(0, tk.END)
         self.pending_item_id_entry.delete(0, tk.END)
         self.pending_quantity_entry.delete(0, tk.END)
         self.pending_price_entry.delete(0, tk.END)
         self.pending_order_items = [] # Clear the temporary list
         self.update_pending_items_treeview() # Clear the treeview display
         self.update_pending_total() # Reset total to 0.00


    def finalize_order_gui(self):
        student_id = self.order_student_id_entry.get()
        staff_id = self.order_staff_id_entry.get()

        if not student_id or not staff_id or not self.pending_order_items:
            messagebox.showwarning("Input Error", "Please enter Student ID, Staff ID, and add at least one item.")
            return

        # Check if student and staff exist
        student_exists = execute_query("SELECT 1 FROM Student WHERE student_id = ?", (student_id,))
        staff_exists = execute_query("SELECT 1 FROM Staff WHERE staff_id = ?", (staff_id,))

        if not student_exists:
            messagebox.showwarning("Input Error", f"Student ID '{student_id}' does not exist.")
            return
        if not staff_exists:
            messagebox.showwarning("Input Error", f"Staff ID '{staff_id}' does not exist.")
            return

        # Calculate final total from pending items
        final_total = sum(item['subtotal'] for item in self.pending_order_items)

        # Add the main order to the database
        order_id = add_order(student_id, staff_id, final_total)

        if order_id is not None:
            # Add order items to the database
            for item in self.pending_order_items:
                add_order_item(order_id, item['item_id'], item['quantity'], item['price_at_order'])

            messagebox.showinfo("Success", f"Order {order_id} finalized and saved successfully with total {final_total:.2f}.")

            # Clear all pending order data from GUI
            self.clear_pending_order_gui()

            # Refresh view orders tab - need to reload all data
            self.load_orders()
            self.load_all_order_items_gui()
            self.load_all_payments_gui() # Payments won't change, but refreshing doesn't hurt


        else:
             messagebox.showerror("Error", "Failed to finalize order.")


    def setup_view_order_tab(self):
        ttk.Label(self.view_order_frame, text="List of All Orders:").pack(pady=5)

        # Treeview to display orders
        self.order_tree = ttk.Treeview(self.view_order_frame, columns=("ID", "Student", "Staff", "Date", "Total"), show="headings")
        self.order_tree.heading("ID", text="Order ID")
        self.order_tree.heading("Student", text="Student Name")
        self.order_tree.heading("Staff", text="Staff Name")
        self.order_tree.heading("Date", text="Order Date")
        self.order_tree.heading("Total", text="Total Amount")
        self.order_tree.pack(pady=10, fill="both", expand=True)

        # Apply alternating row tags (Moved here)
        self.order_tree.tag_configure('oddrow', background='#f5f5f5')
        self.order_tree.tag_configure('evenrow', background='#ffffff')


        # --- Sections to display ALL Order Items and ALL Payment Details ---
        # These Treeviews will display all items and payments loaded when the tab is opened.
        # The data is loaded upfront, making it "permanently" visible while this tab is active.
        # Note: This can make the UI very long and cluttered with many orders/items/payments.

        ttk.Label(self.view_order_frame, text="All Items in All Orders:").pack(pady=10, anchor="w")
        self.all_order_items_tree = ttk.Treeview(self.view_order_frame, columns=("Order ID", "Item", "Quantity", "Price"), show="headings")
        self.all_order_items_tree.heading("Order ID", text="Order ID")
        self.all_order_items_tree.heading("Item", text="Item Name")
        self.all_order_items_tree.heading("Quantity", text="Quantity")
        self.all_order_items_tree.heading("Price", text="Price at Order")
        self.all_order_items_tree.pack(pady=5, fill="both", expand=True)

        # Apply alternating row tags (Moved here)
        self.all_order_items_tree.tag_configure('oddrow', background='#f5f5f5')
        self.all_order_items_tree.tag_configure('evenrow', background='#ffffff')


        ttk.Label(self.view_order_frame, text="All Payment Details:").pack(pady=10, anchor="w")
        # Updated columns for payment details
        self.all_payments_tree = ttk.Treeview(self.view_order_frame, columns=("Payment ID", "Order ID", "Mode", "Amount Given", "Change", "Date", "Details"), show="headings")
        self.all_payments_tree.heading("Payment ID", text="Payment ID")
        self.all_payments_tree.heading("Order ID", text="Order ID")
        self.all_payments_tree.heading("Mode", text="Mode")
        self.all_payments_tree.heading("Amount Given", text="Amount Given") # Updated heading
        self.all_payments_tree.heading("Change", text="Change") # New heading
        self.all_payments_tree.heading("Date", text="Payment Date")
        self.all_payments_tree.heading("Details", text="Transaction Details")
        self.all_payments_tree.pack(pady=5, fill="both", expand=True)

        # Apply alternating row tags (Moved here)
        self.all_payments_tree.tag_configure('oddrow', background='#f5f5f5')
        self.all_payments_tree.tag_configure('evenrow', background='#ffffff')


    def load_orders(self):
        for row in self.order_tree.get_children():
            self.order_tree.delete(row)
        orders = get_orders()
        if orders:
            for i, order in enumerate(orders):
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                self.order_tree.insert("", tk.END, values=order, tags=(tag,))


    def load_all_order_items_gui(self):
         """Loads and displays ALL order items from the database."""
         for row in self.all_order_items_tree.get_children():
             self.all_order_items_tree.delete(row)
         all_items = get_all_order_items()
         if all_items:
             for i, item in enumerate(all_items):
                 # item[0] is order_id, item[1] is item_name, item[2] is quantity, item[3] is price_at_order
                 tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                 self.all_order_items_tree.insert("", tk.END, values=item, tags=(tag,))


    def load_all_payments_gui(self):
        """Loads and displays ALL payments from the database."""
        for row in self.all_payments_tree.get_children():
            self.all_payments_tree.delete(row)
        all_payments = get_all_payments() # get_payments now returns more columns
        if all_payments:
            for i, payment in enumerate(all_payments):
                 # payment[0] is payment_id, payment[1] is order_id, payment[2] is payment_mode,
                 # payment[3] is amount_given, payment[4] is change_amount, payment[5] is payment_date,
                 # payment[6] is transaction_details
                tag = 'evenrow' if i % 2 == 0 else 'oddrow'
                # Pass all relevant payment columns to the treeview
                self.all_payments_tree.insert("", tk.END, values=(payment[0], payment[1], payment[2], payment[3], payment[4], payment[5], payment[6]), tags=(tag,))


    def setup_payment_tab(self):
        # Labels and Entry fields for Payment
        ttk.Label(self.payment_frame, text="Order ID:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.payment_order_id_entry = ttk.Entry(self.payment_frame, width=30)
        self.payment_order_id_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.payment_frame, text="Payment Mode:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.payment_mode_entry = ttk.Entry(self.payment_frame, width=30)
        self.payment_mode_entry.grid(row=1, column=1, padx=5, pady=5)

        # Added field for Amount Given
        ttk.Label(self.payment_frame, text="Amount Given:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.payment_amount_given_entry = ttk.Entry(self.payment_frame, width=30)
        self.payment_amount_given_entry.grid(row=2, column=1, padx=5, pady=5)

        ttk.Label(self.payment_frame, text="Transaction Details (Optional):").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        self.payment_details_entry = ttk.Entry(self.payment_frame, width=30)
        self.payment_details_entry.grid(row=3, column=1, padx=5, pady=5)

        # Button to add payment
        ttk.Button(self.payment_frame, text="Process Payment", command=self.add_payment_gui).grid(row=4, column=0, columnspan=2, pady=10)

        # Treeview to display payments (Updated columns)
        self.payment_tree = ttk.Treeview(self.payment_frame, columns=("ID", "Order ID", "Mode", "Amount Given", "Change", "Date", "Details"), show="headings")
        self.payment_tree.heading("ID", text="Payment ID")
        self.payment_tree.heading("Order ID", text="Order ID")
        self.payment_tree.heading("Mode", text="Mode")
        self.payment_tree.heading("Amount Given", text="Amount Given") # Updated heading
        self.payment_tree.heading("Change", text="Change") # New heading
        self.payment_tree.heading("Date", text="Payment Date")
        self.payment_tree.heading("Details", text="Transaction Details")
        self.payment_tree.grid(row=5, column=0, columnspan=2, pady=10, sticky="nsew")

        # Apply alternating row tags (Moved here)
        self.payment_tree.tag_configure('oddrow', background='#f5f5f5')
        self.payment_tree.tag_configure('evenrow', background='#ffffff')


        # Configure grid weights for resizing
        self.payment_frame.columnconfigure(1, weight=1)
        self.payment_frame.rowconfigure(5, weight=1)

        # Initial load handled by on_tab_change


    def add_payment_gui(self):
        order_id_str = self.payment_order_id_entry.get()
        payment_mode = self.payment_mode_entry.get()
        amount_given_str = self.payment_amount_given_entry.get() # Get amount given from the new field
        transaction_details = self.payment_details_entry.get()

        if not order_id_str or not payment_mode or not amount_given_str:
            messagebox.showwarning("Input Error", "Please enter Order ID, Payment Mode, and Amount Given.")
            return

        try:
            order_id = int(order_id_str)
            amount_given = float(amount_given_str)

            if amount_given < 0:
                 messagebox.showwarning("Input Error", "Amount Given cannot be negative.")
                 return


            # --- Get Order Total to Calculate Change ---
            order_data = execute_query("SELECT total FROM \"Order\" WHERE order_id = ?", (order_id,))
            if not order_data:
                messagebox.showwarning("Input Error", f"Order ID '{order_id}' does not exist.")
                return

            order_total = order_data[0][0]
            change_amount = amount_given - order_total

            # --- Process Payment ---
            # Call add_payment with amount_given and change_amount
            add_payment(order_id, payment_mode, amount_given, change_amount, transaction_details)

            messagebox.showinfo("Success", f"Payment processed for Order {order_id}.\nAmount Given: {amount_given:.2f}, Change: {change_amount:.2f}")
            self.payment_order_id_entry.delete(0, tk.END)
            self.payment_mode_entry.delete(0, tk.END)
            self.payment_amount_given_entry.delete(0, tk.END) # Clear new entry field
            self.payment_details_entry.delete(0, tk.END)

            self.load_payments() # Refresh the list on the Payments tab
            self.load_all_payments_gui() # Load ALL payments in View Orders tab


        except ValueError:
            messagebox.showwarning("Input Error", "Order ID and Amount Given must be numbers.")

    def setup_admin_tab(self):
        ttk.Label(self.admin_frame, text="Admin Operations:").pack(pady=10)

        # Button to delete all records
        ttk.Button(self.admin_frame, text="Delete ALL Records", command=self.confirm_delete_all).pack(pady=20)

    def confirm_delete_all(self):
        """Asks for confirmation before deleting all records."""
        response = messagebox.askyesno("Confirm Deletion",
                                       "Are you sure you want to delete ALL records from the database?\nThis action cannot be undone.")
        if response:
            delete_all_records()
            # Refresh all relevant Treeviews after deletion by triggering a tab change
            # This will reload data in the current and view orders/payments tabs
            current_tab_index = self.notebook.index(self.notebook.select())
            # Explicitly call load methods for all tabs that display data
            self.load_students()
            self.load_staff()
            self.load_items()
            self.load_orders()
            self.load_all_order_items_gui()
            self.load_all_payments_gui()
            self.load_payments() # Refresh payments tab too
            messagebox.showinfo("Refresh", "All displayed data has been refreshed.")


# --- Main Application ---

if __name__ == "__main__":
    root = tk.Tk()
    app = CafeteriaApp(root)
    root.mainloop()
