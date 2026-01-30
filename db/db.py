import psycopg


def get_conn():
    return psycopg.connect(
        host="localhost",
        port=5432,
        dbname="rocp_db",
        user="rocp",
        password="rocp_pw",
    )