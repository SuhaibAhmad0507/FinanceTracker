# Finance Tracker

A web-based personal Finance Tracker developed using Python, Flask, and SQLite. It allows users to record income and expenses, organize transactions, monitor their financial balance, and manage monthly spending budgets.

## Project Information

- **Course:** Software Construction and Development (SCD)
- **Project Type:** Semester Project
- **Language:** Python
- **Framework:** Flask
- **Database:** SQLite

## Team Members

| Name | Roll Number | GitHub |
|---|---:|---|
| Suhaib Ahmad | 42 | [SuhaibAhmad0507](https://github.com/SuhaibAhmad0507) |
| Muhammad Rehan Khan | 31 | [DevRehan5599](https://github.com/DevRehan5599) |
| Maaz Khan | 21 | [Maaz-Khann](https://github.com/Maaz-Khann) |

## Features

- Record income and expenses.
- Categorize financial transactions.
- View and search transaction history.
- Calculate current balance.
- View income and expense summaries.
- Set monthly spending budgets by category.
- Track spending against budget limits.
- Receive alerts when spending exceeds a budget.

## Technology Stack

- **Backend:** Python and Flask
- **Frontend:** HTML, CSS, and Bootstrap
- **Database:** SQLite
- **Version Control:** Git and GitHub

## Project Structure

```text
FinanceTracker/
├── app.py
├── features.py
├── requirements.txt
├── README.md
├── .gitignore
├── docs/
│   ├── Requirements Document.pdf
│   └── design-document.md
└── templates/
    └── index.html
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/SuhaibAhmad0507/FinanceTracker.git
```

### 2. Navigate to the project directory

```bash
cd FinanceTracker
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

Activate it using Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python app.py
```

### 6. Open the application

Visit the following address in your browser:

**http://127.0.0.1:5000**

## Database

The application uses SQLite for local data storage. Its database contains three main tables:

- **categories:** Stores income and expense categories.
- **transactions:** Stores transaction details, amounts, dates, and descriptions.
- **budgets:** Stores monthly spending limits for individual categories.

Financial amounts are stored internally as integer paisa to avoid floating-point precision problems when handling currency.

The database is initialized automatically when the application starts.

## Project Scope

This is a single-user application designed for local use. Transactions are entered manually and stored in a local SQLite database.

Bank integration, automatic bank imports, online payments, cloud synchronization, and multi-user functionality are outside the current project scope.