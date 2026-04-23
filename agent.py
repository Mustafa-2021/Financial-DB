import json
import re
import ollama
from connect import run_sql, format_result
from web_search_tool import web_search

def rank_and_filter_snippets(query: str, snippets: list) -> list:
    if not snippets: return []
    query_words = set(re.findall(r'\w+', query.lower()))
    seen = set()
    scored_snippets = []
    for s in snippets:
        clean_s = s.strip().lower()
        if clean_s in seen: continue
        seen.add(clean_s)
        snippet_words = set(re.findall(r'\w+', clean_s))
        score = len(query_words.intersection(snippet_words))
        scored_snippets.append((score, s))
    scored_snippets.sort(key=lambda x: x[0], reverse=True)
    return [s for score, s in scored_snippets]

def smart_orchestrator(question: str) -> dict:
    """
    The Single Smart Brain. Generates category, SQL, and web intent in one JSON.
    """
    # Clean up the question to remove tricky characters like en-dashes
    clean_question = question.replace('–', '-').replace('—', '-')
    
    prompt = f"""
    You are a Senior Financial AI. Analyze the question and return a JSON orchestration plan.
    
    User Question: "{clean_question}"
    
    Database Table: `trial_balance`
    Columns:
    - fy_end (int): Year end (e.g. 2017)
    - account_name (text): Account name.
    - closing_balance, dr_amount, cr_amount, net_opening (numeric)
    - ledger_grouping (text): Category (e.g. LAND, SALES)
    - classification_assests_and_liabilities (text): e.g. ASSETS
    - types_of_assests_and_liabilities (text): e.g. FIXED ASSETS

    Return JSON:
    {{
      "category": "SQL", "WEB", or "BOTH",
      "sql_query": "Complete valid PostgreSQL query",
      "web_query": "Optional search term"
    }}

    Rules:
    - Fiscal ranges (e.g. 2016-17) -> use fy_end = 2017.
    - Highest/Lowest -> Order by and limit 1.
    - Use ILIKE for text matching.
    - If comparing Debit vs Credit, select both as separate SUM columns.
    """
    
    try:
        response = ollama.chat(
            model='llama3.1',
            messages=[{"role": "user", "content": prompt}],
            format='json'
        )
        content = response['message']['content']
        return json.loads(content)
    except Exception as e:
        print(f"Orchestration Error: {e}")
        # Fallback plan
        return {"category": "BOTH", "sql_query": None, "web_query": clean_question}

def process_query(question: str):
    print(f"\n--- BRAIN: Processing Query ---")
    plan = smart_orchestrator(question)
    
    category = str(plan.get("category", "BOTH")).upper()
    sql_query = plan.get("sql_query")
    web_query = plan.get("web_query")
    
    print(f"Logic: Category={category}, SQL={sql_query is not None}")

    sql_result = ""
    web_results = ""

    if category in ["SQL", "BOTH"] and sql_query:
        try:
            raw_data, colnames = run_sql(sql_query)
            sql_result = format_result(raw_data, colnames)
        except Exception as e:
            sql_result = f"DB Error: {e}"

    if category in ["WEB", "BOTH"] and web_query:
        try:
            print(f"Searching Web...")
            raw_web = web_search(web_query)
            refined_web = rank_and_filter_snippets(web_query, raw_web)
            web_results = "\n".join([f"- {s}" for s in refined_web[:3]])
        except Exception as e:
            web_results = f"Web Error: {e}"

    synthesis_prompt = f"""
    You are a Senior Financial Analyst. 
    Question: {question}
    Internal Records: {sql_result if sql_result else "No data found."}
    Web Context: {web_results if web_results else "None"}
    
    Instruction:
    Provide a professional answer. If SQL data exists, use it as the source of truth. 
    Start with "[Routing: {category}]".
    """
    
    try:
        response = ollama.chat(model='llama3.1', messages=[{"role": "user", "content": synthesis_prompt}])
        return response['message']['content']
    except Exception as e:
        return f"Synthesis Error: {e}"

if __name__ == "__main__":
    q = "What is the net movement in fixed assets during FY 2016–17?"
    print(process_query(q))
