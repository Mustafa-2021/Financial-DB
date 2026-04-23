import ollama

def clean_sql(sql):
    sql = sql.strip()

    if "```" in sql:
        # Handle cases where LLM might include markdown
        parts = sql.split("```")
        if len(parts) > 1:
            sql = parts[1]
            if sql.startswith("sql"):
                sql = sql[3:]

    return sql.strip()

def generate_sql(question):
    prompt = f"""
You are an expert PostgreSQL query generator.

Table: trial_balance

Columns:
- fy_start (int)
- fy_end (int)
- classification_assests_and_liabilities (text)
- types_of_assests_and_liabilities (text)
- ledger_grouping (text)
- account_code (text)
- account_name (text)
- net_opening (numeric)
- dr_amount (numeric)
- cr_amount (numeric)
- closing_balance (numeric)

- ONLY return a SQL query.
- If the question is a greeting (e.g., hi, hello, etc.), return:
  SELECT 'I am trained to answer on finance related queries.'
- If the question is NOT related to the database or is too vague/gibberish, return:
  SELECT 'I do not have enough information to answer that question.'
- Always use closing_balance for final values (DO NOT calculate manually)
- For "vs" or "comparison" questions, return multiple columns AND the difference (e.g., SELECT sum1, sum2, sum1-sum2)
- classification_assests_and_liabilities values are:
  'REVENUE', 'EXPENDITURE', 'ASSETS', 'LIABILITIES', 'SUNDRY DEBTORS', 'SUNDRY CREDITORS'
- Turnover = -SUM(closing_balance) WHERE classification_assests_and_liabilities = 'REVENUE'
- Use fy_end for year filtering
- Use ILIKE with % for text search
- Use COALESCE(SUM(...), 0) to avoid NULL results
- Never use aggregate functions (SUM, COUNT, etc.) in a WHERE clause.
- Return a single valid PostgreSQL query (e.g., use GROUP BY ROLLUP(...) instead of WITH ROLLUP).
- CRITICAL: Ignore external event keywords (e.g., 'war', 'impact', 'news', 'economic'). Only use financial keywords (e.g., 'sales', 'revenue', 'assets') for the SQL search.

Examples:

Question: Total assets for 2017
SQL:
SELECT COALESCE(SUM(closing_balance), 0)
FROM trial_balance
WHERE fy_end = 2017
AND classification_assests_and_liabilities = 'ASSETS';

Question: Balance of land account
SQL:
SELECT COALESCE(SUM(closing_balance), 0)
FROM trial_balance
WHERE account_name ILIKE '%land%';

Question: hi
SQL:
SELECT 'I am trained to answer on finance related queries.';

Question: what are you doing?
SQL:
SELECT 'I do not have enough information to answer that question.';

Question: What is the total turnover for 2017?
SQL:
SELECT COALESCE(-SUM(closing_balance), 0)
FROM trial_balance
WHERE fy_end = 2017
AND classification_assests_and_liabilities = 'REVENUE';

Question: Debit vs Credit for 2018
SQL:
SELECT 
    SUM(dr_amount) AS total_debit, 
    SUM(cr_amount) AS total_credit,
    SUM(dr_amount) - SUM(cr_amount) AS difference
FROM trial_balance
WHERE fy_end = 2018;

Question: Are there any accounts where the balance doesn't match?
SQL:
SELECT account_name, closing_balance
FROM trial_balance
WHERE net_opening + dr_amount - cr_amount != closing_balance;

---

Now generate SQL for:

Question: {question}
"""

    response = ollama.chat(
        model='llama3.1',
        messages=[{"role": "user", "content": prompt}]
    )

    sql = response['message']['content']

    return clean_sql(sql)