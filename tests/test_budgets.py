"""Tests for budget management, spending summaries, and budget alerts."""

from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import app as finance_app
import features

TEST_DATABASE = BASE_DIR / "test_budget_features.db"


def reset_test_database():
    """Recreate a clean test database with the budgets table."""
    TEST_DATABASE.unlink(missing_ok=True)
    finance_app.DATABASE = TEST_DATABASE
    features.DATABASE = TEST_DATABASE

    finance_app.initialize_database()

    connection = finance_app.get_db_connection()
    features.initialize_budget_table(connection)
    connection.commit()
    connection.close()


def get_category_id(name, category_type):
    connection = finance_app.get_db_connection()
    category = connection.execute(
        "SELECT id FROM categories WHERE name = ? AND type = ?",
        (name, category_type)
    ).fetchone()
    connection.close()
    return category["id"]


def expect_value_error(action, description):
    try:
        action()
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError: {description}")


def test_budget_table_and_creation():
    print("\nBudget table and creation")
    reset_test_database()

    connection = finance_app.get_db_connection()
    columns = [
        row["name"]
        for row in connection.execute("PRAGMA table_info(budgets)").fetchall()
    ]
    connection.close()
    assert columns == [
        "id", "category_id", "amount_limit_paisa", "month", "year"
    ]

    food_id = get_category_id("Food", "expense")
    groceries_id = get_category_id("Groceries", "expense")

    food_budget_id = features.create_budget(food_id, "20000", 12, 2026)
    groceries_budget_id = features.create_budget(
        groceries_id, "15000.50", 12, 2026
    )
    january_food_budget_id = features.create_budget(food_id, "10000", 1, 2027)

    assert food_budget_id == 1
    assert groceries_budget_id == 2
    assert january_food_budget_id == 3

    print("Budget table and creation passed!")


def test_retrieve_and_filter_budgets():
    print("\nRetrieve and filter budgets")
    reset_test_database()

    food_id = get_category_id("Food", "expense")
    groceries_id = get_category_id("Groceries", "expense")

    food_budget_id = features.create_budget(food_id, "20000", 12, 2026)
    groceries_budget_id = features.create_budget(
        groceries_id, "15000.50", 12, 2026
    )
    january_budget_id = features.create_budget(food_id, "10000", 1, 2027)

    all_budgets = features.get_budgets()
    assert len(all_budgets) == 3
    assert set(all_budgets[0].keys()) == {
        "id", "category_id", "category", "amount_limit_paisa", "month", "year"
    }

    december_budgets = features.get_budgets(12, 2026)
    assert len(december_budgets) == 2
    assert [row["id"] for row in december_budgets] == [
        food_budget_id, groceries_budget_id
    ]
    assert december_budgets[0]["category"] == "Food"
    assert december_budgets[0]["amount_limit_paisa"] == 2000000
    assert december_budgets[0]["month"] == 12
    assert december_budgets[0]["year"] == 2026
    assert december_budgets[1]["amount_limit_paisa"] == 1500050

    assert len(features.get_budgets(month=1)) == 1
    assert features.get_budgets(month=1)[0]["id"] == january_budget_id
    assert len(features.get_budgets(year=2026)) == 2
    assert features.get_budgets(2, 2026) == []

    expect_value_error(
        lambda: features.get_budgets(13, 2026),
        "month above 12"
    )
    expect_value_error(
        lambda: features.get_budgets(0, 2026),
        "month below 1"
    )
    expect_value_error(
        lambda: features.get_budgets(12, 1999),
        "year below 2000"
    )

    print("Budget retrieval and filtering passed!")


