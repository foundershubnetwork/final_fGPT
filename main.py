import utils.http_session
import utils.transport
import utils.session
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional, List
from config import settings
from database import get_db
from sqlalchemy.orm import Session
from models import DomainData, AdminUser
from search_service import get_google_search_results
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
import json
import requests
import os

# Security
SECRET_KEY = "your-secret-key"  # Change this in production
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI(
    title="FounderGPT API",
    description="AI-powered assistant for founders across various business domains",
    version="1.0.0"
)

# Models
class Resource(BaseModel):
    title: str
    url: str
    description: Optional[str] = None

class Query(BaseModel):
    domain: str
    question: str
    context: Optional[str] = None

class Response(BaseModel):
    answer: str
    domain: str
    resources: List[Resource]

class DomainDataCreate(BaseModel):
    domain: str
    title: str
    content: str
    source: str

class Token(BaseModel):
    access_token: str
    token_type: str

# Authentication
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_admin(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    admin = db.query(AdminUser).filter(AdminUser.username == username).first()
    if admin is None:
        raise credentials_exception
    return admin

# Routes
@app.get("/")
async def root():
    return {
        "message": "Welcome to FounderGPT API",
        "docs": "/docs",
        "available_endpoints": {
            "ask": "/ask",
            "domains": "/domains",
            "admin": {
                "login": "/token",
                "domain_data": "/admin/domain-data"
            }
        }
    }

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    admin = db.query(AdminUser).filter(AdminUser.username == form_data.username).first()
    if not admin or not verify_password(form_data.password, admin.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = create_access_token(data={"sub": admin.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/admin/domain-data", status_code=status.HTTP_201_CREATED)
async def create_domain_data(
    data: DomainDataCreate,
    db: Session = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    if data.domain not in settings.DOMAINS:
        raise HTTPException(status_code=400, detail="Invalid domain")
    
    db_data = DomainData(
        domain=data.domain,
        title=data.title,
        content=data.content,
        source=data.source,
        created_by=current_admin.id
    )
    db.add(db_data)
    db.commit()
    db.refresh(db_data)
    return db_data

@app.get("/admin/domain-data/{domain}")
async def get_domain_data(
    domain: str,
    db: Session = Depends(get_db),
    current_admin: AdminUser = Depends(get_current_admin)
):
    if domain not in settings.DOMAINS:
        raise HTTPException(status_code=400, detail="Invalid domain")
    
    data = db.query(DomainData).filter(DomainData.domain == domain).all()
    return data

def get_domain_prompt(domain: str, question: str, context: Optional[str] = None, domain_data: List[DomainData] = None) -> str:
    base_prompt = f"""You are an expert {domain} advisor for startup founders. 
    Provide detailed, actionable advice for the following question: {question}
    
    In your response:
    1. Provide a comprehensive answer to the question
    2. Include 3-5 relevant resources (books, articles, tools, or websites) that would help the founder learn more
    3. Format the resources as a list with title, URL, and brief description
    
    Format your response as a JSON object with two fields:
    - "answer": Your detailed response
    - "resources": List of resources with "title", "url", and "description" fields"""
    
    if context:
        base_prompt += f"\nAdditional context: {context}"
    
    if domain_data:
        base_prompt += "\n\nRelevant domain knowledge:\n"
        for data in domain_data:
            base_prompt += f"- {data.title}: {data.content}\n"
    
    return base_prompt

@app.post("/ask", response_model=Response)
async def ask_question(
    query: Query,
    db: Session = Depends(get_db)
):
    print(f"\n=== New Ask Request ===")
    print(f"Domain: {query.domain}")
    print(f"Question: {query.question}")
    print(f"Context: {query.context}")
    
    # Log environment variables
    print("=== Environment Variables ===")
    for key in os.environ:
        if "PROXY" in key.upper():
            print(f"{key}: {os.environ[key]}")
    print("=== End Environment Variables ===")
    
    # Create a session without proxies
    session = requests.Session()
    session.proxies = {}
    print(f"Session proxies: {session.proxies}")
    
    if query.domain not in settings.DOMAINS:
        print(f"Error: Invalid domain {query.domain}")
        raise HTTPException(status_code=400, detail="Invalid domain")
    
    try:
        # Get domain-specific data
        print("Fetching domain data...")
        domain_data = db.query(DomainData).filter(DomainData.domain == query.domain).all()
        print(f"Found {len(domain_data)} domain data entries")
        
        # If no domain data exists, perform Google search
        if not domain_data:
            print("No domain data found, performing Google search...")
            search_results = get_google_search_results(f"{query.domain} {query.question}")
            if search_results:
                print(f"Found {len(search_results)} search results")
                # Add search results to domain data
                for result in search_results:
                    db_data = DomainData(
                        domain=query.domain,
                        title=result.get('title', ''),
                        content=result.get('snippet', ''),
                        source=result.get('link', '')
                    )
                    db.add(db_data)
                db.commit()
                domain_data = db.query(DomainData).filter(DomainData.domain == query.domain).all()
        
        print("Generating prompt...")
        prompt = get_domain_prompt(query.domain, query.question, query.context, domain_data)
        
        print("Making API request...")
        print(f"Using model: llama3-70b-8192")
        response = session.post(  # Use the session with empty proxies
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {"role": "system", "content": "You are an expert startup advisor with deep knowledge across all business domains. Always provide actionable advice and relevant resources."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.9,
                "max_tokens": 1500
            }
        )
        
        if response.status_code != 200:
            print(f"API request failed with status code: {response.status_code}")
            print(f"Response: {response.text}")
            raise Exception(f"API request failed: {response.text}")
        
        print("Received response from API")
        response_data = response.json()
        completion = response_data['choices'][0]['message']['content']
        
        try:
            print("Attempting to parse JSON response...")
            parsed_response = json.loads(completion)
            print("Successfully parsed JSON response")
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {str(e)}")
            print(f"Raw response: {completion}")
            # If JSON parsing fails, create a structured response
            parsed_response = {
                "answer": completion,
                "resources": []
            }
        
        print("Preparing final response...")
        return Response(
            answer=parsed_response.get("answer", completion),
            domain=query.domain,
            resources=[Resource(**resource) for resource in parsed_response.get("resources", [])]
        )
    
    except Exception as e:
        print(f"\n=== Error Details ===")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        print("=== End Error Details ===\n")
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing your request: {str(e)}"
        )

@app.get("/domains")
async def get_domains():
    return {"domains": settings.DOMAINS}

@app.post("/test-groq")
async def test_groq():
    try:
        print("Making test API request...")
        
        # Create a session without proxies
        session = requests.Session()
        session.proxies = {}
        print(f"Session proxies: {session.proxies}")
        
        response = session.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama3-70b-8192",
                "messages": [
                    {"role": "user", "content": "Hello, how are you?"}
                ],
                "temperature": 0.7,
                "max_tokens": 100
            }
        )
        
        if response.status_code != 200:
            print(f"API request failed with status code: {response.status_code}")
            print(f"Response: {response.text}")
            return {"status": "error", "message": response.text}
        
        print("Received response from API")
        response_data = response.json()
        message = response_data['choices'][0]['message']['content']
        
        return {"status": "success", "message": message}
    
    except Exception as e:
        print(f"Error in test-groq: {str(e)}")
        return {"status": "error", "message": str(e)}

@app.get("/test-env")
async def test_env():
    """Test endpoint to check environment variables and proxy settings."""
    proxy_vars = {}
    for key in os.environ:
        if "PROXY" in key.upper():
            proxy_vars[key] = os.environ[key]
    
    try:
        # Create a clean requests session
        session = requests.Session()
        session.proxies = {}
        
        return {
            "proxy_env_vars": proxy_vars,
            "session_proxies": session.proxies,
            "groq_api_key_set": bool(settings.GROQ_API_KEY)
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 