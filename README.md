# FounderGPT Backend

An AI-powered assistant designed to support founders across all key business functions.

## Features

- Multi-Domain Expertise
- Marketing Strategy Support
- Financial Advisory
- Sales Optimization
- Revenue Strategy
- Founder Wellbeing
- Product Development Guidance
- Resource Recommendations
- Reference Materials
- Domain-Specific Knowledge Base
- Google Search Integration
- Admin Dashboard

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the root directory with your API keys:
```
GROQ_API_KEY=your_groq_api_key
GOOGLE_API_KEY=your_google_api_key
GOOGLE_CSE_ID=your_custom_search_engine_id
```

4. Initialize the database:
```bash
python -c "from database import Base, engine; Base.metadata.create_all(bind=engine)"
```

5. Run the server:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Public Endpoints

#### GET /domains
Returns all available domains for consultation.

#### POST /ask
Ask a question in a specific domain.

Request body:
```json
{
    "domain": "marketing",
    "question": "How can I improve my customer acquisition strategy?",
    "context": "Optional additional context"
}
```

Response:
```json
{
    "answer": "Detailed response from the AI...",
    "domain": "marketing",
    "resources": [
        {
            "title": "Resource Title",
            "url": "https://example.com/resource",
            "description": "Brief description of the resource"
        }
    ]
}
```

### Admin Endpoints

#### POST /token
Get authentication token for admin access.

Request body (form-data):
```
username: your_username
password: your_password
```

#### POST /admin/domain-data
Add domain-specific knowledge.

Request body:
```json
{
    "domain": "marketing",
    "title": "Customer Acquisition Strategies",
    "content": "Detailed content about customer acquisition...",
    "source": "https://example.com/source"
}
```

#### GET /admin/domain-data/{domain}
Get all knowledge entries for a specific domain.

## Available Domains

- marketing
- finance
- sales
- revenue
- personal_goals
- product_development

## Response Format

Each response includes:
1. A detailed answer to your question
2. A list of relevant resources including:
   - Books
   - Articles
   - Tools
   - Websites
   - Courses
   Each resource includes a title, URL, and brief description to help you learn more about the topic.

## Knowledge Base

The system maintains a knowledge base for each domain:
1. Admin-curated content
2. Automatically gathered information from Google Search
3. Pre-trained model knowledge

When a question is asked:
1. The system first checks for relevant domain-specific knowledge
2. If no specific knowledge exists, it performs a Google search
3. The response is generated using both the knowledge base and the AI model 