import os
import asyncio
from app.services.rag_service import process_chat_query

os.environ["GEMINI_API_KEY"] = "DUMMY_KEY" # In reality, we just want to see if retrieval works, or if we have a real key, use it.
# Actually we can mock the LLM call or just print the retrieved context.
def test():
    queries = [
        "What should I do for severe bleeding?",
        "How do I perform CPR?",
        "What should I do if someone has asthma?",
        "How do I bake a cake?"
    ]
    for q in queries:
        print(f"\n--- QUERY: {q} ---")
        try:
            # We'll just print the search results part by mocking get_llm_client to avoid needing real API key during automated test
            import app.services.rag_service
            original_client = app.services.rag_service.get_llm_client
            
            class MockResponse:
                class Choice:
                    class Message:
                        content = "Mocked LLM answer based on evidence."
                    message = Message()
                choices = [Choice()]
            class MockChat:
                class Completions:
                    def create(self, **kwargs):
                        # Verify we get the evidence
                        msgs = kwargs.get('messages')
                        sys_msg = msgs[0]['content']
                        print("Evidence length:", len(sys_msg))
                        return MockResponse()
                completions = Completions()
            class MockClient:
                chat = MockChat()
                
            app.services.rag_service.get_llm_client = lambda: MockClient()
            
            res = process_chat_query(q)
            print("Answer:", res['answer'])
            print("Sources:", [s['section'] for s in res['sources']])
            print("Images:", [i['path'] for i in res['images']])
            
            app.services.rag_service.get_llm_client = original_client
        except Exception as e:
            print("Error:", e)

if __name__ == "__main__":
    test()
