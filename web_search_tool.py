import warnings
from ddgs import DDGS

# Filter out potential warnings
warnings.filterwarnings("ignore")

def web_search(query: str) -> list:
    """
    Performs a web search using DuckDuckGo and returns the top 5 snippets.
    """
    snippets = []
    try:
        # Use DDGS for a lightweight search interaction
        with DDGS() as ddgs:
            # results is a generator or list depending on version
            results = ddgs.text(query, max_results=5)
            for r in results:
                snippet = r.get('body', '')
                if snippet:
                    snippets.append(snippet)
                    if len(snippets) >= 5:
                        break
    except Exception as e:
        # Silently handle errors to prevent crashes as requested
        # print(f"Search Log: Error occurred: {e}") 
        pass
    
    return snippets

# --- TEST BLOCK ---
if __name__ == "__main__":
    query = "Start date of Iran war"
    print(web_search(query))
