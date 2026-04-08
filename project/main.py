from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from vanna_setup import get_agent
import sqlite3
import json
import logging
from typing import Optional, List, Dict, Any
import plotly.graph_objects as go
import plotly.express as px
import uuid
from vanna.core.tool.models import ToolContext
from vanna.core.user.models import User

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="NL2SQL Clinic API",
    description="Natural Language to SQL Query System",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = get_agent()


class Query(BaseModel):
    question: str


def generate_sql_from_question(question: str) -> Optional[str]:
    """
    Generate SQL from natural language question using pattern matching.
    Fallback when Vanna AI doesn't generate SQL.
    """
    q = question.lower().strip()
    
    # Patient count
    if "how many patients" in q or "total patients" in q or "patient count" in q:
        return "SELECT COUNT(*) AS total_patients FROM patients;"
    
    # Patient list
    if "list all patients" in q and "contact" in q:
        return "SELECT first_name, last_name, email, phone FROM patients LIMIT 50;"
    if "list patients" in q or "all patients" in q:
        return "SELECT first_name, last_name, city, registered_date FROM patients LIMIT 50;"
    
    # Patients by city
    if "patients" in q and "city" in q and ("most" in q or "which" in q):
        return "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC LIMIT 1;"
    if "distribution" in q and "city" in q:
        return "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC;"
    
    # Doctors
    if "list" in q and ("doctors" in q or "doctor" in q) and "specialization" in q:
        return "SELECT name, specialization, department FROM doctor ORDER BY specialization;"
    if "all doctors" in q or "list doctors" in q:
        return "SELECT name, specialization, department, phone FROM doctor;"
    
    # Appointments per doctor
    if "appointments per doctor" in q or ("doctor" in q and "appointments" in q and "most" in q):
        return "SELECT d.name, COUNT(*) AS appointment_count FROM appointment a JOIN doctor d ON a.doctor_id = d.id GROUP BY d.id, d.name ORDER BY appointment_count DESC;"
    
    # Appointment status
    if "appointments" in q and "status" in q:
        return "SELECT status, COUNT(*) AS count FROM appointment GROUP BY status;"
    
    # Appointments tomorrow
    if "tomorrow" in q and "appointment" in q:
        return "SELECT COUNT(*) AS appointments_tomorrow FROM appointment WHERE date(appointment_date) = date('now', '+1 day') AND status = 'Scheduled';"
    
    # Cancelled appointments
    if "cancelled" in q and "appointment" in q:
        return "SELECT COUNT(*) AS cancelled_appointments FROM appointment WHERE status = 'Cancelled';"
    
    # Treatment costs
    if "average" in q and ("cost" in q or "treatment" in q):
        return "SELECT AVG(cost) AS average_cost FROM treatment;"
    
    # Total revenue
    if "total revenue" in q or "revenue" in q and ("total" in q or "how much" in q):
        return "SELECT SUM(total_amount) AS total_revenue FROM invoice;"
    
    # Revenue by doctor
    if "revenue" in q and "doctor" in q:
        return "SELECT d.name, SUM(i.total_amount) AS total_revenue FROM invoice i JOIN appointment a ON a.patient_id = i.patient_id JOIN doctor d ON d.id = a.doctor_id GROUP BY d.name ORDER BY total_revenue DESC;"
    
    # Unpaid invoices
    if "unpaid" in q or ("invoice" in q and "pending" in q) or ("invoice" in q and "overdue" in q):
        return "SELECT patient_id, total_amount, paid_amount, status FROM invoice WHERE status IN ('Pending', 'Overdue');"
    
    # Monthly appointments
    if "monthly" in q and "appointment" in q:
        return "SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count FROM appointment GROUP BY month ORDER BY month DESC LIMIT 6;"
    
    # Top patients by spending
    if "top" in q and ("patients" in q or "patient" in q) and ("spending" in q or "amount" in q):
        return "SELECT p.first_name, p.last_name, SUM(i.total_amount) AS total_spending FROM invoice i JOIN patients p ON p.id = i.patient_id GROUP BY p.id, p.first_name, p.last_name ORDER BY total_spending DESC LIMIT 5;"
    
    return None


