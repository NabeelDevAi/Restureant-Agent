from db import get_connection

def show_menu():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT id,name,price FROM menu WHERE availability=1")
    rows = cur.fetchall()
    conn.close()

    out = "MENU:\n"
    for r in rows:
        out += f"{r['id']}. {r['name']} Rs.{r['price']}\n"

    return out
