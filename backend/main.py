from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
import torch
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Career Advisor API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for model and tokenizer
model = None
tokenizer = None

class CareerQuery(BaseModel):
    query: str
    max_length: Optional[int] = 150

class CareerResponse(BaseModel):
    advice: str
    confidence: float

@app.on_event("startup")
async def load_model():
    """Load the T5 model and tokenizer on startup"""
    global model, tokenizer
    try:
        logger.info("Loading microsoft/GODEL-v1_1-base-seq2seq model...")
        model_name = "microsoft/GODEL-v1_1-base-seq2seq"
        
        # Load tokenizer and model
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        
        # Move to GPU if available
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model.to(device)
        model.eval()
        
        logger.info(f"Model loaded successfully on {device}")
    except Exception as e:
        logger.error(f"Error loading model: {str(e)}")
        raise e

@app.get("/")
async def root():
    return {"message": "Career Advisor API is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": model is not None,
        "tokenizer_loaded": tokenizer is not None
    }

@app.post("/career-advice", response_model=CareerResponse)
async def get_career_advice(query: CareerQuery):
    """Generate career advice based on user query"""
    if model is None or tokenizer is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    try:
        # Prepare input text in GODEL format
        instruction = "Instruction: given a dialog context, you need to provide helpful career advice and guidance."
        knowledge = ""  # Can be enhanced with career-specific knowledge
        dialog_context = query.query
        
        # Format input according to GODEL requirements
        if knowledge:
            knowledge = f"[KNOWLEDGE] {knowledge}"
        input_text = f"{instruction} [CONTEXT] {dialog_context} {knowledge}"
        
        # Tokenize input
        inputs = tokenizer(input_text, return_tensors="pt", max_length=512, truncation=True)
        
        # Move to same device as model
        device = next(model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        # Generate response
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_length=query.max_length,
                min_length=20,
                num_return_sequences=1,
                temperature=0.8,
                top_p=0.9,
                do_sample=True,
                pad_token_id=tokenizer.pad_token_id
            )
        
        # Decode response
        advice = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Calculate a simple confidence score (you can improve this)
        confidence = min(0.95, max(0.6, len(advice.split()) / 20))
        
        return CareerResponse(advice=advice, confidence=confidence)
        
    except Exception as e:
        logger.error(f"Error generating career advice: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error generating advice: {str(e)}")

@app.post("/chat")
async def chat_endpoint(query: CareerQuery):
    """Chat endpoint that mimics the existing chat interface"""
    try:
        advice_response = await get_career_advice(query)
        return {
            "response": advice_response.advice,
            "confidence": advice_response.confidence,
            "type": "career_advice"
        }
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        return {
            "response": "I'm sorry, I'm having trouble processing your request right now. Please try again later.",
            "confidence": 0.0,
            "type": "error"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)