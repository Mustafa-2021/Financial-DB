import psycopg2
from decimal import Decimal

# --- DB CONNECTION ---
conn = psycopg2.connect(
    host="localhost",
    database="finance_ai",
    user="postgres",
    password="Mustafa@2002"
)

cursor = conn.cursor()


# --- SAFE SQL EXECUTION ---
def run_sql(query):
    try:
        cursor.execute(query)
        colnames = [desc[0] for desc in cursor.description] if cursor.description else []
        result = cursor.fetchall()
        return result, colnames
    except Exception as e:
        conn.rollback()   # 🔥 VERY IMPORTANT (prevents crash loop)
        raise e


# --- FORMAT OUTPUT ---
def format_result(result_data, colnames):
    if not result_data:
        return "No data found."
    
    formatted_rows = []
    for row in result_data:
        row_parts = []
        for i, val in enumerate(row):
            label = colnames[i] if i < len(colnames) else f"col_{i}"
            if val is None:
                row_parts.append(f"{label}: 0.00")
            elif isinstance(val, (int, float, Decimal)):
                row_parts.append(f"{label}: {val:,.2f}")
            else:
                row_parts.append(f"{label}: {str(val)}")
        formatted_rows.append(" | ".join(row_parts))
    
    return "\n".join(formatted_rows)