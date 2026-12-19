import sqlite3


def create_database(db_path: str = "company.db") -> None:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
        DROP TABLE IF EXISTS sales;
        DROP TABLE IF EXISTS employees;
        DROP TABLE IF EXISTS departments;

        CREATE TABLE departments (
            dept_id INTEGER PRIMARY KEY,
            dept_name TEXT NOT NULL,
            budget REAL NOT NULL
        );

        CREATE TABLE employees (
            emp_id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            salary REAL NOT NULL,
            hire_date TEXT NOT NULL,
            dept_id INTEGER,
            FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
        );

        CREATE TABLE sales (
            sale_id INTEGER PRIMARY KEY,
            emp_id INTEGER,
            product TEXT NOT NULL,
            region TEXT NOT NULL,
            amount REAL NOT NULL,
            sale_date TEXT NOT NULL,
            FOREIGN KEY (emp_id) REFERENCES employees(emp_id)
        );
    """)

    departments = [
        (1, "Engineering", 500000),
        (2, "Sales", 300000),
        (3, "Marketing", 200000),
        (4, "HR", 150000),
    ]
    cursor.executemany("INSERT INTO departments VALUES (?, ?, ?)", departments)

    employees = [
        (101, "Aarav Sharma", "Senior Engineer", 120000, "2022-03-15", 1),
        (102, "Priya Patel", "ML Engineer", 135000, "2023-01-10", 1),
        (103, "Rohan Verma", "Account Executive", 85000, "2022-07-01", 2),
        (104, "Sneha Nair", "Sales Lead", 98000, "2021-11-20", 2),
        (105, "Kabir Mehta", "Growth Marketer", 75000, "2023-06-05", 3),
        (106, "Ananya Iyer", "HR Manager", 80000, "2020-09-12", 4),
    ]
    cursor.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?)", employees)

    sales = [
        (1, 103, "Cloud Suite", "North", 45000, "2025-01-12"),
        (2, 104, "Enterprise AI", "South", 82000, "2025-01-25"),
        (3, 103, "Analytics Pro", "West", 31000, "2025-02-14"),
        (4, 104, "Cloud Suite", "North", 64000, "2025-02-28"),
        (5, 103, "Enterprise AI", "East", 52000, "2025-03-10"),
        (6, 104, "Analytics Pro", "South", 47000, "2025-03-22"),
    ]
    cursor.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?, ?)", sales)

    conn.commit()
    conn.close()
    print(f"Database '{db_path}' created successfully!")


if __name__ == "__main__":
    create_database()