def test_duplicate_and_invalid_budgets():
    print("\nDuplicate and invalid budgets")
    reset_test_database()

    food_id = get_category_id("Food", "expense")
    transport_id = get_category_id("Transport", "expense")
    salary_id = get_category_id("Salary", "income")

    features.create_budget(food_id, "20000", 12, 2026)

    expect_value_error(
        lambda: features.create_budget(food_id, "15000", 12, 2026),
        "duplicate category/month/year"
    )
    expect_value_error(
        lambda: features.create_budget(food_id, "15000", "12", "2026"),
        "duplicate with string month/year"
    )
    assert len(features.get_budgets(12, 2026)) == 1

    invalid_budget_calls = [
        (salary_id, "1000", 12, 2026),     # income category
        (9999, "1000", 12, 2026),          # nonexistent category
        ("abc", "1000", 12, 2026),         # non-numeric category id
        (transport_id, "0", 12, 2026),     # zero limit
        (transport_id, "-50", 12, 2026),   # negative limit
        (transport_id, "10.999", 12, 2026),  # more than 2 decimals
        (transport_id, "abc", 12, 2026),   # non-numeric limit
        (transport_id, "1000", 0, 2026),   # month too low
        (transport_id, "1000", 13, 2026),  # month too high
        (transport_id, "1000", "abc", 2026),
        (transport_id, "1000", 12, 1999),  # year too low
        (transport_id, "1000", 12, 2101),  # year too high
        (transport_id, "1000", 12, "abc"),
    ]

    for args in invalid_budget_calls:
        expect_value_error(
            lambda args=args: features.create_budget(*args),
            f"invalid budget input {args}"
        )

    assert len(features.get_budgets()) == 1
    assert features.get_budgets()[0]["category_id"] == food_id

    # The same category can have a budget in a different month.
    second_budget_id = features.create_budget(food_id, "12000", 1, 2027)
    assert second_budget_id == 2
    assert len(features.get_budgets()) == 2

    print("Duplicate and invalid budget checks passed!")


def test_update_budget():
    print("\nUpdate budget")
    reset_test_database()

    food_id = get_category_id("Food", "expense")
    budget_id = features.create_budget(food_id, "20000", 12, 2026)

    features.update_budget(budget_id, "25000.50")
    assert features.get_budgets(12, 2026)[0]["amount_limit_paisa"] == 2500050

    expect_value_error(
        lambda: features.update_budget(999, "1000"),
        "nonexistent budget"
    )
    expect_value_error(
        lambda: features.update_budget("abc", "1000"),
        "non-numeric budget id"
    )
    expect_value_error(
        lambda: features.update_budget(budget_id, "0"),
        "zero budget limit"
    )
    expect_value_error(
        lambda: features.update_budget(budget_id, "-10"),
        "negative budget limit"
    )
    expect_value_error(
        lambda: features.update_budget(budget_id, "1.234"),
        "too many decimal places"
    )
    expect_value_error(
        lambda: features.update_budget(budget_id, "abc"),
        "non-numeric budget limit"
    )

    assert features.get_budgets(12, 2026)[0]["amount_limit_paisa"] == 2500050

    finance_app.add_transaction(
        "expense", "15000", food_id, "2026-12-05", "Food"
    )
    assert features.calculate_remaining_budget(budget_id) == 1000050
    assert features.get_overspending_alerts(12, 2026) == []

    features.update_budget(budget_id, "10000")
    assert features.calculate_remaining_budget(budget_id) == -500000
    alerts = features.get_overspending_alerts(12, 2026)
    assert len(alerts) == 1
    assert alerts[0]["over_by_paisa"] == 500000

    print("Budget update passed!")


