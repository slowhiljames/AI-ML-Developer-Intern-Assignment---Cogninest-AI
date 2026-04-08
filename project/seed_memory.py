from vanna_setup import get_agent
import asyncio
import uuid
from vanna.core.tool.models import ToolContext
from vanna.core.user.models import User

agent = get_agent()

examples = [
    # Patient queries
    ("How many patients do we have?", "SELECT COUNT(*) AS total_patients FROM patients;"),
    (
        "List all patients and their contact information",
        "SELECT first_name, last_name, email, phone FROM patients LIMIT 20;",
    ),
    (
        "Show patients registered in the last 3 months",
        "SELECT first_name, last_name, registered_date FROM patients WHERE registered_date >= date('now', '-3 months') ORDER BY registered_date DESC;",
    ),
    (
        "Which city has the most patients?",
        "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC LIMIT 1;",
    ),
    (
        "Show distribution of patients by city",
        "SELECT city, COUNT(*) AS patient_count FROM patients GROUP BY city ORDER BY patient_count DESC;",
    ),
    
    # Doctor queries
    ("List all doctors and their specializations", "SELECT name, specialization, department FROM doctor;"),
    (
        "Which doctor has the most appointments?",
        "SELECT d.name, COUNT(*) AS appointment_count FROM appointment a JOIN doctor d ON a.doctor_id = d.id GROUP BY d.id, d.name ORDER BY appointment_count DESC LIMIT 1;",
    ),
    (
        "Show appointments per doctor",
        "SELECT d.name, d.specialization, COUNT(*) AS appointment_count FROM appointment a JOIN doctor d ON a.doctor_id = d.id GROUP BY d.id, d.name ORDER BY appointment_count DESC;",
    ),
    
    # Appointment queries
    (
        "How many appointments are scheduled for tomorrow?",
        "SELECT COUNT(*) FROM appointment WHERE date(appointment_date) = date('now', '+1 day') AND status = 'Scheduled';",
    ),
    (
        "Show appointments by status",
        "SELECT status, COUNT(*) AS count FROM appointment GROUP BY status;",
    ),
    (
        "How many cancelled appointments last quarter?",
        "SELECT COUNT(*) FROM appointment WHERE status = 'Cancelled' AND appointment_date >= date('now', '-3 months');",
    ),
    
    # Financial queries
    ("What is the total revenue?", "SELECT SUM(total_amount) AS total_revenue FROM invoice;"),
    (
        "Show revenue by doctor",
        "SELECT d.name, SUM(i.total_amount) AS total_revenue FROM invoice i JOIN appointment a ON a.patient_id = i.patient_id JOIN doctor d ON d.id = a.doctor_id GROUP BY d.name ORDER BY total_revenue DESC;",
    ),
    (
        "Show unpaid invoices",
        "SELECT patient_id, total_amount, paid_amount, status FROM invoice WHERE status IN ('Pending', 'Overdue');",
    ),
    (
        "What is the average invoice amount?",
        "SELECT AVG(total_amount) AS average_invoice FROM invoice;",
    ),
    
    # Time-based queries
    (
        "Show monthly appointment trend",
        "SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count FROM appointment GROUP BY month ORDER BY month DESC LIMIT 6;",
    ),
]

async def seed_memory():
    context = ToolContext(
        user=User(id="local-user", username="local-user", group_memberships=["admin", "user"]),
        conversation_id=str(uuid.uuid4()),
        request_id=str(uuid.uuid4()),
        agent_memory=agent.agent_memory,
    )

    for question, sql in examples:
        await agent.agent_memory.save_tool_usage(
            question=question,
            tool_name="run_sql",
            args={"sql": sql},
            context=context,
            success=True,
            metadata={"source": "seed_memory.py"},
        )


asyncio.run(seed_memory())

print("Memory seeded with example questions and SQL queries.")