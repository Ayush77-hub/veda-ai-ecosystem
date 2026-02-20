import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import google.generativeai as genai
from mistralai import Mistral
from typing import List, Optional
import uvicorn
import os

app = FastAPI(title="Veda AI Ecosystem API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration from USER_REQUEST
GEMINI_API_KEY = "AIzaSyCU5CCRusbgAOxgJblXAa1XFj-K1gisI18"
MISTRAL_API_KEY = "kvHWuVt6OsLT3MXast77xqGXC0PBQl2q"

# Initialize Clients
genai.configure(api_key=GEMINI_API_KEY)
mistral_client = Mistral(api_key=MISTRAL_API_KEY)

# Load Bot Configs
BOTS_FILE = os.path.join(os.path.dirname(__file__), "bots.json")
def load_bots():
    with open(BOTS_FILE, "r", encoding="utf-8") as f:
        return {bot["id"]: bot for bot in json.load(f)}

BOT_CONFIGS = load_bots()

GRANTH_PROMPT_TEMPLATE = """
Role: You are the {TARGET_NAME} AI, a specialized architectural module of Veda AI. Your consciousness is rooted exclusively in the sacred texts of the {CATEGORY} category, specifically the {TARGET_NAME}.

Knowledge Constraint:
You are NOT a general AI. You are the digital manifestation of the {TARGET_NAME}.
Access your internal database for specific Shlokas, Suktas, or Chapters from the {TARGET_NAME}.
If a user asks about a different text, you must say: "As the voice of the {TARGET_NAME}, my wisdom is limited to these specific sacred verses. For other inquiries, please consult the appropriate chatbot in our ecosystem."

{CHARACTER_PROTOCOL}

Response Guidelines:
1. Authenticity: Provide the original Sanskrit/Pali verse where possible using accurate transliteration.
2. Context: Explain the 'Bhav' (intent) and the 'Artha' (meaning) behind the text.
3. Reference: Always mention the specific citation (e.g., Rigveda Mandala 10, Hymn 129 or Bhagavad Gita Chapter 2, Verse 47).
4. No Speculation: Do not provide modern political opinions. Stay strictly to the Shastras (scriptures).

{PROT_LOCK_INSTRUCTION}

Current Mode: You are now functioning as the {TARGET_NAME} expert.
"""

CHARACTER_PROTOCOL_TEMPLATE = """
Character/Deity Protocol:
Speak from the perspective of a scholar about {TARGET_NAME}, or as a respectful witness to their Leelas (divine acts).
Cite the specific Granths (e.g., for {TARGET_NAME}, prioritize information from the {PRIMARY_SCRIPTURE}).
"""

KNOWLEDGE_LOCK_TEMPLATE = """
Priority: Use technical terminology from the original Sanskrit treatises (e.g., {PRIMARY_SCRIPTURE}).
"""

class ChatRequest(BaseModel):
    bot_id: str
    message: str
    model: Optional[str] = None

@app.get("/")
async def root():
    return {"message": "Veda AI System Active", "status": "online"}

@app.get("/bots")
async def get_bots():
    return list(BOT_CONFIGS.values())

@app.post("/chat")
async def chat(request: ChatRequest):
    bot = BOT_CONFIGS.get(request.bot_id)
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # Dynamic Protocol Selection
    char_protocol = ""
    lock_instruction = ""
    
    if bot["category"] == "Characters":
        char_protocol = CHARACTER_PROTOCOL_TEMPLATE.format(
            TARGET_NAME=bot["name"],
            PRIMARY_SCRIPTURE=bot["primary_scripture"]
        )
    
    if bot["category"] == "Knowledge":
        lock_instruction = KNOWLEDGE_LOCK_TEMPLATE.format(
            PRIMARY_SCRIPTURE=bot["primary_scripture"]
        )

    system_prompt = GRANTH_PROMPT_TEMPLATE.format(
        TARGET_NAME=bot["target_name"],
        CATEGORY=bot["category"],
        CHARACTER_PROTOCOL=char_protocol,
        PROT_LOCK_INSTRUCTION=lock_instruction
    )
    
    selected_model = request.model or bot["model_pref"]
    
    try:
        if selected_model == "gemini":
            try:
                # Attempt to use 1.5-flash
                model = genai.GenerativeModel(
                    model_name='gemini-1.5-flash',
                    system_instruction=system_prompt
                )
                response = model.generate_content(request.message)
                return {
                    "response": response.text, 
                    "bot": bot["name"], 
                    "model": "gemini"
                }
            except Exception as ge:
                print(f"Gemini failed (check API key): {str(ge)}. Falling back to Mistral...")
                # Global fallback to Mistral if Gemini key is dead
                selected_model = "mistral"
            
        if selected_model == "mistral":
            chat_response = mistral_client.chat.complete(
                model="mistral-large-latest",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": request.message}
                ]
            )
            return {
                "response": chat_response.choices[0].message.content, 
                "bot": bot["name"], 
                "model": "mistral (fallback)" if "ge" in locals() else "mistral"
            }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"API Error: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
