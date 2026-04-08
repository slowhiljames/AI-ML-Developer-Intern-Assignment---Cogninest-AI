# NL2SQL Clinic Management System

An AI-powered Natural Language to SQL chatbot built with Vanna 2.0 and FastAPI that converts English questions into database queries for a clinic management system.

## 🎯 Features

- **Natural Language Processing**: Ask questions in plain English, get SQL results
- **SQL Safety Validation**: Blocks dangerous queries (DROP, DELETE, UPDATE, etc.)
- **Real-time SQL Execution**: Executes queries and returns formatted results
- **Pattern Matching Fallback**: Handles common queries even if AI generation fails
- **Plotly Integration**: Supports chart generation for visualization
- **RESTful API**: FastAPI-based REST endpoints
- **Comprehensive Logging**: Full request/response logging
- **Health Monitoring**: API health checks with database status

## 🏗️ Architecture

```
User Question (Natural Language)
    ↓
FastAPI Backend (/chat endpoint)
    ↓
Vanna 2.0 Agent (GeminiLlmService + Tools)
    ↓
Pattern Matching Fallback (if AI fails)
    ↓
SQL Validation (Safety check)
    ↓
SQLite Database Execution (clinic.db)
    ↓
Result Formatting + Optional Chart Generation
    ↓
JSON Response to User
```

## 📋 Database Schema

### Tables
- **patients** (200 records): Patient information with demographics
- **doctor** (15 records): Medical professionals with specializations
- **appointment** (500 records): Scheduled/completed medical appointments
- **treatment** (350 records): Medical procedures with costs
- **invoice** (300 records): Billing information (Paid/Pending/Overdue)

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Google API key (free at https://aistudio.google.com/apikey)

### Installation

```bash
# 1. Navigate to project directory
cd "project based"

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create database and seed data
python setup_database.py
python seed_memory.py

# 4. Start API server
uvicorn main:app --port 5000

```

The API will be available at `http://localhost:5000`

### Environment Setup
Create `.env` file with:
```
GOOGLE_API_KEY=your-api-key-here
```

## 📡 API Endpoints

### POST /chat
Convert natural language to SQL and execute

**Request:**
```json
{
  "question": "How many patients do we have?"
}
```

**Response:**
```json
{
  "status": "success",
  "message": "Found 1 results",
  "question": "How many patients do we have?",
  "sql_query": "SELECT COUNT(*) AS total_patients FROM patients;",
  "columns": ["total_patients"],
  "rows": [{"total_patients": 200}],
  "row_count": 1,
  "chart": null,
  "chart_type": null
}
```

### GET /health
Check API and database status

**Response:**
```json
{
  "status": "ok",
  "database": "connected",
  "database_size": 200,
  "agent_memory_items": 15,
  "version": "1.0.0"
}
```

## ❓ Supported Query Examples

**Patient Queries:**
- "How many patients do we have?"
- "List all patients and their contact information"
- "Which city has the most patients?"
- "Show patient distribution by city"

**Doctor Queries:**
- "List all doctors and their specializations"
- "Which doctor has the most appointments?"
- "Show appointments per doctor"

**Appointment Queries:**
- "How many appointments are scheduled for tomorrow?"
- "Show appointments by status"
- "How many cancelled appointments last quarter?"

**Financial Queries:**
- "What is the total revenue?"
- "Show revenue by doctor"
- "Show unpaid invoices"
- "What is the average invoice amount?"

**Time-based Queries:**
- "Show monthly appointment count for the past 6 months"
- "What is the patient registration trend?"

## 🔒 Security Features

- SQL injection protection (validates SELECT-only queries)
- Bans dangerous keywords: DROP, DELETE, INSERT, UPDATE, ALTER, EXEC, GRANT, REVOKE
- Blocks system table access (sqlite_master, etc.)
- All queries logged for audit trail

## 📊 Tech Stack

- **Backend**: FastAPI
- **LLM**: Google Gemini (Vanna 2.0)
- **Database**: SQLite
- **Visualization**: Plotly
- **Data Generation**: Faker
- **Server**: Uvicorn

## 📁 Project Structure

```
project based/
├── main.py                 # FastAPI application with NL2SQL pipeline
├── vanna_setup.py          # Vanna 2.0 Agent initialization
├── setup_database.py       # Database schema + dummy data
├── seed_memory.py          # Pre-seed 15+ training Q&A pairs
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (API key)
├── clinic.db              # SQLite database (auto-generated)
└── README.md              # This file
```

## 🧪 Testing

Run comprehensive API tests:
```bash
python test_api.py
```

Verify database setup:
```bash
python verify_db.py
```

## 📈 Current Test Coverage

- ✅ Health endpoint (200 OK, database connected)
- ✅ Patient count queries (generates & executes SQL)
- ✅ Doctor listing (15 doctors returned)
- ✅ SQL validation (blocks dangerous queries)
- ✅ Pattern matching (fallback when AI fails)
- ✅ Error handling (graceful failures with error messages)

## 🔧 Configuration

### Vanna 2.0 Components

The system uses Vanna 2.0 with:
- **LLM Service**: GeminiLlmService (Google AI)
- **Tool Registry**: 4 tools registered
  - RunSqlTool (SQL execution)
  - VisualizeDataTool (Chart generation)
  - SaveQuestionToolArgsTool (Memory saving)
  - SearchSavedCorrectToolUsesTool (Memory search)
- **Memory**: DemoAgentMemory (learning system)
- **User Resolver**: LocalUserResolver (session management)

### Database Configuration

SQLite database with 5 interconnected tables:
- 200 patients across 5 cities
- 15 doctors across 5 specializations  
- 500 appointments with varied statuses
- 350 treatments with realistic costs (₹50-₹5000)
- 300 invoices with payment tracking

## 📚 Knowledge Base

Pre-seeded agent memory with 15+ question-SQL pairs:
- Patient statistics and demographics
- Doctor workload analysis
- Appointment scheduling insights
- Financial reporting
- Time series trends

## 🤝 Integration Notes

- Uses Vanna 2.0 (NOT 0.x) - completely different API
- Supports pattern matching fallback if AI generation fails
- Compatible with Google Gemini free tier
- No ChromaDB required (Vanna 2.0 uses DemoAgentMemory instead)

## 🎓 Learning Outcomes

This project demonstrates:
- LLM integration with Vanna 2.0
- FastAPI REST API development
- SQL query generation from natural language
- Database design & seeding
- API security and validation
- Error handling & logging
- Asynchronous programming patterns

## 📝 Notes

- API key should never be committed (use .env)
- Database is regenerated on each `setup_database.py` run
- Supports async/await for scalability
- Logging configured at INFO level (change in main.py if needed)

## 🐛 Troubleshooting

**Port already in use:**
```bash
# Use different port
uvicorn main:app --port 5001
```

**API key not found:**
```bash
# Verify .env file exists and has GOOGLE_API_KEY
cat .env
```

**Database connection error:**
```bash
# Regenerate database
python setup_database.py
```

---

**Version**: 1.0.0  
**Last Updated**: April 8, 2026  
**LLM Provider**: Google Gemini (via Vanna 2.0)
