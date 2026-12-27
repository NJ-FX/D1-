# D1-

## Database configuration

Local development defaults to SQLite at data/d1_customer_logbook.db.

Set DATABASE_URL in the Streamlit app's Settings > Secrets using the connection string from your hosted PostgreSQL provider:

    DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"

The app also reads DATABASE_URL from the process environment. Keep the actual credentials in Streamlit Secrets or the hosting environment; do not commit them to this repository. When a PostgreSQL URL is used, the app connects through psycopg 3.
