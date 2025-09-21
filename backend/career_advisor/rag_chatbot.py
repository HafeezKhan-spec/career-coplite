import os
import json
import logging
from typing import List, Optional
from dotenv import load_dotenv
from openai import OpenAI
import anthropic
import chromadb

# Configure logging
logger = logging.getLogger(__name__)

class CareerChatbot:
    def __init__(self):
        """Initialize the Career Guidance Chatbot with Claude 3.5 Sonnet and RAG capabilities"""
        # Load environment variables
        load_dotenv()
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
        
        # Check if we have Claude API key (preferred)
        if self.anthropic_api_key:
            try:
                self.anthropic_client = anthropic.Anthropic(api_key=self.anthropic_api_key)
                self.use_claude = True
                self.use_fallback = False
                logger.info("Claude 3.5 Sonnet initialized successfully")
            except Exception as e:
                logger.error(f"Error initializing Claude: {str(e)}")
                self.use_claude = False
                self.use_fallback = True
        else:
            logger.warning("ANTHROPIC_API_KEY not found. Using fallback responses.")
            self.use_claude = False
            self.use_fallback = True
        
        # Initialize OpenAI client for embeddings (keeping this for vector store)
        self.openai_client = OpenAI(api_key=self.openai_api_key) if self.openai_api_key else None
        
        # Try to initialize ChromaDB (optional)
        self.chroma_client = None
        self.setup_vector_store()
        
        # System prompt for career guidance
        self.system_prompt = """You are CareerCompass, an AI-powered career guidance assistant. 
        You help users with career advice, job exploration, skill development, and professional growth. 
        Provide helpful, accurate, and personalized career guidance based on the user's queries. 
        If you have access to job market data, use it to provide relevant insights.
        
        Always be encouraging, professional, and provide actionable advice. Format your responses 
        in a clear, structured way that's easy to read and implement."""
        
        logger.info("CareerChatbot initialized successfully")
    
    def setup_vector_store(self):
        """Setup ChromaDB vector store if available"""
        try:
            # Look for vector store in career_advisor directory
            career_advisor_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "career_advisor")
            chroma_db_path = os.path.join(career_advisor_path, "careervectorstorefinal")
            
            if os.path.exists(chroma_db_path):
                self.chroma_client = chromadb.PersistentClient(path=chroma_db_path)
                logger.info(f"Vector store loaded from: {chroma_db_path}")
            else:
                logger.warning("Vector store not found. RAG functionality will be limited.")
                
        except Exception as e:
            logger.warning(f"Could not setup vector store: {str(e)}")
    
    def query_vector_store(self, query: str, n_results: int = 3) -> Optional[dict]:
        """Query the vector store for relevant context"""
        if not self.chroma_client or not self.openai_client:
            return None
            
        try:
            collection = self.chroma_client.get_collection(name="job_descriptions_batch")
            
            # Get query embedding
            query_embedding = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=query
            ).data[0].embedding
            
            # Query the collection
            results = collection.query(
                query_embeddings=[query_embedding], 
                n_results=n_results
            )
            
            return results
            
        except Exception as e:
            logger.warning(f"Error querying vector store: {str(e)}")
            return None
    
    def format_context(self, context_results: dict) -> str:
        """Format context results for the prompt"""
        if not context_results or not context_results.get("documents") or not context_results["documents"][0]:
            return ""
        
        context_str = ""
        for i, doc in enumerate(context_results['documents'][0][:3]):
            doc_lines = doc.split('\n')
            context_str += f"### 📄 Document {i+1}\n"
            
            if len(doc_lines) > 0:
                context_str += f"**🧑‍💼 Title:** {doc_lines[0][6:] if doc_lines[0].startswith('Title:') else doc_lines[0]}\n"
            if len(doc_lines) > 1:
                context_str += f"**📘 Description:** {doc_lines[1][12:] if doc_lines[1].startswith('Description:') else doc_lines[1][:200]}...\n"
            if len(doc_lines) > 2:
                context_str += f"**🛠️ Key Skills:** {doc_lines[2][7:] if doc_lines[2].startswith('Skills:') else doc_lines[2][:100]}...\n"
            if len(doc_lines) > 3:
                context_str += f"**🎓 Education:** {doc_lines[3][10:] if doc_lines[3].startswith('Education:') else doc_lines[3][:100]}...\n"
            
            context_str += "\n"
        
        return context_str
    
    def get_career_advice(self, query: str, top_k: int = 5) -> List[str]:
        """Get career advice using Claude 3.5 Sonnet with RAG approach"""
        if self.use_fallback:
            return self.get_fallback_advice(query)
        
        try:
            # Query vector store for context
            context_results = self.query_vector_store(query, n_results=3)
            
            # Format the context for the model
            formatted_context = self.format_context(context_results) if context_results else ""
            
            # Format the input with context
            user_message = f"Context from knowledge base: {formatted_context}\n\nUser Query: {query}"
            
            if self.use_claude:
                # Use Claude 3.5 Sonnet
                response = self.anthropic_client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=1000,
                    temperature=0.7,
                    system=self.system_prompt,
                    messages=[
                        {
                            "role": "user",
                            "content": user_message
                        }
                    ]
                )
                
                advice_text = response.content[0].text
                
                # Parse response into list of advice points
                advice_points = self.parse_advice_response(advice_text, top_k)
                
                return advice_points
            else:
                return self.get_fallback_advice(query)
            
        except Exception as e:
            logger.error(f"Error getting career advice with Claude: {str(e)}")
            return self.get_fallback_advice(query)
    
    def parse_advice_response(self, response_text: str, top_k: int) -> List[str]:
        """Parse the AI response into individual advice points"""
        # Split by common delimiters
        lines = response_text.split('\n')
        advice_points = []
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 10:  # Filter out very short lines
                # Remove numbering and bullet points
                cleaned_line = line.lstrip('0123456789.- ').strip()
                if cleaned_line and len(cleaned_line) > 10:
                    advice_points.append(cleaned_line)
        
        # If we don't have enough points, split the response differently
        if len(advice_points) < top_k:
            sentences = response_text.split('. ')
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and len(sentence) > 20:
                    advice_points.append(sentence + '.' if not sentence.endswith('.') else sentence)
        
        # Return up to top_k points
        return advice_points[:top_k] if advice_points else [response_text]
    
    def get_fallback_advice(self, query: str) -> List[str]:
        """Provide fallback advice when AI model is not available"""
        fallback_responses = [
            "Consider exploring job opportunities on platforms like LinkedIn, Indeed, and Glassdoor.",
            "Identify your key skills and interests to find matching career paths.",
            "Network with professionals in your field of interest through industry events and online communities.",
            "Consider pursuing additional certifications or education to enhance your qualifications.",
            "Research salary ranges and job market trends in your target industry."
        ]
        
        return fallback_responses
    
    def chat(self, user_input: str) -> dict:
        """Main chat interface with Claude 3.5 Sonnet and RAG"""
        try:
            # Get relevant context from vector store
            context_results = self.query_vector_store(user_input)
            formatted_context = self.format_context(context_results) if context_results else ""
            
            if self.use_claude:
                # Format the input with context
                user_message = f"Context from knowledge base: {formatted_context}\n\nUser Query: {user_input}"
                
                # Use Claude 3.5 Sonnet
                response = self.anthropic_client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=1000,
                    temperature=0.7,
                    system=self.system_prompt,
                    messages=[
                        {
                            "role": "user",
                            "content": user_message
                        }
                    ]
                )
                
                advice_text = response.content[0].text
                
                return {
                    "response": advice_text,
                    "context_used": bool(formatted_context),
                    "model": "Claude 3.5 Sonnet",
                    "status": "success"
                }
            else:
                # Use fallback responses
                fallback_response = self.get_fallback_advice(user_input)
                return {
                    "response": fallback_response[0] if isinstance(fallback_response, list) else fallback_response,
                    "context_used": False,
                    "model": "Fallback",
                    "status": "fallback"
                }
                
        except Exception as e:
            logger.error(f"Error in chat: {str(e)}")
            return {
                "response": "I apologize, but I'm experiencing technical difficulties. Please try again later.",
                "context_used": False,
                "model": "Error Handler",
                "status": "error"
            }