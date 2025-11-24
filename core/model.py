from langchain_groq import ChatGroq

def load_model():
    return ChatGroq(
        groq_api_key="YOUR_API_KEY",
        model_name="llama-3.3-70b-versatile",
        temperature=0
    )