def validate_sql(sql: str) -> bool:
    """
    Validate SQL query for safety.
    - Must be SELECT only
    - No dangerous keywords
    - No system tables
    """
    sql_upper = sql.upper().strip()
    
    # Must be SELECT
    if not sql_upper.startswith("SELECT"):
        logger.warning(f"Non-SELECT query attempted: {sql[:50]}")
        return False
    
    # Banned keywords
    banned_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "EXEC", "xp_", "sp_", "GRANT", "REVOKE", "SHUTDOWN"]
    if any(keyword in sql_upper for keyword in banned_keywords):
        logger.warning(f"Banned keyword in query: {sql[:50]}")
        return False
    
    # Banned system tables
    banned_tables = ["sqlite_master", "sqlite_temp_master"]
    if any(table in sql_upper for table in banned_tables):
        logger.warning(f"System table access attempted: {sql[:50]}")
        return False
    
    return True


def execute_sql(sql: str) -> Dict[str, Any]:
    """
    Execute SQL query and return results with metadata.
    """
    try:
        conn = sqlite3.connect("clinic.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(sql)
        rows = cursor.fetchall()
        
        # Get column names
        columns = [description[0] for description in cursor.description] if cursor.description else []
        
        # Convert rows to list of dicts
        data = [dict(row) for row in rows]
        
        conn.close()
        
        return {
            "success": True,
            "columns": columns,
            "rows": data,
            "row_count": len(data),
            "error": None
        }
    except sqlite3.Error as e:
        logger.error(f"Database error: {str(e)}")
        return {
            "success": False,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "error": f"Database error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return {
            "success": False,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "error": f"Error: {str(e)}"
        }


def generate_chart(columns: List[str], rows: List[Dict], sql: str) -> Dict[str, Any]:
    """
    Attempt to generate a Plotly chart based on query results.
    """
    try:
        if not rows or len(rows) == 0:
            return {"chart": None, "chart_type": None}
        
        # Simple heuristic: if 2 columns, create a bar chart
        if len(columns) == 2:
            df_data = {columns[0]: [row.get(columns[0]) for row in rows],
                      columns[1]: [row.get(columns[1]) for row in rows]}
            
            fig = go.Figure(data=[
                go.Bar(x=df_data[columns[0]], y=df_data[columns[1]])
            ])
            fig.update_layout(title=f"Chart - {columns[0]} vs {columns[1]}", xaxis_title=columns[0], yaxis_title=columns[1])
            
            return {
                "chart": json.loads(fig.to_json()),
                "chart_type": "bar"
            }
        
        # If 1 column with numeric data, create pie chart (if <= 10 items)
        elif len(columns) == 1 and len(rows) <= 10:
            return {"chart": None, "chart_type": None}
        
        return {"chart": None, "chart_type": None}
    
    except Exception as e:
        logger.warning(f"Chart generation failed: {str(e)}")
        return {"chart": None, "chart_type": None}


@app.post("/chat")
async def chat(query: Query):
    """
    Accept natural language question and return SQL + results.
    """
    try:
        question = query.question.strip()
        
        if not question:
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        if len(question) > 500:
            raise HTTPException(status_code=400, detail="Question too long (max 500 chars)")
        
        logger.info(f"Processing question: {question}")
        
        # Create ToolContext for Vanna 2.0
        tool_context = ToolContext(
            user=User(id="local-user", username="local-user", group_memberships=["admin", "user"]),
            conversation_id=str(uuid.uuid4()),
            request_id=str(uuid.uuid4()),
            agent_memory=agent.agent_memory,
        )
        
        # Get SQL from Vanna Agent - use the correct Vanna 2.0 method
        sql = None
        try:
            # Vanna 2.0: Try sending message to agent
            response = await agent.send_message(
                message=question,
                request_context=tool_context
            )
            if isinstance(response, dict):
                sql = response.get("sql") or response.get("output") or response.get("query")
            elif isinstance(response, str):
                sql = response
            logger.info(f"Vanna generated SQL: {sql[:100] if sql else 'None'}...")
        except TypeError as te:
            # send_message might not accept request_context, try without it
            logger.warning(f"send_message with request_context failed: {str(te)}")
            try:
                response = await agent.send_message(message=question)
                if isinstance(response, dict):
                    sql = response.get("sql") or response.get("output") or response.get("query")
                elif isinstance(response, str):
                    sql = response
                logger.info(f"Vanna generated SQL (no context): {sql[:100] if sql else 'None'}...")
            except Exception as e2:
                logger.warning(f"send_message without request_context failed: {str(e2)}")
                sql = None
        except Exception as e:
            logger.warning(f"send_message failed: {str(e)}")
            try:
                # Try alternative synchronous method
                response = agent.run(question)
                sql = response if isinstance(response, str) else response.get("sql") if isinstance(response, dict) else None
                logger.info(f"Agent.run() generated SQL: {sql[:100] if sql else 'None'}...")
            except Exception as e2:
                logger.warning(f"run() failed: {str(e2)}")
                sql = None
        
        # Fallback to pattern matching if Vanna didn't generate SQL
        if not sql:
            logger.info("Using pattern matching fallback for SQL generation...")
            sql = generate_sql_from_question(question)
            if sql:
                logger.info(f"Pattern matched SQL: {sql[:100]}...")
        
        if not sql:
            return {
                "status": "error",
                "message": "Could not generate SQL from your question. Try a more specific query about patients, doctors, appointments, or invoices.",
                "question": question,
                "sql_query": None,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "chart": None,
                "chart_type": None
            }
        
        # Validate SQL
        if not validate_sql(sql):
            return {
                "status": "error",
                "message": "Generated SQL failed validation. Potentially dangerous query.",
                "question": question,
                "sql_query": sql,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "chart": None,
                "chart_type": None
            }
        
        # Execute SQL
        result = execute_sql(sql)
        
        if not result["success"]:
            return {
                "status": "error",
                "message": f"Query execution failed: {result['error']}",
                "question": question,
                "sql_query": sql,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "chart": None,
                "chart_type": None
            }
        
        # Generate chart
        chart_data = generate_chart(result["columns"], result["rows"], sql)
        
        # Build success response
        summary = f"Found {result['row_count']} results"
        if result["row_count"] == 0:
            summary = "No data found"
        
        return {
            "status": "success",
            "message": summary,
            "question": question,
            "sql_query": sql,
            "columns": result["columns"],
            "rows": result["rows"],
            "row_count": result["row_count"],
            "chart": chart_data["chart"],
            "chart_type": chart_data["chart_type"]
        }
    
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Unexpected error in /chat: {str(e)}", exc_info=True)
        return {
            "status": "error",
            "message": f"Internal server error: {str(e)}",
            "question": query.question,
            "sql_query": None,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "chart": None,
            "chart_type": None
        }


@app.get("/health")
def health_check():
    """
    Health check endpoint with database and memory status.
    """
    try:
        # Check database connection
        conn = sqlite3.connect("clinic.db")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM patients")
        patient_count = cursor.fetchone()[0]
        conn.close()
        db_connected = True
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        db_connected = False
        patient_count = 0
    
    # Check agent memory
    try:
        memory_items = len(agent.agent_memory.get_all_tool_uses()) if hasattr(agent.agent_memory, 'get_all_tool_uses') else 0
    except:
        memory_items = 0
    
    return {
        "status": "ok" if db_connected else "degraded",
        "database": "connected" if db_connected else "disconnected",
        "database_size": patient_count,
        "agent_memory_items": memory_items,
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)