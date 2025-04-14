from googleapiclient.discovery import build
from config import settings

def get_google_search_results(query: str, num_results: int = 5):
    try:
        service = build(
            "customsearch", "v1",
            developerKey=settings.GOOGLE_API_KEY
        )
        
        result = service.cse().list(
            q=query,
            cx=settings.GOOGLE_CSE_ID,
            num=num_results
        ).execute()
        
        return result.get('items', [])
    except Exception as e:
        print(f"Error in Google Search: {str(e)}")
        return [] 
 