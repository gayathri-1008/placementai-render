"""Curated offline seed learning modules for common placement skills (Levels 1-3)."""


def _q(
    q_type,
    question,
    correct_answer,
    explanation,
    hint,
    topic,
    difficulty="basics",
    options=None,
    code_snippet="",
    example="",
):
    return {
        "type": q_type,
        "question": question,
        "code_snippet": code_snippet,
        "options": options or [],
        "correct_answer": correct_answer,
        "explanation": explanation,
        "example": example,
        "hint": hint,
        "difficulty": difficulty,
        "topic": topic,
    }


def _lvl(title, explanation, example, takeaways, questions):
    return {
        "learn_content": {
            "title": title,
            "explanation": explanation,
            "example": example,
            "key_takeaways": takeaways,
        },
        "questions": questions,
    }


SEED_MODULES = {
    "python": {
        1: _lvl(
            "Python Basics: Variables, Types & Control Flow",
            "Python is an interpreted, dynamically typed language. Variables hold references to objects such as int, float, str, list (mutable), tuple (immutable), dict (key-value pairs), and set (unique items). Indentation defines code blocks instead of braces.",
            "nums = [10, 20, 30]\nnums.append(40)\nprint(len(nums), nums[-1])  # 4 40",
            [
                "Lists are mutable ([]) while tuples are immutable (()).",
                "Dictionaries map unique keys to values in O(1) average time.",
                "Indentation (4 spaces) defines block scope in Python.",
            ],
            [
                _q("mcq", "Which Python collection is immutable after creation?", "tuple", "Tuples cannot be modified in place after creation, unlike lists, sets, or dicts.", "Think of parentheses () vs square brackets [].", "Data Types", "basics", ["list", "tuple", "dict", "set"]),
                _q("mcq", "What is the output type of 7 / 2 in Python 3?", "float", "Single slash / performs true division in Python 3 and always returns a float (3.5). Use // for floor division.", "True division vs floor division.", "Operators", "basics", ["int", "float", "str", "bool"]),
                _q("predict_output", "What does this Python snippet print?", "b c", "Slicing [1:3] starts at index 1 ('b') and stops before index 3 ('d').", "End index in Python slicing is exclusive.", "List Slicing", "basics", code_snippet="items = ['a', 'b', 'c', 'd']\nprint(' '.join(items[1:3]))"),
                _q("short_answer", "What is the difference between == and is in Python?", "== compares values (equality), whereas is compares object identity (memory address).", "== checks if two objects have equal content; is checks whether both names point to the exact same object in memory.", "Compare value equality vs identity.", "Equality vs Identity", "basics", example="a = [1, 2]; b = [1, 2]; a == b  # True, a is b  # False"),
                _q("write_code", "Write a Python function sum_even(nums) that returns the sum of all even numbers in a list.", "def sum_even(nums):\n    return sum(n for n in nums if n % 2 == 0)", "Using a generator expression with sum() and n % 2 == 0 filters even numbers cleanly in one pass.", "Check evenness using modulo operator % 2 == 0.", "Loops & Functions", "basics"),
            ],
        ),
        2: _lvl(
            "Python Intermediate: Comprehensions, Generators & Exceptions",
            "Intermediate Python relies on list/dict comprehensions for concise transformations, generators (yield) for lazy memory-efficient iteration, and try/except/finally blocks for safe error handling.",
            "def squares(n):\n    for i in range(n):\n        yield i * i\nprint(list(squares(4)))  # [0, 1, 4, 9]",
            [
                "Generators produce items lazily with yield instead of storing everything in memory.",
                "List comprehensions are faster and cleaner than manual append loops.",
                "Mutable default arguments in functions persist across calls — use None instead.",
            ],
            [
                _q("mcq", "Which keyword turns a Python function into a generator?", "yield", "A function containing yield returns a generator iterator that pauses and resumes state between values.", "It produces one value at a time without returning permanently.", "Generators", "intermediate", ["return", "yield", "async", "lambda"]),
                _q("predict_output", "What will this code print?", "[1] [1, 2]", "Default mutable arguments are evaluated once at function definition time, so the same list is reused across calls.", "Mutable default arguments are shared across calls!", "Function Arguments", "intermediate", code_snippet="def add_item(x, bucket=[]):\n    bucket.append(x)\n    return bucket\n\nprint(add_item(1), add_item(2))"),
                _q("mcq", "Which block in try/except always executes whether an exception occurred or not?", "finally", "The finally block is guaranteed to run for cleanup tasks such as closing files or connections.", "Think about resource cleanup.", "Exception Handling", "intermediate", ["else", "catch", "finally", "raise"]),
                _q("short_answer", "Why prefer a generator expression over a list comprehension for huge datasets?", "Generators compute values lazily one at a time, using O(1) memory instead of storing the entire list in RAM.", "When processing millions of rows, lazy evaluation avoids memory spikes.", "Think about memory usage.", "Memory Efficiency", "intermediate"),
                _q("write_code", "Write a Python function word_freq(words) that returns a dict mapping each lowercase word to its count.", "def word_freq(words):\n    counts = {}\n    for w in words:\n        key = w.lower()\n        counts[key] = counts.get(key, 0) + 1\n    return counts", "dict.get(key, 0) safely initializes missing keys while accumulating frequencies in O(n) time.", "Use dict.get(key, 0) + 1 inside a loop.", "Dictionaries", "intermediate"),
            ],
        ),
        3: _lvl(
            "Python Interview Level: Decorators, GIL & Complexity",
            "Placement interviews test how Python works under the hood: decorators wrap functions cleanly, dict/set lookups average O(1) via hashing, shallow vs deep copy affects nested structures, and the GIL limits CPU-bound threads.",
            "def log_call(fn):\n    def wrapper(*args, **kwargs):\n        print('Calling', fn.__name__)\n        return fn(*args, **kwargs)\n    return wrapper",
            [
                "A decorator is a higher-order function taking a function and returning a wrapped function.",
                "Use multiprocessing (not threading) for CPU-bound tasks in CPython due to the GIL.",
                "Membership testing (x in s) is O(1) for sets/dicts vs O(n) for lists.",
            ],
            [
                _q("mcq", "What is the average time complexity of checking `x in my_set` in Python?", "O(1)", "Python sets use hash tables, giving O(1) average lookup time compared to O(n) for lists.", "Sets are backed by hash tables.", "Time Complexity", "company_level", ["O(1)", "O(log n)", "O(n)", "O(n log n)"]),
                _q("predict_output", "What does this nested copy example print?", "[[99, 2], [3, 4]]", "copy.copy() performs a shallow copy, so inner list objects are still shared between a and b.", "Shallow copy duplicates only the outer list.", "Shallow vs Deep Copy", "company_level", code_snippet="import copy\na = [[1, 2], [3, 4]]\nb = copy.copy(a)\nb[0][0] = 99\nprint(a)"),
                _q("short_answer", "What is the Global Interpreter Lock (GIL) in CPython and how do you bypass it for CPU-heavy work?", "The GIL allows only one thread to execute Python bytecode at a time; use multiprocessing or C extensions for CPU-bound parallelism.", "Threads still help I/O-bound work because the GIL is released during I/O waits.", "Mention one thread at a time and multiprocessing.", "Concurrency & GIL", "company_level"),
                _q("mcq", "Which dunder method makes a Python class instance callable like a function?", "__call__", "Implementing __call__ lets an instance be invoked using obj(arg) syntax.", "Think of calling an object like a function.", "Data Model", "company_level", ["__init__", "__repr__", "__call__", "__enter__"]),
                _q("write_code", "Write a Python function first_non_repeating(s) returning the first character in string s with count 1, or None.", "def first_non_repeating(s):\n    freq = {}\n    for ch in s:\n        freq[ch] = freq.get(ch, 0) + 1\n    for ch in s:\n        if freq[ch] == 1:\n            return ch\n    return None", "Two passes with a frequency dict preserve character order and solve the problem in O(n) time.", "Count frequencies first, then scan s again from left to right.", "Interview Coding", "company_level"),
            ],
        ),
    },
    "oops": {
        1: _lvl(
            "OOPs Basics: Classes, Objects & Four Pillars",
            "Object-Oriented Programming models software around objects (instances) created from classes (blueprints). Its four pillars are Encapsulation (bundling data + methods), Abstraction (hiding complexity), Inheritance (reusing parent behavior), and Polymorphism (same interface, different forms).",
            "class Car:\n    def __init__(self, brand):\n        self.brand = brand\n    def drive(self):\n        return f'{self.brand} is moving'",
            [
                "A class is a blueprint; an object is a concrete instance.",
                "Encapsulation protects internal state via controlled methods.",
                "Inheritance lets a child class extend or customize a parent class.",
            ],
            [
                _q("mcq", "Which OOP pillar focuses on hiding internal implementation details and exposing only essential features?", "Abstraction", "Abstraction exposes what an object does while hiding how it is implemented internally.", "Think of driving a car without knowing engine internals.", "Four Pillars", "basics", ["Inheritance", "Abstraction", "Association", "Composition"]),
                _q("mcq", "What is a constructor used for in OOP?", "Initializing a newly created object's state", "Constructors (like __init__ in Python or ClassName() in Java) set initial attributes when an object is instantiated.", "Runs automatically when creating an object.", "Constructors", "basics", ["Deleting unused objects", "Initializing a newly created object's state", "Compiling source code", "Creating global variables"]),
                _q("predict_output", "What does this Python class snippet print?", "Woof!", "Dog inherits from Animal and overrides the speak() method (polymorphism).", "Check which class defines speak() on the Dog instance.", "Inheritance", "basics", code_snippet="class Animal:\n    def speak(self): return '...'\nclass Dog(Animal):\n    def speak(self): return 'Woof!'\nprint(Dog().speak())"),
                _q("short_answer", "Explain Encapsulation with a real-world example.", "Encapsulation bundles data and methods together and restricts direct access to internal state, like a BankAccount keeping balance private and updating it only through deposit/withdraw.", "Keeping attributes private/protected prevents invalid states like a negative balance.", "Mention bundling data with methods and restricting direct access.", "Encapsulation", "basics"),
                _q("write_code", "Write a Python class BankAccount with an initial balance (default 0) and a deposit(amount) method that adds positive amounts.", "class BankAccount:\n    def __init__(self, balance=0):\n        self.balance = balance\n    def deposit(self, amount):\n        if amount > 0:\n            self.balance += amount\n        return self.balance", "Storing balance as an attribute and validating amount inside deposit() demonstrates basic encapsulation.", "Define __init__(self, balance=0) and deposit(self, amount).", "Classes & Methods", "basics"),
            ],
        ),
        2: _lvl(
            "OOPs Intermediate: Overriding, Abstract Classes & Composition",
            "Intermediate OOP distinguishes method overriding (runtime polymorphism in subclasses) from overloading, uses abstract base classes (ABC) to enforce contracts, and favors composition ('has-a') over deep inheritance ('is-a') when building flexible systems.",
            "from abc import ABC, abstractmethod\nclass Shape(ABC):\n    @abstractmethod\n    def area(self): pass",
            [
                "Method overriding replaces a parent method in a subclass; super() calls the parent version.",
                "Abstract classes cannot be instantiated directly until abstract methods are implemented.",
                "Composition ('has-a') reduces tight coupling compared to deep inheritance.",
            ],
            [
                _q("mcq", "What happens if you try to instantiate a subclass that forgot to implement an @abstractmethod from its ABC parent?", "Python raises TypeError", "Abstract methods enforce a contract; any concrete subclass must implement all abstract methods before instantiation.", "Instantiating incomplete abstract classes fails at runtime.", "Abstract Classes", "intermediate", ["It returns None", "Python raises TypeError", "It skips the method", "It auto-generates pass"]),
                _q("predict_output", "What is printed by this super() example?", "Base->Child", "Child.greet() calls super().greet() first and appends ->Child.", "super() invokes the parent class method.", "super() Usage", "intermediate", code_snippet="class Base:\n    def greet(self): return 'Base'\nclass Child(Base):\n    def greet(self): return super().greet() + '->Child'\nprint(Child().greet())"),
                _q("short_answer", "What is the difference between method overriding and method overloading?", "Overriding redefines a parent class method in a subclass with the same signature; overloading defines multiple methods with the same name but different parameters.", "Python supports overriding directly and simulates overloading via default arguments or *args.", "Same signature in subclass vs different parameters in same class.", "Polymorphism", "intermediate"),
                _q("mcq", "Which relationship best models 'A Car has an Engine'?", "Composition", "'Has-a' relationships use composition (storing an Engine object inside Car), whereas 'is-a' uses inheritance.", "Has-a vs Is-a.", "Design Principles", "intermediate", ["Inheritance", "Composition", "Overloading", "Recursion"]),
                _q("write_code", "Write a Python Rectangle class inheriting from Shape with width and height and implementing area().", "class Rectangle(Shape):\n    def __init__(self, width, height):\n        self.width = width\n        self.height = height\n    def area(self):\n        return self.width * self.height", "Subclassing Shape and implementing area() satisfies the abstract contract.", "Multiply width and height inside area(self).", "Interfaces & ABC", "intermediate"),
            ],
        ),
        3: _lvl(
            "OOPs Interview Level: MRO, SOLID & Design Trade-offs",
            "Company interviews probe multiple inheritance (C3 linearization / MRO in Python), staticmethod vs classmethod, SOLID principles (Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion), and designing clean class hierarchies.",
            "class User:\n    @classmethod\n    def from_email(cls, email):\n        return cls(email.split('@')[0])",
            [
                "Python resolves multiple inheritance using C3 linearization (inspect via Class.mro()).",
                "classmethod receives cls (useful for alternate constructors); staticmethod receives neither self nor cls.",
                "Liskov Substitution means subclasses must work wherever the base class is expected.",
            ],
            [
                _q("mcq", "Which algorithm does Python use to determine Method Resolution Order (MRO) in multiple inheritance?", "C3 Linearization", "Python uses C3 superclass linearization to produce a consistent, monotonic MRO avoiding the diamond problem.", "Check Class.__mro__.", "MRO", "company_level", ["Depth-First Search", "Breadth-First Search", "C3 Linearization", "Round Robin"]),
                _q("predict_output", "What does this diamond inheritance snippet print?", "B", "MRO for D(B, C) visits D -> B -> C -> A, so B's version of who() wins.", "D inherits (B, C) from left to right.", "Diamond Problem", "company_level", code_snippet="class A:\n    def who(self): return 'A'\nclass B(A):\n    def who(self): return 'B'\nclass C(A):\n    def who(self): return 'C'\nclass D(B, C): pass\nprint(D().who())"),
                _q("short_answer", "Explain the Open/Closed Principle (OCP) in SOLID.", "Software entities should be open for extension but closed for modification, usually achieved via polymorphism or interfaces.", "You add new behavior by adding new subclasses/strategies instead of editing tested existing code.", "Open for extension, closed for modification.", "SOLID Principles", "company_level"),
                _q("mcq", "When should you choose @classmethod over @staticmethod?", "When the method needs access to the class (cls), such as a factory constructor", "@classmethod receives cls automatically so subclasses calling it instantiate the subclass rather than the base class.", "Think about inheritance with factory methods.", "Class vs Static Methods", "company_level", ["When no class or instance data is needed", "When the method needs access to the class (cls), such as a factory constructor", "To make attributes private", "To override operators"]),
                _q("write_code", "Write a Python Logger class implementing a @staticmethod format_msg(level, msg) returning '[LEVEL] msg' in uppercase level.", "class Logger:\n    @staticmethod\n    def format_msg(level, msg):\n        return f'[{level.upper()}] {msg}'", "@staticmethod avoids requiring self or cls for pure utility formatting on the class.", "Decorate format_msg(level, msg) with @staticmethod.", "Clean OOP Design", "company_level"),
            ],
        ),
    },
    "sql": {
        1: _lvl(
            "SQL Basics: SELECT, WHERE, ORDER BY & Aggregates",
            "SQL (Structured Query Language) retrieves and manipulates relational tables. Core clauses execute logically: FROM -> WHERE (filter rows) -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT.",
            "SELECT department, COUNT(*) AS total\nFROM employees\nWHERE salary > 50000\nGROUP BY department\nORDER BY total DESC;",
            [
                "WHERE filters individual rows before grouping; HAVING filters aggregated groups.",
                "COUNT(*) counts all rows; COUNT(col) ignores NULL values.",
                "Use DISTINCT to eliminate duplicate rows in SELECT output.",
            ],
            [
                _q("mcq", "Which SQL clause filters rows BEFORE GROUP BY aggregation occurs?", "WHERE", "WHERE filters raw table rows prior to grouping, whereas HAVING filters groups after aggregation.", "Row-level filter vs group-level filter.", "Filtering", "basics", ["HAVING", "WHERE", "ORDER BY", "GROUP BY"]),
                _q("mcq", "What does COUNT(email) do when some rows have email = NULL?", "Counts only non-NULL email rows", "Aggregate functions like COUNT(col), SUM, and AVG ignore NULLs; only COUNT(*) counts NULL rows too.", "NULLs are skipped by column aggregates.", "Aggregates", "basics", ["Throws an error", "Counts NULL as empty string", "Counts only non-NULL email rows", "Returns NULL for the whole query"]),
                _q("predict_output", "Given scores = [10, 20, NULL, 30], what does SELECT AVG(scores) return?", "20", "AVG ignores NULL, summing 10+20+30 = 60 and dividing by 3 non-NULL rows = 20.", "Divide by non-NULL count (3), not 4.", "NULL Behavior", "basics", code_snippet="Table marks(score): rows = (10), (20), (NULL), (30)\nQuery: SELECT AVG(score) FROM marks;"),
                _q("short_answer", "What is the difference between DELETE and TRUNCATE in SQL?", "DELETE removes specific rows (with optional WHERE) and logs each row so it can be rolled back; TRUNCATE removes all rows quickly as a DDL operation without row-by-row logging.", "DELETE is DML and supports WHERE; TRUNCATE resets the entire table.", "Mention WHERE support and DML vs DDL.", "DML vs DDL", "basics"),
                _q("write_code", "Write a SQL query to find all students with marks >= 80 ordered by marks descending.", "SELECT * FROM students WHERE marks >= 80 ORDER BY marks DESC;", "WHERE filters marks >= 80 and ORDER BY marks DESC sorts highest first.", "Combine SELECT, WHERE, and ORDER BY ... DESC.", "Basic Queries", "basics"),
            ],
        ),
        2: _lvl(
            "SQL Intermediate: Joins, Subqueries & Group Analytics",
            "JOINs combine related tables: INNER JOIN returns matching pairs; LEFT JOIN keeps all left rows (NULL when unmatched). Subqueries and CTEs (WITH) break complex queries into readable steps.",
            "SELECT e.name, d.dept_name\nFROM employees e\nLEFT JOIN departments d ON e.dept_id = d.id;",
            [
                "INNER JOIN drops unmatched rows; LEFT JOIN preserves every row from the left table.",
                "Always qualify ambiguous column names with table aliases when joining.",
                "GROUP BY requires non-aggregated SELECT columns to appear in GROUP BY.",
            ],
            [
                _q("mcq", "Which join returns all rows from the left table even if there is no matching row in the right table?", "LEFT JOIN", "LEFT JOIN preserves every row in the left table and fills unmatched right-side columns with NULL.", "Preserves left side.", "Joins", "intermediate", ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "SELF JOIN"]),
                _q("predict_output", "Table A has ids (1, 2) and Table B has ids (2, 3). How many rows does SELECT * FROM A INNER JOIN B ON A.id = B.id return?", "1", "Only id=2 exists in both A and B, so INNER JOIN produces 1 matching row.", "Count common keys between A and B.", "Join Cardinality", "intermediate", code_snippet="A(id): 1, 2\nB(id): 2, 3\nSELECT * FROM A INNER JOIN B ON A.id = B.id;"),
                _q("short_answer", "When would you use a Common Table Expression (WITH cte AS ...) over a nested subquery?", "CTEs improve readability, allow reusing the named result set in the query, and support recursive queries.", "Breaking multi-step aggregations into named CTEs makes SQL easier to debug.", "Think readability and reuse.", "CTEs", "intermediate"),
                _q("mcq", "Which clause removes duplicate rows when combining two SELECT results?", "UNION", "UNION deduplicates combined rows, while UNION ALL keeps all rows including duplicates (and is faster).", "UNION vs UNION ALL.", "Set Operations", "intermediate", ["UNION ALL", "UNION", "INTERSECT ALL", "MERGE"]),
                _q("write_code", "Write a SQL query returning each department_id and its average salary only for departments with average salary > 60000.", "SELECT department_id, AVG(salary) AS avg_sal\nFROM employees\nGROUP BY department_id\nHAVING AVG(salary) > 60000;", "HAVING filters grouped aggregates after GROUP BY.", "Use GROUP BY with HAVING AVG(salary) > 60000.", "Aggregation", "intermediate"),
            ],
        ),
        3: _lvl(
            "SQL Interview Level: Window Functions & Query Tuning",
            "Placement interviews frequently ask top-N per group using window functions (ROW_NUMBER, RANK, DENSE_RANK) and query performance via indexes (B-Tree) and avoiding non-sargable predicates.",
            "SELECT name, dept, salary,\n  DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS rnk\nFROM employees;",
            [
                "RANK leaves gaps after ties (1, 1, 3); DENSE_RANK does not (1, 1, 2).",
                "Window functions keep row granularity unlike GROUP BY.",
                "Indexes speed up SELECT WHERE/JOIN lookups but slightly slow down INSERT/UPDATE.",
            ],
            [
                _q("mcq", "For salaries (90, 90, 80) sorted DESC, what values does DENSE_RANK() assign?", "1, 1, 2", "DENSE_RANK assigns the same rank to ties without skipping the next rank number.", "No gaps after ties.", "Window Functions", "company_level", ["1, 2, 3", "1, 1, 3", "1, 1, 2", "1, 2, 2"]),
                _q("predict_output", "What does this query return for salaries [100, 200, 300]?", "200", "The subquery finds the max below the overall max (300), returning the second highest salary: 200.", "Trace the inner MAX first, then the outer MAX.", "Second Highest Salary", "company_level", code_snippet="SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp);"),
                _q("short_answer", "Why can applying a function like WHERE YEAR(created_at) = 2025 hurt query performance?", "Wrapping an indexed column in a function prevents the optimizer from using the index (non-sargable), forcing a full table scan.", "Prefer range comparisons like created_at >= '2025-01-01' AND created_at < '2026-01-01'.", "Think index usage.", "Query Optimization", "company_level"),
                _q("mcq", "Which clause divides rows into independent groups for a window function without collapsing rows?", "PARTITION BY", "PARTITION BY inside OVER(...) defines the window boundary per group while returning every row.", "Used inside OVER(...).", "Window Functions", "company_level", ["GROUP BY", "PARTITION BY", "CLUSTER BY", "HAVING"]),
                _q("write_code", "Write a SQL query using a CTE and DENSE_RANK() to fetch the 2nd highest salary in each department.", "WITH ranked AS (\n  SELECT name, department_id, salary,\n         DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) AS rnk\n  FROM employees\n)\nSELECT name, department_id, salary FROM ranked WHERE rnk = 2;", "Wrapping DENSE_RANK() in a CTE lets you filter rnk = 2 cleanly.", "Use DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) inside a CTE.", "Interview SQL", "company_level"),
            ],
        ),
    },
    "dbms": {
        1: _lvl(
            "DBMS Basics: Keys, Schema & Normalization Intro",
            "A Database Management System (DBMS) manages structured data reliably. Primary keys uniquely identify rows, foreign keys enforce referential integrity between tables, and normalization removes redundant data and update anomalies.",
            "CREATE TABLE orders (\n  id INT PRIMARY KEY,\n  user_id INT REFERENCES users(id)\n);",
            [
                "Primary Key = NOT NULL + UNIQUE; Foreign Key links to a referenced key.",
                "Candidate keys are minimal superkeys; one is chosen as the Primary Key.",
                "Normalization prevents insertion, update, and deletion anomalies.",
            ],
            [
                _q("mcq", "Which key uniquely identifies each row in a table and cannot contain NULL?", "Primary Key", "A Primary Key enforces both uniqueness and NOT NULL constraints.", "Unique + Not Null.", "Keys", "basics", ["Foreign Key", "Primary Key", "Super Key", "Composite Attribute"]),
                _q("mcq", "What does Referential Integrity ensure?", "Every foreign key value matches an existing primary/unique key in the referenced table (or is NULL)", "Referential integrity prevents orphan records pointing to nonexistent parent rows.", "Foreign key consistency.", "Integrity Constraints", "basics", ["All columns are strings", "Every foreign key value matches an existing primary/unique key in the referenced table (or is NULL)", "Tables have no indexes", "Queries run in O(1)"]),
                _q("short_answer", "What is data redundancy and why is it problematic in a DBMS?", "Data redundancy is storing the same data in multiple places, which wastes space and causes update, insertion, and deletion anomalies.", "If a user's city is stored in 10 order rows, updating 9 rows leaves inconsistent data.", "Think wasted storage and anomalies.", "Normalization", "basics"),
                _q("mcq", "First Normal Form (1NF) requires that every column contains:", "Atomic (indivisible) values", "1NF eliminates repeating groups and multi-valued cells so each cell holds a single atomic value.", "No comma-separated lists in one cell.", "1NF", "basics", ["Encrypted strings", "Atomic (indivisible) values", "Foreign keys", "Auto-increment integers"]),
                _q("predict_output", "If Users has id=1 and Orders has foreign key user_id REFERENCES Users(id) ON DELETE CASCADE, what happens to Orders with user_id=1 when User 1 is deleted?", "Those matching Orders rows are automatically deleted", "ON DELETE CASCADE propagates parent deletion to dependent child rows.", "Think about the CASCADE action.", "Referential Actions", "basics", code_snippet="Users(id=1)\nOrders(id=101, user_id=1) -- ON DELETE CASCADE\nDELETE FROM Users WHERE id = 1;"),
            ],
        ),
        2: _lvl(
            "DBMS Intermediate: 2NF, 3NF, BCNF & ACID Properties",
            "2NF removes partial dependencies on composite keys; 3NF removes transitive dependencies (non-key -> non-key); BCNF ensures every determinant is a candidate key. Transactions guarantee ACID: Atomicity, Consistency, Isolation, Durability.",
            "BEGIN;\nUPDATE accounts SET balance = balance - 500 WHERE id = 1;\nUPDATE accounts SET balance = balance + 500 WHERE id = 2;\nCOMMIT;",
            [
                "Atomicity means all-or-nothing transaction execution.",
                "3NF eliminates transitive functional dependencies.",
                "Durability ensures committed changes survive crashes via WAL/logs.",
            ],
            [
                _q("mcq", "Which ACID property ensures a bank transfer either completes both debit and credit or rolls back completely?", "Atomicity", "Atomicity treats a transaction as an indivisible unit: either all operations succeed or none take effect.", "All or nothing.", "ACID", "intermediate", ["Atomicity", "Isolation", "Durability", "Availability"]),
                _q("mcq", "If Table(StudentID, CourseID -> Instructor, Instructor -> Office) has key (StudentID, CourseID), which normal form is violated by Instructor -> Office?", "3NF", "Office depends transitively on the key via non-prime attribute Instructor, violating 3NF.", "Non-key -> non-key is transitive dependency.", "Normal Forms", "intermediate", ["1NF", "2NF", "3NF", "4NF"]),
                _q("short_answer", "Explain Durability in ACID and how databases achieve it.", "Durability guarantees committed data persists even after power loss or crashes, typically using Write-Ahead Logging (WAL) written to non-volatile disk.", "Logs record changes before acknowledging COMMIT.", "Mention persistence after crash and WAL/logs.", "Durability", "intermediate"),
                _q("predict_output", "In a transaction, balance starts at 1000, +200 is executed, and then ROLLBACK runs. What is the final balance?", "1000", "ROLLBACK undoes all uncommitted statements in the current transaction.", "ROLLBACK reverts uncommitted changes.", "Transactions", "intermediate", code_snippet="balance = 1000\nBEGIN;\nUPDATE acc SET balance = balance + 200;\nROLLBACK;"),
                _q("write_code", "Write SQL transaction statements to deduct 100 from account id 1 and add 100 to account id 2 atomically.", "BEGIN;\nUPDATE accounts SET balance = balance - 100 WHERE id = 1;\nUPDATE accounts SET balance = balance + 100 WHERE id = 2;\nCOMMIT;", "Wrapping both UPDATEs in BEGIN...COMMIT ensures atomic execution.", "Use BEGIN, two UPDATEs, and COMMIT.", "Transactions", "intermediate"),
            ],
        ),
        3: _lvl(
            "DBMS Interview Level: Isolation Levels, Deadlocks & B+ Trees",
            "DBMS interviews cover concurrency anomalies (dirty read, non-repeatable read, phantom read), SQL isolation levels (Read Committed, Repeatable Read, Serializable), deadlocks, and why B+ Trees power database indexes.",
            "B+ Tree advantages:\n- Internal nodes store only keys (high fan-out)\n- Leaf nodes are linked sequentially for fast range scans",
            [
                "B+ Trees keep all data pointers in linked leaf nodes, ideal for range queries.",
                "Dirty reads occur when reading uncommitted changes from another transaction.",
                "Deadlocks happen when transactions wait cyclically for each other's locks.",
            ],
            [
                _q("mcq", "Why do relational databases prefer B+ Trees over standard Binary Search Trees for indexing?", "Higher fan-out reduces disk I/O depth and linked leaves speed up range queries", "Each B+ Tree node matches a disk page with hundreds of keys, keeping tree height tiny (3-4 levels).", "Think disk pages and range scans.", "Indexing", "company_level", ["B+ Trees never need rebalancing", "Higher fan-out reduces disk I/O depth and linked leaves speed up range queries", "B+ Trees only support equality checks", "Binary Search Trees cannot store integers"]),
                _q("mcq", "Reading uncommitted data that another transaction later rolls back is called:", "Dirty Read", "A dirty read reads uncommitted modifications from an active transaction.", "Uncommitted read anomaly.", "Concurrency", "company_level", ["Phantom Read", "Dirty Read", "Lost Update", "Deadlock"]),
                _q("short_answer", "What is the difference between a Non-Repeatable Read and a Phantom Read?", "A non-repeatable read sees different values when re-reading the same row due to an UPDATE; a phantom read sees new or deleted rows matching a WHERE condition due to INSERT/DELETE.", "Row value changed vs set of matching rows changed.", "Update on existing row vs inserted/deleted rows.", "Isolation Levels", "company_level"),
                _q("predict_output", "Transaction T1 holds Lock(A) and requests Lock(B); T2 holds Lock(B) and requests Lock(A). What state occurs?", "Deadlock", "T1 and T2 form a circular wait-for cycle, causing a deadlock resolved by aborting one victim transaction.", "Circular lock wait.", "Deadlocks", "company_level", code_snippet="T1: lock(A) -> waits for lock(B)\nT2: lock(B) -> waits for lock(A)"),
                _q("short_answer", "When can adding too many indexes on a table hurt overall system performance?", "Every INSERT, UPDATE, and DELETE must update all affected indexes, increasing write latency and storage overhead.", "Indexes accelerate reads at the cost of slower writes.", "Think about write operations.", "Index Trade-offs", "company_level"),
            ],
        ),
    },
    "flask": {
        1: _lvl(
            "Flask Basics: App Setup, Routes & Templates",
            "Flask is a lightweight Python micro-framework built on Werkzeug (WSGI) and Jinja2 templates. Routes map URL paths to Python view functions using @app.route().",
            "from flask import Flask\napp = Flask(__name__)\n@app.route('/hello/<name>')\ndef hello(name):\n    return f'Hello, {name}!'",
            [
                "Flask(__name__) creates the WSGI application instance.",
                "@app.route('/path') binds URLs to handler functions.",
                "Dynamic URL segments like <int:id> parse parameters directly into view arguments.",
            ],
            [
                _q("mcq", "Which templating engine does Flask use by default?", "Jinja2", "Flask integrates Jinja2 for rendering dynamic HTML templates safely with auto-escaping.", "Starts with J.", "Templates", "basics", ["Django Templates", "Jinja2", "Mako", "Handlebars"]),
                _q("mcq", "Why is Flask called a 'micro-framework'?", "It keeps the core minimal and lets you choose extensions for ORM, auth, and forms", "Micro means minimal built-in coupling, not lacking capability for large apps.", "Minimal core + extensions.", "Flask Architecture", "basics", ["It can only serve 10 users", "It keeps the core minimal and lets you choose extensions for ORM, auth, and forms", "It does not support JSON", "It runs only without HTTP"]),
                _q("predict_output", "What does GET /square/5 return from this Flask route?", "25", "The <int:n> converter parses '5' as integer 5 and returns str(5 * 5).", "Converter parses n as int.", "Dynamic Routing", "basics", code_snippet="@app.route('/square/<int:n>')\ndef square(n):\n    return str(n * n)"),
                _q("short_answer", "What is the purpose of render_template() in Flask?", "render_template() loads an HTML file from the templates/ folder, injects Python context variables using Jinja2, and returns the rendered HTML response.", "It separates presentation HTML from Python route logic.", "Mention templates/ folder and Jinja2 context.", "Templates", "basics"),
                _q("write_code", "Write a Flask route '/status' that returns JSON {'status': 'ok'} using jsonify.", "from flask import jsonify\n\n@app.route('/status')\ndef status():\n    return jsonify({'status': 'ok'})", "jsonify serializes the dictionary and sets Content-Type: application/json.", "Use @app.route('/status') and return jsonify(...).", "JSON Responses", "basics"),
            ],
        ),
        2: _lvl(
            "Flask Intermediate: HTTP Methods, Request Data & Blueprints",
            "Real Flask apps handle GET/POST via methods=['GET', 'POST'], read JSON/query/form inputs from the global request proxy, and split large applications into modular Blueprints.",
            "from flask import Blueprint, request, jsonify\napi_bp = Blueprint('api', __name__, url_prefix='/api')\n@api_bp.post('/items')\ndef create_item():\n    data = request.get_json()\n    return jsonify(data), 201",
            [
                "By default @app.route only allows GET; specify methods=['POST'] for POST.",
                "request.args reads query params; request.get_json() reads JSON body.",
                "Blueprints organize routes across modules cleanly.",
            ],
            [
                _q("mcq", "Which Flask attribute reads URL query parameters like ?page=2?", "request.args", "request.args is a dictionary-like MultiDict holding query string parameters.", "args for query string, form for form data.", "Request Object", "intermediate", ["request.form", "request.args", "request.json", "request.files"]),
                _q("mcq", "What HTTP status code does Flask return if a client sends POST to a route that only allows GET?", "405 Method Not Allowed", "405 indicates the URL exists, but the HTTP verb is not permitted on that route.", "Method Not Allowed.", "HTTP Methods", "intermediate", ["400 Bad Request", "404 Not Found", "405 Method Not Allowed", "500 Internal Server Error"]),
                _q("short_answer", "Why should you use Flask Blueprints in a medium or large project?", "Blueprints modularize routes, templates, and static files by feature (e.g., auth, api) so everything does not sit in a single app.py file.", "They also let you apply shared url_prefix or before_request hooks.", "Think modularity and code organization.", "Blueprints", "intermediate"),
                _q("predict_output", "If a client sends POST /echo with JSON {'msg': 'hi'}, what status code is returned?", "201", "Returning (jsonify(...), 201) sets the HTTP response status to 201 Created.", "Second element of returned tuple is HTTP status.", "Response Tuples", "intermediate", code_snippet="@app.route('/echo', methods=['POST'])\ndef echo():\n    data = request.get_json()\n    return jsonify({'echo': data.get('msg')}), 201"),
                _q("write_code", "Write a Flask route '/add' accepting POST JSON {'a': int, 'b': int} and returning {'sum': a + b}.", "@app.route('/add', methods=['POST'])\ndef add_numbers():\n    data = request.get_json() or {}\n    return jsonify({'sum': data['a'] + data['b']})", "Reading request.get_json() on a POST route extracts JSON keys cleanly.", "Use methods=['POST'] and request.get_json().", "POST API Route", "intermediate"),
            ],
        ),
        3: _lvl(
            "Flask Interview Level: App Context, Factory Pattern & Production",
            "Company interviews test Flask's Application Factory pattern (create_app), application vs request contexts (g, current_app), error handlers, and why Flask's dev server must be replaced by Gunicorn/Waitress in production.",
            "def create_app():\n    app = Flask(__name__)\n    app.register_blueprint(api_bp)\n    return app",
            [
                "Application Factory (create_app) simplifies testing with multiple configs.",
                "Flask's built-in server is single-process dev only; use Gunicorn/uWSGI in production.",
                "flask.g stores per-request data such as the current authenticated user.",
            ],
            [
                _q("mcq", "What is the main advantage of the Application Factory pattern `def create_app(config)` in Flask?", "Cleanly creates isolated app instances for dev, testing, and production without circular imports", "Delaying app creation until create_app() makes testing and extension initialization modular.", "Testing and avoiding circular imports.", "App Factory", "company_level", ["It removes WSGI", "Cleanly creates isolated app instances for dev, testing, and production without circular imports", "It compiles Python to C", "It disables sessions"]),
                _q("short_answer", "What is `flask.g` and how long does data stored on it live?", "`g` is a request-scoped namespace object; data stored on `g` lasts only for the duration of a single HTTP request and is torn down afterward.", "Commonly used to cache the current user or DB connection during one request.", "Per-request lifetime.", "Contexts", "company_level"),
                _q("mcq", "Why shouldn't you run `app.run(debug=True)` in production?", "The dev server is not hardened for concurrency/security and the interactive debugger exposes code execution", "Use a production WSGI server like Gunicorn behind Nginx with debug=False.", "Security + concurrency.", "Deployment", "company_level", ["It disables JSON", "The dev server is not hardened for concurrency/security and the interactive debugger exposes code execution", "It deletes SQLite files", "It blocks GET requests"]),
                _q("predict_output", "What HTTP status code does this custom Flask error handler return on a 404?", "404", "Returning a tuple with 404 ensures the client still gets status 404 alongside the JSON body.", "Don't forget the status code in errorhandler.", "Error Handling", "company_level", code_snippet="@app.errorhandler(404)\ndef not_found(err):\n    return jsonify({'error': 'Resource missing'}), 404"),
                _q("write_code", "Write a Flask before_request hook that rejects requests missing header 'X-API-Key' with JSON error and status 401.", "@app.before_request\ndef check_key():\n    if not request.headers.get('X-API-Key'):\n        return jsonify({'error': 'Unauthorized'}), 401", "Returning a response from before_request short-circuits the request before the view runs.", "Check request.headers.get('X-API-Key') inside @app.before_request.", "Middleware Hooks", "company_level"),
            ],
        ),
    },
    "django": {
        1: _lvl(
            "Django Basics: MVT Architecture, Models & URLs",
            "Django is a batteries-included Python web framework following MVT (Model-View-Template). Models define database tables via ORM, Views process requests and return responses, and Templates render HTML.",
            "from django.db import models\nclass Student(models.Model):\n    name = models.CharField(max_length=100)\n    gpa = models.FloatField(default=0.0)",
            [
                "MVT stands for Model, View, Template.",
                "makemigrations generates migration scripts; migrate applies them to the DB.",
                "Django includes Admin, ORM, Auth, and CSRF protection out of the box.",
            ],
            [
                _q("mcq", "What does MVT stand for in Django?", "Model-View-Template", "In Django, the View handles controller-like request logic while Template handles HTML rendering.", "Model, View, Template.", "Architecture", "basics", ["Model-View-Controller", "Model-View-Template", "Module-View-Test", "Model-Virtual-Table"]),
                _q("mcq", "Which command creates migration files after you modify models.py?", "python manage.py makemigrations", "makemigrations inspects model changes and generates migration files; migrate executes them against the DB.", "Make migrations first, then migrate.", "Migrations", "basics", ["python manage.py runserver", "python manage.py makemigrations", "python manage.py migrate", "python manage.py check"]),
                _q("short_answer", "What is the role of urls.py in a Django project?", "urls.py maps incoming URL paths to view functions or class-based views using path() or include().", "It acts as Django's URL router.", "URL routing to views.", "URL Routing", "basics"),
                _q("predict_output", "What does Student.objects.filter(gpa__gte=8.0).count() do?", "Counts all Student rows whose gpa is greater than or equal to 8.0", "__gte is Django ORM's 'greater than or equal to' field lookup.", "gte = greater than or equal.", "ORM Lookups", "basics", code_snippet="Student.objects.filter(gpa__gte=8.0).count()"),
                _q("write_code", "Write a Django model Course with title (CharField max_length=120) and credits (PositiveSmallIntegerField default=3).", "class Course(models.Model):\n    title = models.CharField(max_length=120)\n    credits = models.PositiveSmallIntegerField(default=3)", "Inheriting from models.Model registers fields with Django's ORM.", "Inherit models.Model and define title and credits.", "Models", "basics"),
            ],
        ),
        2: _lvl(
            "Django Intermediate: ORM Relations, Forms & CSRF",
            "Django ORM supports ForeignKey (many-to-one), ManyToManyField, and OneToOneField. Views use JsonResponse or render(), while CsrfViewMiddleware protects POST forms and AJAX calls against cross-site request forgery.",
            "def api_items(request):\n    items = list(Course.objects.values('id', 'title'))\n    return JsonResponse({'items': items})",
            [
                "related_name lets you query reverse ForeignKey relationships cleanly.",
                "get() raises DoesNotExist or MultipleObjectsReturned; filter().first() returns None safely.",
                "CSRF middleware requires a CSRF token on state-changing POST requests.",
            ],
            [
                _q("mcq", "What happens when `Model.objects.get(id=999)` finds no matching row?", "Raises Model.DoesNotExist", "Unlike filter(), get() expects exactly one object and raises DoesNotExist if zero rows match.", "get() raises an exception when missing.", "ORM Queries", "intermediate", ["Returns None", "Returns []", "Raises Model.DoesNotExist", "Creates a new row"]),
                _q("mcq", "Why does Django enforce CSRF tokens on POST requests?", "To block unauthorized cross-site requests sent by a victim's browser from another origin", "CSRF ensures state-changing requests originate from your own rendered site.", "Cross-Site Request Forgery defense.", "Security", "intermediate", ["To compress JSON", "To block unauthorized cross-site requests sent by a victim's browser from another origin", "To encrypt SQLite", "To cache HTML"]),
                _q("short_answer", "What is the purpose of `related_name` on a ForeignKey field?", "It names the reverse manager attribute on the parent model (e.g., company.resume_uploads.all() instead of company.resumeupload_set.all()).", "Makes reverse ORM queries readable.", "Reverse relationship name.", "ORM Relations", "intermediate"),
                _q("predict_output", "What does `Book.objects.filter(author__name='Alice')` filter by?", "Books whose related Author's name equals 'Alice'", "Double underscore __ traverses ForeignKey relationships into related model fields.", "Double underscore spans relations.", "ORM Traversal", "intermediate", code_snippet="Book.objects.filter(author__name='Alice')"),
                _q("write_code", "Write a Django view function health(request) decorated with @require_GET returning JsonResponse({'ok': True}).", "from django.http import JsonResponse\nfrom django.views.decorators.http import require_GET\n\n@require_GET\ndef health(request):\n    return JsonResponse({'ok': True})", "@require_GET returns 405 for non-GET methods and JsonResponse serializes JSON.", "Use @require_GET and JsonResponse({'ok': True}).", "Views", "intermediate"),
            ],
        ),
        3: _lvl(
            "Django Interview Level: N+1 Queries, Transactions & Signals",
            "Django interviews test eliminating N+1 query bottlenecks using select_related (SQL JOIN for ForeignKey/OneToOne) and prefetch_related (separate query + Python join for ManyToMany/reverse FK), plus transaction.atomic() and QuerySet laziness.",
            "orders = Order.objects.select_related('customer').prefetch_related('items')\nfor o in orders:\n    print(o.customer.name, o.items.count())",
            [
                "QuerySets are lazy — no SQL runs until iterated, sliced, or evaluated.",
                "select_related uses SQL JOIN for single-valued relations; prefetch_related handles collections.",
                "transaction.atomic() rolls back all DB writes if an exception occurs inside the block.",
            ],
            [
                _q("mcq", "Which ORM method prevents N+1 queries when accessing a ForeignKey (`book.author`) inside a loop?", "select_related('author')", "select_related performs an SQL INNER/LEFT JOIN in one query for ForeignKey and OneToOne fields.", "Single-valued FK -> select_related.", "Query Optimization", "company_level", ["defer('author')", "select_related('author')", "only('author')", "raw('author')"]),
                _q("short_answer", "What does 'Django QuerySets are lazy' mean?", "Creating or chaining filter()/exclude() builds the query object without hitting the database until the QuerySet is actually evaluated (iterated, len(), list(), etc.).", "Allows composing filters across functions with only one SQL query at the end.", "Chaining doesn't hit DB immediately.", "QuerySet Evaluation", "company_level"),
                _q("mcq", "Which block guarantees all database updates inside it commit together or roll back on error?", "with transaction.atomic():", "transaction.atomic() wraps operations in a DB transaction or savepoint.", "Atomic block.", "Transactions", "company_level", ["with cache.lock():", "with transaction.atomic():", "with connection.cursor():", "with settings.override():"]),
                _q("predict_output", "In `for u in User.objects.all():`, how many SQL queries run if we only iterate once?", "1", "Iterating a QuerySet executes one SQL SELECT and caches results in the QuerySet object.", "One SELECT for the full QuerySet iteration.", "ORM Execution", "company_level", code_snippet="users = User.objects.filter(is_active=True).order_by('id')\nfor u in users:\n    pass\nfor u in users:\n    pass"),
                _q("write_code", "Write a Django snippet using F() to increment `views_count` by 1 atomically without a race condition.", "from django.db.models import F\nArticle.objects.filter(id=article_id).update(views_count=F('views_count') + 1)", "F() translates the increment directly into SQL (`views_count = views_count + 1`), preventing lost updates.", "Use django.db.models.F inside .update().", "Concurrency & F()", "company_level"),
            ],
        ),
    },
    "rest api": {
        1: _lvl(
            "REST API Basics: Resources, HTTP Verbs & Status Codes",
            "REST (Representational State Transfer) models backend capabilities as resources accessed via standard HTTP verbs: GET (read), POST (create), PUT/PATCH (update), DELETE (remove). Communication is stateless and usually uses JSON.",
            "GET    /api/users/42   -> 200 OK\nPOST   /api/users      -> 201 Created\nDELETE /api/users/42   -> 204 No Content",
            [
                "GET is safe and idempotent; POST creates resources and is not idempotent.",
                "2xx = success, 4xx = client error, 5xx = server error.",
                "Stateless means every request carries all auth/context needed.",
            ],
            [
                _q("mcq", "What does REST stand for?", "Representational State Transfer", "REST is an architectural style coined by Roy Fielding for networked hypermedia systems.", "R-E-S-T.", "REST Concepts", "basics", ["Remote Execution State Transport", "Representational State Transfer", "Relational Endpoint Service Tool", "Resource Sync Transmission"]),
                _q("mcq", "Which HTTP status code best indicates a new resource was successfully created via POST?", "201 Created", "201 Created signals that the request succeeded and resulted in a new resource.", "200 OK vs 201 Created.", "Status Codes", "basics", ["200 OK", "201 Created", "204 No Content", "302 Found"]),
                _q("short_answer", "What does 'stateless' mean in a REST API?", "The server does not store client session state between requests; each HTTP request must contain all information (like tokens and parameters) needed to process it.", "Statelessness simplifies horizontal scaling across servers.", "Each request is self-contained.", "REST Principles", "basics"),
                _q("mcq", "Which HTTP status code means the client sent invalid input or malformed JSON?", "400 Bad Request", "400 indicates a client-side validation or syntax error.", "4xx client error for bad input.", "Status Codes", "basics", ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "500 Internal Server Error"]),
                _q("predict_output", "A client calls GET /api/orders/999 where order 999 does not exist. Which status code should the API return?", "404", "404 Not Found indicates the requested resource identifier does not exist.", "Missing resource status code.", "Resource Routing", "basics", code_snippet="GET /api/orders/999  # order 999 not in DB"),
            ],
        ),
        2: _lvl(
            "REST API Intermediate: PUT vs PATCH, Auth & Pagination",
            "Intermediate REST covers partial vs full updates (PATCH vs PUT), filtering/pagination (?page=2&limit=20), and authentication vs authorization (401 vs 403) using Bearer/JWT tokens.",
            "GET /api/jobs?role=python&page=2&limit=10\nAuthorization: Bearer <token>",
            [
                "PUT replaces the whole resource; PATCH updates only supplied fields.",
                "401 = unauthenticated (who are you?); 403 = forbidden (you lack permission).",
                "Paginate list endpoints to protect memory and response times.",
            ],
            [
                _q("mcq", "What is the key difference between PUT and PATCH?", "PUT replaces the entire resource while PATCH applies a partial update", "If you only want to change a user's email without resending every field, use PATCH.", "Full replacement vs partial update.", "HTTP Verbs", "intermediate", ["PUT is for reading; PATCH is for deleting", "PUT replaces the entire resource while PATCH applies a partial update", "PATCH is not an HTTP method", "PUT cannot return JSON"]),
                _q("mcq", "A logged-in student tries to access an admin-only endpoint `/api/admin/users`. Which status code is appropriate?", "403 Forbidden", "The user is authenticated (not 401), but lacks authorization/role permission (403).", "Authenticated but unauthorized.", "Auth Status Codes", "intermediate", ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "404 Not Found"]),
                _q("short_answer", "Why is pagination essential on collection endpoints like GET /api/products?", "Without pagination, returning thousands or millions of records in one JSON payload causes high DB load, slow responses, and memory exhaustion.", "Common styles include page/limit or cursor-based pagination.", "Think payload size and DB performance.", "Pagination", "intermediate"),
                _q("predict_output", "If a client sends DELETE /api/items/5 twice, the item is gone after the first call. Why is DELETE considered idempotent?", "Repeating the same DELETE request leaves the server resource state unchanged (still deleted)", "Idempotency means multiple identical requests produce the same server state as one request.", "Idempotency refers to server state, not identical status codes.", "Idempotency", "intermediate", code_snippet="1st: DELETE /api/items/5 -> 204\n2nd: DELETE /api/items/5 -> 404"),
                _q("write_code", "Write a JSON response structure for a paginated GET /api/skills?page=2&limit=10 endpoint.", "{\n  \"page\": 2,\n  \"limit\": 10,\n  \"total\": 45,\n  \"results\": []\n}", "Including pagination metadata (page, limit, total) alongside results helps clients render pages cleanly.", "Include page, limit, total, and results array.", "API Design", "intermediate"),
            ],
        ),
        3: _lvl(
            "REST API Interview Level: Rate Limiting, Idempotency & Versioning",
            "Senior/company interviews ask how to prevent duplicate payments (Idempotency-Key header), handle traffic spikes (429 Too Many Requests + rate limiting), version APIs safely (/api/v1/), and use caching headers (ETag/Cache-Control).",
            "POST /api/payments\nIdempotency-Key: 9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
            [
                "429 Too Many Requests + Retry-After header protects APIs from abuse.",
                "Idempotency keys prevent duplicate charges when clients retry timed-out POSTs.",
                "Use ETags for conditional GET (304 Not Modified) to save bandwidth.",
            ],
            [
                _q("mcq", "Which HTTP status code should an API return when a client exceeds its rate limit?", "429 Too Many Requests", "429 signals rate limiting, often paired with a Retry-After header.", "Rate limit status code.", "Rate Limiting", "company_level", ["408 Request Timeout", "429 Too Many Requests", "502 Bad Gateway", "503 Service Unavailable"]),
                _q("short_answer", "How does an Idempotency-Key header make a POST /payments endpoint safe against network retries?", "The server stores the result keyed by the client's Idempotency-Key; if the same key is retried after a timeout, the server returns the original saved response instead of charging twice.", "Essential in payment and order APIs.", "Store result per unique client key.", "Reliability", "company_level"),
                _q("mcq", "What status code does a server return when a client sends `If-None-Match: <etag>` and the resource has not changed?", "304 Not Modified", "304 tells the client to reuse its cached copy without resending the response body.", "Conditional GET caching.", "HTTP Caching", "company_level", ["200 OK", "204 No Content", "304 Not Modified", "412 Precondition Failed"]),
                _q("short_answer", "Compare URI versioning (/api/v1/users) vs Header versioning for REST APIs.", "URI versioning is explicit, easy to route/cache/debug in browsers, while header versioning keeps URLs clean but is harder to inspect casually.", "Most public APIs choose URI versioning for clarity.", "Compare visibility/caching vs URL purity.", "Versioning", "company_level"),
                _q("write_code", "Write a Python/Flask or Django-style check that returns status 429 if request_count > 100.", "if request_count > 100:\n    return JsonResponse({'error': 'Rate limit exceeded'}, status=429)", "Returning HTTP 429 with a JSON message enforces API throttling cleanly.", "Check threshold and return status 429.", "Throttling", "company_level"),
            ],
        ),
    },
    "testing": {
        1: _lvl(
            "Testing Basics: Unit Tests, Assertions & Test Pyramid",
            "Automated testing verifies that code behaves as expected and prevents regressions when you refactor. Unit tests isolate small functions/classes; assertions check actual output against expected output.",
            "def add(a, b): return a + b\n\ndef test_add():\n    assert add(2, 3) == 5",
            [
                "Unit tests verify small isolated units quickly.",
                "Follow Arrange-Act-Assert (AAA) structure in every test.",
                "Automated tests catch regressions immediately after code edits.",
            ],
            [
                _q("mcq", "Why are automated tests essential in software teams?", "They catch bugs and regressions quickly whenever code changes", "Automated tests run repeatedly in seconds and guard against breaking existing features.", "Prevent regressions.", "Testing Value", "basics", ["They replace version control", "They catch bugs and regressions quickly whenever code changes", "They eliminate the need for databases", "They compile Python"]),
                _q("mcq", "In the AAA pattern for writing tests, what does AAA stand for?", "Arrange, Act, Assert", "Arrange sets up inputs, Act executes the code under test, and Assert checks the outcome.", "Setup -> Call -> Check.", "Test Structure", "basics", ["Analyze, Apply, Approve", "Arrange, Act, Assert", "Assert, Abort, Archive", "Allocate, Access, Audit"]),
                _q("predict_output", "What happens when `assert len([1, 2]) == 3` executes in Python?", "Raises AssertionError", "A failing assert statement raises AssertionError, which test runners like pytest report as a failed test.", "Failed assert exception.", "Assertions", "basics", code_snippet="assert len([1, 2]) == 3"),
                _q("short_answer", "What is the difference between a unit test and an integration test?", "A unit test tests a single function/class in isolation, while an integration test verifies multiple components working together (e.g., view + database).", "Unit tests are faster; integration tests verify real wiring.", "Isolated unit vs multiple components together.", "Test Types", "basics"),
                _q("write_code", "Write a pytest function test_is_even() testing is_even(4) is True and is_even(5) is False.", "def test_is_even():\n    assert is_even(4) is True\n    assert is_even(5) is False", "Pytest discovers functions prefixed with test_ and checks assert statements.", "Name the function test_is_even and assert both cases.", "Pytest Basics", "basics"),
            ],
        ),
        2: _lvl(
            "Testing Intermediate: Fixtures, Mocking & Edge Cases",
            "Intermediate testing covers boundary/edge cases (empty input, None, negatives), pytest fixtures for reusable setup, and unittest.mock.patch to isolate external APIs or databases.",
            "@pytest.fixture\ndef sample_user():\n    return {'name': 'Asha', 'role': 'dev'}",
            [
                "Test boundary values: empty lists, zero, negative numbers, and invalid types.",
                "Mock external HTTP calls so tests stay fast, offline, and deterministic.",
                "Fixtures eliminate duplicated setup code across tests.",
            ],
            [
                _q("mcq", "Why should you mock external API calls (like Gemini or Stripe) in unit tests?", "To keep tests fast, deterministic, and independent of network/quotas", "Mocking lets you simulate both success and failure responses reliably.", "Speed + reliability + failure simulation.", "Mocking", "intermediate", ["To skip writing assertions", "To keep tests fast, deterministic, and independent of network/quotas", "Because Python cannot make HTTP calls", "To slow down CI"]),
                _q("mcq", "Which pytest decorator runs one test function with multiple input/expected pairs?", "@pytest.mark.parametrize", "parametrize reduces repetitive test code by feeding lists of cases into one test.", "Parametrized tests.", "Pytest", "intermediate", ["@pytest.fixture", "@pytest.mark.parametrize", "@pytest.skip", "@pytest.cache"]),
                _q("short_answer", "Name three important edge cases to test for a function `divide(a, b)`.", "Dividing by zero (b=0), negative numbers, and floating-point or zero numerator (a=0).", "Good tests probe boundaries and error paths, not just happy paths.", "Think b=0, negatives, floats.", "Edge Cases", "intermediate"),
                _q("predict_output", "With `@patch('app.fetch_rate', return_value=80)`, what does `app.fetch_rate()` return inside the test?", "80", "unittest.mock.patch replaces the target object with a mock returning 80 during the test scope.", "Mock return_value.", "unittest.mock", "intermediate", code_snippet="with patch('app.fetch_rate', return_value=80):\n    print(app.fetch_rate())"),
                _q("write_code", "Write a pytest test verifying `divide(10, 0)` raises ZeroDivisionError using pytest.raises.", "import pytest\n\ndef test_divide_by_zero():\n    with pytest.raises(ZeroDivisionError):\n        divide(10, 0)", "pytest.raises asserts that the expected exception is raised inside the with-block.", "Use `with pytest.raises(ZeroDivisionError):`.", "Exception Testing", "intermediate"),
            ],
        ),
        3: _lvl(
            "Testing Interview Level: TDD, Coverage & Flaky Tests",
            "Interviews explore Test-Driven Development (Red-Green-Refactor), code coverage vs assertion quality, diagnosing flaky tests (time, ordering, shared state), and regression/CI testing strategies.",
            "TDD cycle:\n1. Red: write a failing test\n2. Green: write minimal code to pass\n3. Refactor: clean up while keeping tests green",
            [
                "100% line coverage does not prove bug-free code if assertions are weak.",
                "Flaky tests usually stem from shared mutable state, clock time, or network dependencies.",
                "Regression tests verify fixed bugs never reappear.",
            ],
            [
                _q("mcq", "What is the correct order of steps in Test-Driven Development (TDD)?", "Red -> Green -> Refactor", "Write a failing test (Red), make it pass minimally (Green), then clean up design (Refactor).", "Fail first, pass, then clean.", "TDD", "company_level", ["Green -> Red -> Deploy", "Red -> Green -> Refactor", "Refactor -> Test -> Code", "Code -> Coverage -> Ship"]),
                _q("short_answer", "Why can a test suite with 95% code coverage still miss critical bugs?", "Coverage measures lines executed, not whether edge cases or meaningful assertions were checked; executing a line without asserting its result still counts as covered.", "Mutation testing or strong edge-case assertions reveal weak tests.", "Execution != verification.", "Code Coverage", "company_level"),
                _q("mcq", "Which is the most common cause of a 'flaky' test that passes locally but fails intermittently in CI?", "Shared state, race conditions, or reliance on real clock/network", "Tests must isolate state and mock clocks/network calls to remain deterministic.", "Non-determinism.", "Test Reliability", "company_level", ["Using assert statements", "Shared state, race conditions, or reliance on real clock/network", "Running pytest with -v", "Having too many unit tests"]),
                _q("short_answer", "What is a regression test and when do you write one?", "A test added specifically to reproduce a reported bug before fixing it, ensuring the same bug cannot silently return in future releases.", "Turn every fixed production bug into an automated test.", "Guard against fixed bugs returning.", "Regression Testing", "company_level"),
                _q("write_code", "Write a Django TestCase method testing that GET / returns HTTP 200.", "from django.test import TestCase\n\nclass HomeTests(TestCase):\n    def test_home_status(self):\n        resp = self.client.get('/')\n        self.assertEqual(resp.status_code, 200)", "Django's self.client simulates HTTP requests against URLs and views in an isolated test DB.", "Use self.client.get('/') and self.assertEqual(..., 200).", "Django Testing", "company_level"),
            ],
        ),
    },
    "git": {
        1: _lvl(
            "Git Basics: Init, Stage, Commit & Status",
            "Git is a distributed version control system tracking snapshots of your project. The core workflow moves files from Working Directory -> Staging Area (`git add`) -> Repository History (`git commit`).",
            "git status\ngit add app.py\ngit commit -m 'Add login validation'",
            [
                "git add stages changes; git commit records a snapshot with a message.",
                "git status shows modified, untracked, and staged files.",
                "git log inspects commit history.",
            ],
            [
                _q("mcq", "Which command moves modified files into the staging area before committing?", "git add", "git add stages snapshots into the index so the next git commit includes them.", "Working dir -> Staging.", "Staging", "basics", ["git push", "git add", "git clone", "git init"]),
                _q("short_answer", "What is the difference between `git fetch` and `git pull`?", "`git fetch` downloads remote commits/branches without changing your working files; `git pull` runs `git fetch` followed by merging/rebasing into your current branch.", "fetch is safe inspection; pull updates your local branch immediately.", "Fetch downloads only; pull also merges.", "Remote Sync", "basics"),
                _q("mcq", "Which file tells Git to exclude files like .env or __pycache__ from tracking?", ".gitignore", ".gitignore lists path patterns Git should ignore when checking untracked files.", "Ignore pattern file.", "Configuration", "basics", [".gitconfig", ".gitignore", ".gitkeep", ".env"]),
                _q("predict_output", "You ran `git commit -m 'Initial'` without running `git add` on a new file `notes.txt`. Is `notes.txt` in that commit?", "No", "Untracked new files are never included in a commit unless staged with `git add` first.", "Must stage untracked files first.", "Workflow", "basics", code_snippet="touch notes.txt\ngit commit -m 'Initial'"),
                _q("write_code", "Write the two Git commands to stage all changes and commit them with message 'Fix bug'.", "git add .\ngit commit -m \"Fix bug\"", "git add . stages all changes in the directory and git commit -m records the commit.", "Combine git add . and git commit -m.", "Basic Commands", "basics"),
            ],
        ),
        2: _lvl(
            "Git Intermediate: Branching, Merging & Stashing",
            "Branches let developers work on features in isolation (`git switch -c feature`). Merging integrates branches back together, while `git stash` temporarily shelves uncommitted edits when you need a clean working tree.",
            "git switch -c feat/api\n# edit and commit...\ngit switch main\ngit merge feat/api",
            [
                "Create a branch per feature or bugfix to keep main deployable.",
                "Merge conflicts happen when two branches edit the same lines differently.",
                "git stash saves uncommitted work cleanly without creating a commit.",
            ],
            [
                _q("mcq", "Which command creates and switches to a new branch named `feature-auth`?", "git checkout -b feature-auth (or git switch -c feature-auth)", "Both checkout -b and modern switch -c create a new branch and move HEAD to it.", "Create + switch.", "Branching", "intermediate", ["git branch delete feature-auth", "git checkout -b feature-auth (or git switch -c feature-auth)", "git merge feature-auth", "git push origin feature-auth"]),
                _q("short_answer", "When does a merge conflict occur and how do you resolve it?", "A conflict occurs when two branches modify the same lines (or delete/modify the same file). Resolve by editing the conflict markers (<<< === >>>), staging with `git add`, and committing.", "Git pauses the merge until you choose the final content and stage it.", "Same lines edited -> edit markers -> git add -> commit.", "Merge Conflicts", "intermediate"),
                _q("mcq", "Which command temporarily saves uncommitted changes so you can switch branches cleanly?", "git stash", "git stash pushes dirty working/staging edits onto a stack and restores a clean working tree.", "Temporarily shelve work.", "Stashing", "intermediate", ["git reset --hard", "git stash", "git cherry-pick", "git tag"]),
                _q("predict_output", "On branch `main`, you create `dev` (`git switch -c dev`), make 1 commit, and switch back to `main`. Does `main` have that commit yet?", "No", "Commits made on `dev` advance only `dev` until you merge or rebase into `main`.", "Branches diverge independently.", "Branch Isolation", "intermediate", code_snippet="git switch -c dev\ngit commit -m 'work'\ngit switch main"),
                _q("write_code", "Write the Git commands to switch to main and merge a branch named `feature-login`.", "git switch main\ngit merge feature-login", "First move HEAD to the target branch (main), then merge the source branch.", "Switch to main first, then merge.", "Merging", "intermediate"),
            ],
        ),
        3: _lvl(
            "Git Interview Level: Rebase vs Merge, Reset vs Revert & Cherry-Pick",
            "Interviews test safe history manipulation: `git revert` creates a new undoing commit (safe for shared branches), `git reset` rewinds branch pointers (local only), `git rebase` replays commits linearly, and `git bisect` binary-searches for a buggy commit.",
            "git revert <commit_hash>   # safe on shared remote\ngit reset --soft HEAD~1    # local undo keeping staged changes",
            [
                "Never rebase or reset --hard commits already pushed to shared branches.",
                "git revert adds an inverse commit, preserving shared history.",
                "git bisect finds the exact commit that introduced a bug in O(log n) steps.",
            ],
            [
                _q("mcq", "Which command safely undoes a commit that was ALREADY pushed to a shared main branch?", "git revert", "git revert creates a new commit that reverses the changes without rewriting existing shared history.", "Safe undo for shared history.", "Undoing Changes", "company_level", ["git reset --hard HEAD~1", "git revert", "git rebase -i", "git clean -fd"]),
                _q("short_answer", "Compare `git merge` and `git rebase` when integrating main into a feature branch.", "Merge preserves exact branching history with a merge commit; rebase replays your feature commits on top of main for a clean linear history, rewriting commit hashes.", "Never rebase shared public branches.", "Merge commit vs linear rewritten history.", "Rebase vs Merge", "company_level"),
                _q("mcq", "What does `git reset --soft HEAD~1` do?", "Moves HEAD back 1 commit while keeping the changes staged", "--soft moves the branch pointer only; --mixed unstages; --hard discards working changes too.", "Soft keeps changes staged.", "Reset Modes", "company_level", ["Deletes all uncommitted files permanently", "Moves HEAD back 1 commit while keeping the changes staged", "Deletes the remote branch", "Creates a new branch"]),
                _q("short_answer", "How does `git bisect` help debug a regression?", "git bisect performs a binary search between a known good commit and a bad commit to pinpoint the exact commit that introduced the bug.", "Turns 1,000 commits into ~10 checks.", "Binary search over commit history.", "Debugging History", "company_level"),
                _q("write_code", "Write the Git command to apply a single specific commit `abc1234` from another branch onto your current branch.", "git cherry-pick abc1234", "cherry-pick copies the diff of commit abc1234 and applies it as a new commit on the current branch.", "Use cherry-pick with the commit hash.", "Cherry-Pick", "company_level"),
            ],
        ),
    },
    "dsa": {
        1: _lvl(
            "DSA Basics: Arrays, Stacks, Queues & Big-O",
            "Data Structures & Algorithms organize data for fast operations. Arrays support O(1) index access, Stacks follow LIFO (Last-In First-Out), Queues follow FIFO (First-In First-Out), and Big-O measures growth rate as input size n scales.",
            "stack = []\nstack.append(10)  # push\nstack.pop()       # pop -> 10 (LIFO)",
            [
                "Stack = LIFO (push/pop); Queue = FIFO (enqueue/dequeue).",
                "Array random access is O(1); linear search is O(n).",
                "Drop constants and lower-order terms in Big-O (2n + 5 -> O(n)).",
            ],
            [
                _q("mcq", "Which data structure follows FIFO (First-In, First-Out)?", "Queue", "Queues remove elements in the same order they were inserted, like a ticket line.", "First-In First-Out.", "Linear Structures", "basics", ["Stack", "Queue", "Binary Tree", "Heap"]),
                _q("mcq", "What is the time complexity of accessing `arr[500]` in a contiguous array of size n?", "O(1)", "Array element address is computed directly via base + index * size in constant time.", "Direct index lookup.", "Big-O", "basics", ["O(1)", "O(log n)", "O(n)", "O(n^2)"]),
                _q("predict_output", "What does this stack sequence print?", "3 2", "Push 1, 2, 3 -> first pop returns 3, second pop returns 2 (LIFO).", "Last pushed is first popped.", "Stack Trace", "basics", code_snippet="s = []\ns.append(1); s.append(2); s.append(3)\nprint(s.pop(), s.pop())"),
                _q("short_answer", "What is the difference between a singly linked list and a dynamic array for inserting at the front?", "Inserting at the front of a singly linked list is O(1) by updating head, whereas a dynamic array requires shifting all n elements in O(n).", "Arrays win on random access; linked lists win on head insertions.", "Pointer update O(1) vs element shifting O(n).", "Arrays vs Linked Lists", "basics"),
                _q("write_code", "Write a Python function reverse_array(arr) that reverses a list in-place using two pointers.", "def reverse_array(arr):\n    l, r = 0, len(arr) - 1\n    while l < r:\n        arr[l], arr[r] = arr[r], arr[l]\n        l += 1\n        r -= 1\n    return arr", "Swapping from both ends inward takes O(n) time and O(1) extra space.", "Use left=0 and right=len(arr)-1 and swap while left < right.", "Two Pointers", "basics"),
            ],
        ),
        2: _lvl(
            "DSA Intermediate: Binary Search, Hashing, Trees & Recursion",
            "Intermediate DSA uses Binary Search on sorted data in O(log n), Hash Maps for O(1) pair lookups (Two Sum), recursion with a base case, and Binary Search Trees (inorder traversal yields sorted values).",
            "def binary_search(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        mid = (l + r) // 2\n        if nums[mid] == target: return mid\n        elif nums[mid] < target: l = mid + 1\n        else: r = mid - 1\n    return -1",
            [
                "Binary search requires monotonic/sorted order and halves search space each step.",
                "Inorder traversal (Left-Root-Right) of a BST produces sorted ascending values.",
                "Hash maps trade O(n) space to speed up lookups from O(n) to O(1).",
            ],
            [
                _q("mcq", "Which traversal of a Binary Search Tree visits nodes in sorted ascending order?", "Inorder", "Inorder (Left -> Root -> Right) visits smaller left values, root, then larger right values.", "Left -> Root -> Right.", "Trees", "intermediate", ["Preorder", "Inorder", "Postorder", "Level-order"]),
                _q("mcq", "What is the worst-case time complexity of Binary Search on a sorted array of n elements?", "O(log n)", "Each comparison cuts the remaining range in half.", "Halving search space.", "Searching", "intermediate", ["O(1)", "O(log n)", "O(n)", "O(n log n)"]),
                _q("predict_output", "What does this recursive function return for f(4)?", "10", "f(4) = 4 + 3 + 2 + 1 + 0 = 10.", "Sum from 4 down to 0.", "Recursion", "intermediate", code_snippet="def f(n):\n    if n <= 0: return 0\n    return n + f(n - 1)\nprint(f(4))"),
                _q("short_answer", "Why is a base case mandatory in recursion?", "Without a base case that stops recursive calls, the function recurses infinitely until the call stack overflows (RecursionError).", "Every recursive step must move closer to the base case.", "Prevents infinite calls / stack overflow.", "Recursion", "intermediate"),
                _q("write_code", "Write a Python function two_sum(nums, target) returning indices [i, j] of two numbers adding to target in O(n) time.", "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        need = target - x\n        if need in seen:\n            return [seen[need], i]\n        seen[x] = i\n    return []", "Storing value -> index in a hash map finds complements in O(1) per element.", "Store each seen number's index and check if (target - x) is in seen.", "Hash Maps", "intermediate"),
            ],
        ),
        3: _lvl(
            "DSA Interview Level: Graphs (BFS/DFS), Sliding Window & DP",
            "Company coding rounds focus on BFS (shortest path in unweighted graphs using a queue), DFS (connected components / cycle detection), Sliding Window for contiguous subarrays, and Dynamic Programming (memoization/tabulation on overlapping subproblems).",
            "from collections import deque\n# BFS uses a deque (popleft) and a visited set to avoid revisiting nodes",
            [
                "BFS uses a Queue and guarantees shortest path in unweighted graphs.",
                "DP applies when a problem has optimal substructure and overlapping subproblems.",
                "Sliding Window solves fixed or variable subarray problems in O(n).",
            ],
            [
                _q("mcq", "Which traversal algorithm finds the shortest path (fewest edges) in an unweighted graph?", "Breadth-First Search (BFS)", "BFS explores vertices layer by layer in increasing distance from the source.", "Level-by-level exploration.", "Graphs", "company_level", ["Depth-First Search (DFS)", "Breadth-First Search (BFS)", "Topological Sort", "Kruskal's Algorithm"]),
                _q("short_answer", "What two properties indicate a problem can be solved with Dynamic Programming?", "Optimal substructure (optimal solution builds from optimal subproblems) and overlapping subproblems (same subproblems recomputed repeatedly).", "Caching subproblem results avoids exponential recursion.", "Optimal substructure + overlapping subproblems.", "Dynamic Programming", "company_level"),
                _q("predict_output", "What does Kadane's algorithm return on nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4]?", "6", "The contiguous subarray [4, -1, 2, 1] has the maximum sum = 6.", "Track cur = max(x, cur + x) and best = max(best, cur).", "Subarray DP", "company_level", code_snippet="nums = [-2, 1, -3, 4, -1, 2, 1, -5, 4]\ncur = best = nums[0]\nfor x in nums[1:]:\n    cur = max(x, cur + x)\n    best = max(best, cur)\nprint(best)"),
                _q("mcq", "Which data structure is best for implementing Dijkstra's shortest path algorithm efficiently?", "Min-Heap / Priority Queue", "A min-heap extracts the minimum-distance unvisited node in O(log V).", "Always pick smallest distance next.", "Graph Algorithms", "company_level", ["Stack", "Min-Heap / Priority Queue", "Doubly Linked List", "Trie"]),
                _q("write_code", "Write a Python function valid_parens(s) checking if brackets '()[]{}' are balanced using a stack.", "def valid_parens(s):\n    pairs = {')': '(', ']': '[', '}': '{'}\n    stack = []\n    for ch in s:\n        if ch in pairs:\n            if not stack or stack.pop() != pairs[ch]:\n                return False\n        else:\n            stack.append(ch)\n    return not stack", "Pushing openers and matching closers against the top of the stack validates nesting in O(n).", "Use a stack and a closing->opening dict.", "Interview Coding", "company_level"),
            ],
        ),
    },
    "machine learning": {
        1: _lvl(
            "ML Basics: Supervised vs Unsupervised & Train/Test Split",
            "Machine Learning learns patterns from data instead of hardcoding rules. Supervised learning trains on labeled targets (classification = discrete classes, regression = continuous numbers); unsupervised learning discovers structure (clustering) in unlabeled data.",
            "from sklearn.model_selection import train_test_split\nX_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)",
            [
                "Supervised = labeled data (regression/classification); Unsupervised = unlabeled (clustering).",
                "Always evaluate generalization on unseen test data, never only training data.",
                "Features (X) are inputs; Target/Label (y) is what we predict.",
            ],
            [
                _q("mcq", "Predicting house prices in rupees from area and location is an example of:", "Supervised Regression", "House price is a continuous numeric target with labeled training examples.", "Continuous target + labels.", "ML Paradigms", "basics", ["Unsupervised Clustering", "Supervised Regression", "Supervised Classification", "Reinforcement Learning"]),
                _q("short_answer", "Give a simple example of supervised machine learning and name its input and label.", "Spam email detection: inputs are email text/features and labels are 'spam' or 'not spam' provided in training data.", "Any labeled dataset used to predict known outcomes qualifies.", "Mention labeled training examples.", "Supervised Learning", "basics"),
                _q("mcq", "Why do we split data into training and test sets?", "To measure how well the model generalizes to unseen data", "Testing on training data hides overfitting; held-out test sets estimate real-world performance.", "Generalization check.", "Validation", "basics", ["To double dataset size", "To measure how well the model generalizes to unseen data", "To delete missing rows", "To speed up Excel"]),
                _q("predict_output", "With 1,000 samples and `test_size=0.2`, how many samples are in X_train?", "800", "20% (200) go to test, leaving 80% (800) for training.", "80% of 1000.", "Train/Test Split", "basics", code_snippet="train_test_split(X, y, test_size=0.2)  # len(X) = 1000"),
                _q("write_code", "Write a scikit-learn snippet to fit a LinearRegression model on X_train, y_train and predict X_test.", "from sklearn.linear_model import LinearRegression\nmodel = LinearRegression()\nmodel.fit(X_train, y_train)\npreds = model.predict(X_test)", "Scikit-learn estimators share a uniform .fit() and .predict() API.", "Instantiate LinearRegression(), call .fit(), then .predict().", "Scikit-Learn", "basics"),
            ],
        ),
        2: _lvl(
            "ML Intermediate: Overfitting, Metrics & Regularization",
            "Overfitting happens when a model memorizes training noise (high train score, low test score). Use precision/recall/F1 for imbalanced classification, RMSE/MAE for regression, and L1/L2 regularization or cross-validation to prevent overfitting.",
            "F1 = 2 * (Precision * Recall) / (Precision + Recall)",
            [
                "Accuracy misleads on imbalanced datasets (e.g., 99% non-fraud).",
                "Precision = TP/(TP+FP); Recall = TP/(TP+FN).",
                "Always fit scalers/encoders on training data only to avoid data leakage.",
            ],
            [
                _q("mcq", "A fraud detector achieves 99% accuracy by predicting 'Not Fraud' for every transaction when 1% are fraud. Which metric exposes this issue?", "Recall / F1-Score", "Recall on the minority fraud class will be 0%, showing the model detects zero fraud cases.", "Minority-class detection metric.", "Evaluation Metrics", "intermediate", ["Training Accuracy", "Recall / F1-Score", "Dataset Size", "Epoch Count"]),
                _q("short_answer", "What is data leakage when using StandardScaler with train_test_split?", "Fitting StandardScaler on the entire dataset before splitting leaks test-set mean and variance into training; always call fit_transform on X_train and transform only on X_test.", "Preprocessing parameters must come strictly from training data.", "Fit on train only, transform test.", "Data Leakage", "intermediate"),
                _q("mcq", "Which symptom indicates overfitting?", "Very high training accuracy but much lower validation/test accuracy", "Overfitting captures training noise instead of generalizable signal.", "Train >> Test.", "Bias-Variance", "intermediate", ["Low training and low test accuracy", "Very high training accuracy but much lower validation/test accuracy", "Fast training speed", "Equal train and test accuracy"]),
                _q("predict_output", "Given TP=40, FP=10, FN=10, what is Precision?", "0.8", "Precision = TP / (TP + FP) = 40 / (40 + 10) = 0.8.", "TP / (TP + FP).", "Classification Metrics", "intermediate", code_snippet="TP = 40, FP = 10, FN = 10\nPrecision = TP / (TP + FP)"),
                _q("write_code", "Write Python code computing 5-fold cross_val_score for a classifier `clf` on X, y.", "from sklearn.model_selection import cross_val_score\nscores = cross_val_score(clf, X, y, cv=5)\nprint(scores.mean())", "cross_val_score automates k-fold splits and returns validation scores per fold.", "Use cross_val_score(clf, X, y, cv=5).", "Cross-Validation", "intermediate"),
            ],
        ),
        3: _lvl(
            "ML Interview Level: Bias-Variance, Ensembles & Gradient Descent",
            "AI/ML interviews test bias-variance trade-offs, L1 (Lasso -> sparsity) vs L2 (Ridge -> weight decay), bagging (Random Forest reduces variance) vs boosting (XGBoost/LightGBM reduces bias), and gradient descent convergence.",
            "Random Forest = Bagging (parallel trees, lowers variance)\nXGBoost = Boosting (sequential residual trees, lowers bias)",
            [
                "L1 regularization drives weak feature weights to zero (feature selection).",
                "Bagging trains trees independently on bootstrap samples; boosting corrects prior errors.",
                "Too large a learning rate in gradient descent causes divergence.",
            ],
            [
                _q("mcq", "Which regularization penalty tends to produce sparse weights (setting irrelevant features to exact zero)?", "L1 (Lasso)", "The diamond-shaped L1 constraint corners encourage exact zero coefficients.", "Lasso = sparsity.", "Regularization", "company_level", ["L1 (Lasso)", "L2 (Ridge)", "Dropout", "BatchNorm"]),
                _q("short_answer", "Compare Bagging (Random Forest) vs Boosting (Gradient Boosting) in terms of bias and variance.", "Bagging trains independent models in parallel on bootstrapped subsets to reduce variance; boosting trains models sequentially where each corrects previous errors to reduce bias.", "Parallel variance reduction vs sequential bias reduction.", "Parallel/variance vs sequential/bias.", "Ensemble Methods", "company_level"),
                _q("mcq", "What happens in Gradient Descent if the learning rate is set far too high?", "Loss oscillates or diverges instead of converging", "Overshooting the minimum prevents gradient descent from settling.", "Step size too big.", "Optimization", "company_level", ["Model guarantees global optimum", "Loss oscillates or diverges instead of converging", "Dataset shrinks", "Training becomes L1 regularized"]),
                _q("short_answer", "Why don't tree-based models (Decision Trees, Random Forests) require feature scaling like SVM or KNN?", "Trees split on monotonic feature thresholds independently, whereas distance-based or gradient-based models depend directly on feature magnitudes.", "Thresholds are scale-invariant.", "Threshold splits vs distances.", "Feature Engineering", "company_level"),
                _q("write_code", "Write a scikit-learn Pipeline chaining StandardScaler and LogisticRegression.", "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LogisticRegression\n\npipe = Pipeline([\n    ('scaler', StandardScaler()),\n    ('clf', LogisticRegression())\n])", "Pipelines prevent leakage by fitting transformations only on each training fold.", "Use Pipeline([('scaler', StandardScaler()), ('clf', LogisticRegression())]).", "ML Pipelines", "company_level"),
            ],
        ),
    },
    "pandas": {
        1: _lvl(
            "Pandas Basics: Series, DataFrames & Inspection",
            "Pandas provides Series (1D labeled array) and DataFrame (2D labeled table). Load CSVs with pd.read_csv(), inspect rows with .head()/.info()/.describe(), and filter rows using boolean masks.",
            "import pandas as pd\ndf = pd.DataFrame({'name': ['A', 'B'], 'score': [85, 92]})\nprint(df[df['score'] > 88])",
            [
                "DataFrame columns are Pandas Series sharing a row index.",
                "Use .loc for label-based indexing and .iloc for integer-position indexing.",
                "Combine boolean conditions with & and | wrapped in parentheses.",
            ],
            [
                _q("mcq", "What is a Pandas DataFrame?", "A 2-dimensional labeled table with rows and columns", "DataFrames resemble spreadsheets or SQL tables with labeled axes.", "2D labeled table.", "Core Structures", "basics", ["A 3D tensor", "A 2-dimensional labeled table with rows and columns", "A SQL database engine", "A web server"]),
                _q("mcq", "Which accessor selects rows and columns by integer position?", ".iloc", "iloc uses integer positions (0-based), while loc uses row/column labels.", "i = integer location.", "Indexing", "basics", [".loc", ".iloc", ".ix", ".at_label"]),
                _q("predict_output", "What does `df['a'].sum()` return for `df = pd.DataFrame({'a': [2, 4, 6]})`?", "12", "Series.sum() sums numeric values (2 + 4 + 6 = 12).", "Sum of column a.", "Aggregations", "basics", code_snippet="import pandas as pd\ndf = pd.DataFrame({'a': [2, 4, 6]})\nprint(df['a'].sum())"),
                _q("short_answer", "What is the difference between `df.loc[0:2]` and `df.iloc[0:2]`?", "df.loc[0:2] is label-inclusive (includes label 2 if present), whereas df.iloc[0:2] is position-exclusive (returns rows 0 and 1 only).", "Classic Python vs label slicing distinction.", "Inclusive labels vs exclusive integer end.", "loc vs iloc", "basics"),
                _q("write_code", "Write a Pandas expression to filter rows in `df` where `age >= 21` and `city == 'Pune'`.", "df[(df['age'] >= 21) & (df['city'] == 'Pune')]", "Element-wise boolean masks use & with parentheses around each comparison.", "Wrap each condition in parentheses and join with &.", "Filtering", "basics"),
            ],
        ),
        2: _lvl(
            "Pandas Intermediate: Missing Values, GroupBy & Merge",
            "Data cleaning relies on isna(), dropna(), and fillna() for missing values. Aggregation uses groupby(), and combining tables uses pd.merge() (SQL-like joins).",
            "df['salary'] = df['salary'].fillna(df['salary'].median())\ndf.groupby('dept')['salary'].mean()",
            [
                "fillna() replaces NaNs without dropping rows.",
                "groupby().agg() computes multiple summary metrics at once.",
                "pd.merge(left, right, on='id', how='left') mirrors SQL joins.",
            ],
            [
                _q("mcq", "Which Pandas method replaces missing NaN values with a specified value like 0 or column mean?", "fillna()", "fillna() imputes NaNs while dropna() removes rows/columns containing NaNs.", "Fill vs Drop.", "Missing Data", "intermediate", ["dropna()", "fillna()", "isna()", "replace_all()"]),
                _q("predict_output", "What does this groupby snippet print?", "IT    150\nHR     80", "groupby('dept')['sales'].sum() sums sales per unique department.", "Sum per department.", "GroupBy", "intermediate", code_snippet="df = pd.DataFrame({'dept': ['IT', 'IT', 'HR'], 'sales': [100, 50, 80]})\nprint(df.groupby('dept')['sales'].sum())"),
                _q("short_answer", "When should you use `pd.merge()` instead of `pd.concat()`?", "Use pd.merge() to join DataFrames on matching key columns (like SQL JOIN), and pd.concat() to stack DataFrames vertically or horizontally by axis.", "Key-based relational join vs stacking.", "Relational key join vs stacking.", "Combining DataFrames", "intermediate"),
                _q("mcq", "What does `df.drop_duplicates(subset=['email'])` do?", "Keeps only one row per unique email value", "Specifying subset checks uniqueness only on the chosen column(s).", "Deduplicate by column.", "Cleaning", "intermediate", ["Deletes the email column", "Keeps only one row per unique email value", "Sorts emails A-Z", "Converts emails to lowercase"]),
                _q("write_code", "Write Pandas code to group `orders` by `'customer_id'` and compute total `'amount'` and order count.", "orders.groupby('customer_id')['amount'].agg(['sum', 'count'])", "Passing a list of aggregation names to .agg() produces clean summary columns.", "Use groupby('customer_id')['amount'].agg(['sum', 'count']).", "GroupBy Aggregation", "intermediate"),
            ],
        ),
        3: _lvl(
            "Pandas Interview Level: Vectorization, Apply & Memory Optimization",
            "Data Analyst / AI interviews test avoiding slow Python loops (iterrows) in favor of vectorized NumPy/Pandas ops, SettingWithCopyWarning (.loc assignment), and memory reduction via categoricals/downcasting.",
            "# Avoid iterrows() for math; vectorize instead:\ndf['total'] = df['price'] * df['qty']",
            [
                "Vectorized operations run in compiled C/NumPy and are 10x-100x faster than iterrows().",
                "Assign via df.loc[mask, 'col'] = val to avoid SettingWithCopyWarning.",
                "Use category dtype for repeated low-cardinality string columns to save RAM.",
            ],
            [
                _q("mcq", "Why should `df.iterrows()` generally be avoided for numeric transformations on large DataFrames?", "It creates a Python Series per row and runs slow Python loops instead of vectorized C operations", "Vectorized arithmetic or np.where runs orders of magnitude faster.", "Python loop overhead vs C vectorization.", "Performance", "company_level", ["It deletes NaNs automatically", "It creates a Python Series per row and runs slow Python loops instead of vectorized C operations", "It only works on 10 rows", "It converts ints to strings"]),
                _q("short_answer", "What causes Pandas' SettingWithCopyWarning and how do you fix it?", "Assigning to a chained slice like `df[df['x'] > 0]['y'] = 1` may modify a copy instead of df; fix by using `df.loc[df['x'] > 0, 'y'] = 1` or `.copy()` explicitly.", "Single-step .loc indexing guarantees modifying the original DataFrame.", "Chained indexing -> use df.loc[mask, col].", "Chained Indexing", "company_level"),
                _q("mcq", "Which dtype cuts memory dramatically for a column of 1 million rows containing only 5 country names?", "category", "Categorical encoding stores integer codes plus a small lookup table of unique categories.", "Repeated strings -> category.", "Memory Tuning", "company_level", ["object", "category", "float64", "datetime64"]),
                _q("predict_output", "What does `df['x'].transform('mean')` return relative to `df`?", "A Series with the exact same length as df containing each group's mean", "transform() broadcasts group-level aggregates back to every original row index.", "Same length as original df.", "Transform vs Agg", "company_level", code_snippet="df = pd.DataFrame({'g': ['A', 'A', 'B'], 'x': [10, 20, 30]})\ndf.groupby('g')['x'].transform('mean')"),
                _q("write_code", "Write a vectorized Pandas/NumPy assignment setting `df['tier']` to `'High'` where `df['score'] >= 80`, else `'Standard'`.", "import numpy as np\ndf['tier'] = np.where(df['score'] >= 80, 'High', 'Standard')", "np.where evaluates conditional branching across entire arrays without Python loops.", "Use np.where(condition, 'High', 'Standard').", "Vectorized Logic", "company_level"),
            ],
        ),
    },
    "statistics": {
        1: _lvl(
            "Statistics Basics: Mean, Median, Mode & Spread",
            "Descriptive statistics summarize datasets. Mean is the arithmetic average (sensitive to outliers), Median is the middle value (robust to outliers), and Standard Deviation measures how spread out values are around the mean.",
            "data = [10, 12, 14, 15, 100]\n# Mean = 30.2 (pulled by 100), Median = 14 (robust)",
            [
                "Use median instead of mean for skewed distributions like salaries or house prices.",
                "Variance = average squared deviation from the mean; Std Dev = sqrt(Variance).",
                "IQR (Q3 - Q1) measures middle-50% spread robustly.",
            ],
            [
                _q("mcq", "Which measure of central tendency is least affected by extreme outliers?", "Median", "Sorting values and picking the middle leaves the median stable even if max jumps 100x.", "Middle value.", "Central Tendency", "basics", ["Mean", "Median", "Range", "Variance"]),
                _q("short_answer", "Explain the difference between mean and median and when to prefer median.", "Mean is the sum divided by count; median is the middle sorted value. Prefer median on skewed data with outliers (e.g., income) because outliers pull the mean.", "Skewed data -> median.", "Sum/count vs middle value; skewed data.", "Mean vs Median", "basics"),
                _q("predict_output", "What is the median of [4, 10, 2, 8]?", "6.0", "Sorted: [2, 4, 8, 10]. For an even count, median is the average of the two middle values: (4 + 8) / 2 = 6.0.", "Sort first, then average middle two.", "Median Calculation", "basics", code_snippet="values = [4, 10, 2, 8]"),
                _q("mcq", "Standard deviation is the square root of:", "Variance", "Taking the square root brings variance back into the original data units.", "Sqrt of variance.", "Dispersion", "basics", ["Mean", "Median", "Variance", "Correlation"]),
                _q("write_code", "Write a Python function mean(nums) returning the arithmetic average of a non-empty list.", "def mean(nums):\n    return sum(nums) / len(nums)", "Dividing sum(nums) by len(nums) computes the arithmetic mean.", "Use sum(nums) / len(nums).", "Descriptive Stats", "basics"),
            ],
        ),
        2: _lvl(
            "Statistics Intermediate: Probability, Normal Distribution & Correlation",
            "Probability quantifies uncertainty. The Normal (Gaussian) distribution follows the 68-95-99.7 rule within 1, 2, and 3 standard deviations. Pearson correlation r (-1 to +1) measures linear association, not causation.",
            "z = (x - mu) / sigma  # Z-score standardizes how many std devs x is from mean",
            [
                "Empirical Rule: ~68% within ±1 sigma, ~95% within ±2 sigma, ~99.7% within ±3 sigma.",
                "Correlation r near 0 means no linear relationship (a nonlinear one may still exist).",
                "Correlation does not imply causation due to possible confounding variables.",
            ],
            [
                _q("mcq", "In a Normal distribution, roughly what percentage of values fall within ±2 standard deviations of the mean?", "95%", "The 68-95-99.7 empirical rule gives ~95% within ±2 sigma.", "68 - 95 - 99.7 rule.", "Normal Distribution", "intermediate", ["50%", "68%", "95%", "99.7%"]),
                _q("short_answer", "Give a clear example explaining why 'correlation does not imply causation'.", "Ice cream sales and drowning incidents rise together in summer; warm weather is a confounding factor driving both rather than ice cream causing drownings.", "Mention confounding variables.", "Confounding third variable.", "Correlation", "intermediate"),
                _q("predict_output", "A score is 85, mean is 75, and std dev is 5. What is its Z-score?", "2.0", "z = (85 - 75) / 5 = 10 / 5 = 2.0 standard deviations above the mean.", "(x - mean) / std.", "Z-Score", "intermediate", code_snippet="x = 85; mu = 75; sigma = 5\nz = (x - mu) / sigma"),
                _q("mcq", "What range of values can Pearson's correlation coefficient r take?", "-1 to +1", "-1 is perfect negative linear correlation, 0 is none, +1 is perfect positive linear correlation.", "Bounded between -1 and +1.", "Correlation", "intermediate", ["0 to 1", "-1 to +1", "0 to 100", "-infinity to +infinity"]),
                _q("write_code", "Write a Python expression computing the Z-score list for values `xs` given `mu` and `sigma`.", "[ (x - mu) / sigma for x in xs ]", "Subtracting mean and dividing by standard deviation standardizes every value.", "Use list comprehension (x - mu) / sigma.", "Standardization", "intermediate"),
            ],
        ),
        3: _lvl(
            "Statistics Interview Level: Hypothesis Testing, p-value & CLT",
            "Data/AI interviews test the Central Limit Theorem (sample means approach Normal as n grows), Null vs Alternative hypotheses, p-value interpretation (probability of observing data at least as extreme assuming H0 is true), and Type I/II errors.",
            "If p-value < alpha (e.g. 0.05): reject H0 (statistically significant).\nType I Error = False Positive (rejecting true H0).",
            [
                "p-value is NOT the probability that H0 is true.",
                "CLT lets us run z/t-tests on sample means even when raw data isn't normal.",
                "Type I error = false positive (alpha); Type II error = false negative (beta).",
            ],
            [
                _q("mcq", "If alpha = 0.05 and your A/B test yields p-value = 0.018, what is the standard decision?", "Reject the null hypothesis H0", "Since p (0.018) < alpha (0.05), the observed difference is statistically significant.", "p < alpha -> reject H0.", "Hypothesis Testing", "company_level", ["Accept H0 as proven 100% true", "Reject the null hypothesis H0", "Increase sample bias", "Discard the test"]),
                _q("short_answer", "What is a Type I error vs a Type II error?", "Type I (false positive) rejects a true null hypothesis (probability alpha); Type II (false negative) fails to reject a false null hypothesis (probability beta).", "Think false alarm vs missed detection.", "False positive vs false negative.", "Error Types", "company_level"),
                _q("mcq", "What does the Central Limit Theorem (CLT) state?", "The distribution of sample means approaches a Normal distribution as sample size n grows large, regardless of population shape", "CLT underpins confidence intervals and hypothesis tests on sample means.", "Sample means -> Normal.", "CLT", "company_level", ["All raw data is naturally Normal", "The distribution of sample means approaches a Normal distribution as sample size n grows large, regardless of population shape", "Variance always equals zero", "Median always equals mean"]),
                _q("short_answer", "Why is it wrong to say 'p = 0.03 means there is a 3% chance the null hypothesis is true'?", "A p-value assumes H0 is true and measures how likely data at least as extreme as yours would appear by chance — it is P(data | H0), not P(H0 | data).", "P(data | H0) != P(H0 | data).", "Conditional probability direction.", "p-value Meaning", "company_level"),
                _q("write_code", "Write a SciPy snippet running an independent two-sample t-test on `group_a` and `group_b`.", "from scipy import stats\nt_stat, p_value = stats.ttest_ind(group_a, group_b)", "scipy.stats.ttest_ind compares the means of two independent samples.", "Use stats.ttest_ind(group_a, group_b).", "A/B Testing", "company_level"),
            ],
        ),
    },
}