def test_spending_remaining_and_alerts():
    print("\nSpending, remaining budgets, summary, and alerts")
    reset_test_database()

    food_id = get_category_id("Food", "expense")
    groceries_id = get_category_id("Groceries", "expense")
    transport_id = get_category_id("Transport", "expense")
    entertainment_id = get_category_id("Entertainment", "expense")
    salary_id = get_category_id("Salary", "income")

    food_budget_id = features.create_budget(food_id, "20000", 12, 2026)
    groceries_budget_id = features.create_budget(
        groceries_id, "5000", 12, 2026
    )
    entertainment_budget_id = features.create_budget(
        entertainment_id, "1000", 12, 2026
    )
    january_food_budget_id = features.create_budget(food_id, "15000", 1, 2027)

    # December 2026 Food: 5000.00 + 16000.50 = 21000.50 (over by 1000.50)
    finance_app.add_transaction(
        "expense", "5000.00", food_id, "2026-12-01", "Lunch"
    )
    finance_app.add_transaction(
        "expense", "16000.50", food_id, "2026-12-15", "Dinner"
    )
    # Other months should not count toward December 2026.
    finance_app.add_transaction(
        "expense", "999.00", food_id, "2026-11-30", "November"
    )
    finance_app.add_transaction(
        "expense", "999.00", food_id, "2027-01-01", "January"
    )
    finance_app.add_transaction(
        "expense", "1100.00", food_id, "2027-01-05", "January"
    )
    # Groceries: 1200.25; Transport has spending but no budget.
    finance_app.add_transaction(
        "expense", "1200.25", groceries_id, "2026-12-05", "Market"
    )
    finance_app.add_transaction(
        "expense", "7000.00", transport_id, "2026-12-10", "Fuel"
    )
    # Income must not count as spending.
    finance_app.add_transaction(
        "income", "50000.00", salary_id, "2026-12-01", "Salary"
    )

    assert features.calculate_budget_spending(food_budget_id) == 2100050
    assert features.calculate_budget_spending(groceries_budget_id) == 120025
    assert features.calculate_budget_spending(entertainment_budget_id) == 0
    assert features.calculate_budget_spending(january_food_budget_id) == 209900

    assert features.calculate_remaining_budget(food_budget_id) == -100050
    assert features.calculate_remaining_budget(groceries_budget_id) == 379975
    assert features.calculate_remaining_budget(entertainment_budget_id) == 100000
    assert features.calculate_remaining_budget(january_food_budget_id) == 1290100

    expect_value_error(
        lambda: features.calculate_budget_spending(999),
        "spending for nonexistent budget"
    )
    expect_value_error(
        lambda: features.calculate_remaining_budget("abc"),
        "remaining for invalid budget id"
    )

    summary = features.get_spending_summary(12, 2026)
    assert [row["category"] for row in summary] == [
        "Entertainment", "Food", "Groceries", "Transport"
    ]

    summary_by_category = {row["category"]: row for row in summary}

    assert summary_by_category["Food"] == {
        "budget_id": food_budget_id,
        "category_id": food_id,
        "category": "Food",
        "month": 12,
        "year": 2026,
        "amount_limit_paisa": 2000000,
        "spent_paisa": 2100050,
        "remaining_paisa": -100050,
        "is_over_budget": True,
        "alert_message": (
            "Food budget exceeded by PKR 1,000.50 "
            "(limit PKR 20,000.00, spent PKR 21,000.50)."
        ),
    }
    assert summary_by_category["Groceries"]["remaining_paisa"] == 379975
    assert summary_by_category["Groceries"]["is_over_budget"] is False
    assert summary_by_category["Groceries"]["alert_message"] is None
    assert summary_by_category["Entertainment"]["spent_paisa"] == 0
    assert summary_by_category["Entertainment"]["remaining_paisa"] == 100000
    assert summary_by_category["Transport"] == {
        "budget_id": None,
        "category_id": transport_id,
        "category": "Transport",
        "month": 12,
        "year": 2026,
        "amount_limit_paisa": None,
        "spent_paisa": 700000,
        "remaining_paisa": None,
        "is_over_budget": False,
        "alert_message": None,
    }
    assert all(row["category"] != "Salary" for row in summary)

    alerts = features.get_overspending_alerts(12, 2026)
    assert alerts == [{
        "budget_id": food_budget_id,
        "category_id": food_id,
        "category": "Food",
        "month": 12,
        "year": 2026,
        "amount_limit_paisa": 2000000,
        "spent_paisa": 2100050,
        "over_by_paisa": 100050,
        "message": (
            "Food budget exceeded by PKR 1,000.50 "
            "(limit PKR 20,000.00, spent PKR 21,000.50)."
        ),
    }]

    # January 2027 Food is within budget: 2099.00 spent of 15000.00.
    january_summary = features.get_spending_summary(1, 2027)
    assert len(january_summary) == 1
    assert january_summary[0]["budget_id"] == january_food_budget_id
    assert january_summary[0]["spent_paisa"] == 209900
    assert january_summary[0]["remaining_paisa"] == 1290100
    assert january_summary[0]["is_over_budget"] is False
    assert features.get_overspending_alerts(1, 2027) == []

    # November 2026 has unbudgeted Food spending; no alerts exist.
    november_summary = features.get_spending_summary(11, 2026)
    assert len(november_summary) == 1
    assert november_summary[0]["category"] == "Food"
    assert november_summary[0]["budget_id"] is None
    assert november_summary[0]["spent_paisa"] == 99900
    assert features.get_overspending_alerts(11, 2026) == []

    expect_value_error(
        lambda: features.get_spending_summary(0, 2026),
        "summary with invalid month"
    )
    expect_value_error(
        lambda: features.get_spending_summary(12, 1999),
        "summary with invalid year"
    )
    expect_value_error(
        lambda: features.get_overspending_alerts(13, 2026),
        "alerts with invalid month"
    )
    expect_value_error(
        lambda: features.get_overspending_alerts(12, 2101),
        "alerts with invalid year"
    )

    print("Spending, remaining, summary, and alerts passed!")


def main():
    try:
        test_budget_table_and_creation()
        test_retrieve_and_filter_budgets()
        test_duplicate_and_invalid_budgets()
        test_update_budget()
        test_spending_remaining_and_alerts()
        print("\nAll budget tests passed!")
    finally:
        TEST_DATABASE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
